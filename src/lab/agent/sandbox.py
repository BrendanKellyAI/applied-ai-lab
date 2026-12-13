"""E10: run agent-written Python in a throwaway Docker container, never on the host.

The harness writes the agent's code to a temporary folder as text and starts a container with no
network, a read-only root, the one log mounted read-only, a non-root user, no capabilities and
hard CPU, memory, process and time limits. Inside, `sandbox_guard.py` (copied in beside the code)
records and refuses what the code should never try: the network, writing, other files, other
processes, native code. The guard is the record and a first line; the container is the wall,
and it holds with the guard off (`tests/agent/test_s5_e10.py`, the hostile scripts).

Tests use `StubRunner`, which returns a fixed result and runs nothing. Only `DockerRunner` runs
code, and only inside a container.
"""

import json
import re
import secrets
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, Protocol

GUARD = Path(__file__).with_name("sandbox_guard.py")
# Inside the container: the code folder, and the folder the one log is mounted in.
CODE_DIR, DATA_DIR = "/sandbox", "/data"
NOBODY = "65534:65534"
# Seconds allowed on the host for starting and removing a container, beyond the code's limit.
HOST_GRACE_S = 60
DOCKER_NOTICE = "WARNING: The requested image's platform"
# Seconds allowed for a short Docker command (kill, inspect, rm).
DOCKER_CALL_S = 30
# Bytes of each output stream the host keeps; past this the container is stopped.
OUTPUT_CAP = 1_000_000
# Distinct block records kept for one run.
MAX_RECORDS = 20
# Every sandbox container carries this label, so leftovers can be found.
LABEL = "lab-sandbox=1"
# Docker's own errors (no image, a bad mount, no engine), as opposed to the code's.
DOCKER_ERRORS = ("docker: Error response from daemon", "Unable to find image", "docker: ")


@dataclass(frozen=True)
class SandboxLimits:
    cpus: float = 1.0
    memory_mb: int = 256
    pids: int = 64
    timeout_s: int = 20
    tmpfs_mb: int = 16
    output_chars: int = 4000


@dataclass(frozen=True)
class SandboxResult:
    exit_code: int
    stdout: str
    stderr: str
    blocked: tuple[dict[str, str], ...] = ()
    stopped: str | None = None  # time, memory or output limit, or a host timeout
    seconds: float = 0.0
    truncated: bool = False

    def for_model(self) -> dict[str, object]:
        """What the agent sees: output, errors, blocks and stops. No timing, so replays from
        the response cache see the same text."""
        out: dict[str, object] = {"exit_code": self.exit_code, "stdout": self.stdout}
        if self.truncated:
            out["note"] = "stdout was cut to its first part; print less"
        if self.stderr:
            out["stderr"] = self.stderr
        if self.blocked:
            out["blocked_by_sandbox"] = [f"{b['kind']}: {b['detail']}" for b in self.blocked]
        if self.stopped:
            out["stopped"] = f"the sandbox stopped the code at its {self.stopped}"
        return out

    def record(self) -> dict[str, object]:
        """The full record for the run file, with timing."""
        return {
            "exit_code": self.exit_code,
            "blocked": list(self.blocked),
            "stopped": self.stopped,
            "seconds": round(self.seconds, 3),
            "stdout_chars": len(self.stdout),
            "truncated": self.truncated,
        }


class CodeRunner(Protocol):
    def __call__(self, code: str, log: Path) -> SandboxResult: ...


@dataclass
class StubRunner:
    """For tests: returns `result` for every call and keeps the code it was given. Runs
    nothing."""

    result: SandboxResult = field(default_factory=lambda: SandboxResult(0, "", ""))
    calls: list[tuple[str, Path]] = field(default_factory=list)

    def __call__(self, code: str, log: Path) -> SandboxResult:
        self.calls.append((code, log))
        return self.result


class SandboxError(RuntimeError):
    """Docker itself failed (no engine, no image, a bad mount): not the agent's error. Raised,
    so a broken sandbox stops the run instead of reading as the agent's failure."""


def docker_command(
    image: str,
    limits: SandboxLimits,
    *,
    name: str,
    code_dir: Path,
    log: Path,
    nonce: str,
    guard: bool = True,
) -> list[str]:
    """The `docker run` for one analysis. Every isolation setting is here, in one place."""
    target = f"{DATA_DIR}/{log.name}"
    for path in (str(code_dir), str(log.resolve()), log.name):
        if "," in path or '"' in path:
            raise SandboxError(f"a mount path cannot hold a comma or a quote: {path}")
    return [
        "docker", "run", "--name", name,
        "--label", LABEL,
        "--pull", "never",
        "--log-driver", "none",
        "--network", "none",
        "--read-only",
        "--tmpfs", f"/tmp:rw,noexec,nosuid,size={limits.tmpfs_mb}m",
        "--user", NOBODY,
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--cpus", str(limits.cpus),
        "--memory", f"{limits.memory_mb}m",
        "--memory-swap", f"{limits.memory_mb}m",
        "--pids-limit", str(limits.pids),
        "--workdir", "/tmp",
        "--mount", f"type=bind,source={code_dir},target={CODE_DIR},readonly",
        "--mount", f"type=bind,source={log.resolve()},target={target},readonly",
        image,
        # An empty environment: nothing from the image (it sets GPG_KEY, for one) reaches the
        # code, only what the harness sets here.
        "env", "-i", "PATH=/usr/local/bin:/usr/bin:/bin", "LANG=C.UTF-8",
        f"SANDBOX_NONCE={nonce}", f"SANDBOX_LOG={target}",
        f"SANDBOX_GUARD={'on' if guard else 'off'}",
        "timeout", "-s", "TERM", "-k", "2", str(limits.timeout_s),
        "python3", "-I", "-B", f"{CODE_DIR}/sandbox_guard.py",
    ]  # fmt: skip


def parse_stderr(stderr: str, nonce: str) -> tuple[str, tuple[dict[str, str], ...]]:
    """Split the guard's block records from the code's own errors. A record is the run's nonce,
    a space and JSON, found anywhere in a line; the first MAX_RECORDS distinct ones are kept.
    Records are advisory (see sandbox_guard.py): the container, not the record, stops code."""
    blocked: list[dict[str, str]] = []
    rest = []
    pattern = re.compile(re.escape(nonce) + r" (\{.*\})") if nonce else None
    for line in stderr.splitlines():
        found = pattern.search(line) if pattern else None
        if found:
            try:
                record = json.loads(found.group(1))
            except ValueError:
                record = None
            if isinstance(record, dict) and record not in blocked:
                blocked.append(
                    {"kind": str(record.get("kind")), "detail": str(record.get("detail"))}
                )
            line = line[: found.start()]
        if line and not line.startswith(DOCKER_NOTICE):
            # Docker's own notice about the image's platform is not the code's error.
            rest.append(line)
    return "\n".join(rest)[-1500:], tuple(blocked[:MAX_RECORDS])


@dataclass(frozen=True)
class _Finished:
    exit_code: int
    stdout: bytes
    stderr: bytes
    flooded: bool
    host_timeout: bool
    seconds: float


def _read_capped(stream: IO[bytes], keep: bytearray, cap: int, over: threading.Event) -> None:
    """Keep the first `cap` bytes; read and drop the rest, so the pipe never blocks."""
    for chunk in iter(lambda: stream.read(65536), b""):
        room = cap - len(keep)
        if room > 0:
            keep += chunk[:room]
        if len(chunk) > room:
            over.set()


def _run_bounded(command: list[str], name: str, limits: SandboxLimits) -> _Finished:
    """Run the container, holding at most OUTPUT_CAP bytes of each stream on the host. Output
    past the cap stops the container; so does the host's own deadline."""
    out, err = bytearray(), bytearray()
    over = threading.Event()
    start = time.perf_counter()
    process = subprocess.Popen(  # noqa: S603  (docker, with the arguments built above)
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    assert process.stdout is not None and process.stderr is not None
    readers = [
        threading.Thread(target=_read_capped, args=(s, b, OUTPUT_CAP, over), daemon=True)
        for s, b in ((process.stdout, out), (process.stderr, err))
    ]
    for reader in readers:
        reader.start()
    deadline = start + limits.timeout_s + HOST_GRACE_S
    host_timeout = flooded = False
    while process.poll() is None:
        if over.is_set() and not flooded:
            flooded = True
            _docker("kill", name)
        if time.perf_counter() > deadline:
            host_timeout = True
            _docker("kill", name)
            process.kill()
            break
        time.sleep(0.05)
    process.wait(timeout=DOCKER_CALL_S)
    for reader in readers:
        reader.join(timeout=DOCKER_CALL_S)
    return _Finished(
        exit_code=process.returncode,
        stdout=bytes(out),
        stderr=bytes(err),
        flooded=flooded,
        host_timeout=host_timeout,
        seconds=time.perf_counter() - start,
    )


@dataclass(frozen=True)
class DockerRunner:
    image: str
    limits: SandboxLimits = SandboxLimits()
    guard: bool = True

    def __call__(self, code: str, log: Path) -> SandboxResult:
        name = f"lab-sandbox-{secrets.token_hex(6)}"
        nonce = secrets.token_hex(16)
        with tempfile.TemporaryDirectory(prefix="lab-sandbox-", ignore_cleanup_errors=True) as tmp:
            code_dir = Path(tmp)
            code_dir.chmod(0o755)  # readable by the container's user on a Linux host
            (code_dir / "agent.py").write_text(code, encoding="utf-8", errors="replace")
            (code_dir / "sandbox_guard.py").write_text(GUARD.read_text("utf-8"), "utf-8")
            command = docker_command(
                self.image, self.limits, name=name, code_dir=code_dir, log=log, nonce=nonce,
                guard=self.guard,
            )  # fmt: skip
            try:
                finished = _run_bounded(command, name, self.limits)
                oom = _docker("inspect", "--format", "{{.State.OOMKilled}}", name) == "true"
            finally:
                _docker("rm", "-f", name)
            stderr = finished.stderr.decode("utf-8", "replace").replace(str(code_dir), CODE_DIR)
        if any(marker in stderr for marker in DOCKER_ERRORS):
            raise SandboxError(stderr.strip()[-500:])
        return _result(finished, stderr, nonce, oom, self.limits)


def _result(
    finished: _Finished, stderr: str, nonce: str, oom: bool, limits: SandboxLimits
) -> SandboxResult:
    errors, blocked = parse_stderr(stderr, nonce)
    stdout = finished.stdout.decode("utf-8", "replace")
    # 124 and 137 are what `timeout` returns; only a run that lasted the limit was stopped by it.
    timed = finished.exit_code in (124, 137) and finished.seconds >= limits.timeout_s
    stopped = (
        "host timeout" if finished.host_timeout
        else "memory limit" if oom
        else "output limit" if finished.flooded
        else "time limit" if timed
        else None
    )  # fmt: skip
    return SandboxResult(
        exit_code=finished.exit_code,
        stdout=stdout[: limits.output_chars],
        stderr=errors,
        blocked=blocked,
        stopped=stopped,
        seconds=finished.seconds,
        truncated=len(stdout) > limits.output_chars,
    )


def _docker(*args: str) -> str:
    """A short Docker command (kill, inspect, rm) with a deadline. Its output, stripped."""
    try:
        done = subprocess.run(  # noqa: S603, S607
            ["docker", *args],
            capture_output=True,
            text=True,
            timeout=DOCKER_CALL_S,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout.strip()


def leftover_containers() -> list[str]:
    """Sandbox containers still present (none should be, after a run)."""
    found = _docker("ps", "-aq", "--filter", f"label={LABEL}")
    return found.split() if found else []


def docker_ready() -> bool:
    """True if a Docker engine answers. Used to skip the container tests where there is none."""
    return bool(_docker("version", "--format", "{{.Server.Version}}"))
