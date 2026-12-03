"""Runs inside the E10 container only: never imported or run on the host.

Reads the agent's code, installs an audit hook (PEP 578) that records and refuses the network,
writes, other files, other processes and native code, then runs the code with LOG_PATH set to
the mounted log. Each refusal is written to a private copy of stderr as one line: a newline,
the run's nonce, then JSON.

The record is advisory. The hook, its nonce and its file descriptor live in a closure and the
code runs in a fresh namespace with this module out of sys.modules, but code in the same
interpreter that sets out to (through frames or the garbage collector) can still get round an
audit hook. That is why the container is the wall: with SANDBOX_GUARD=off the code runs with no
hook, to show the container alone stops the same attempts.
"""

import contextlib
import json
import linecache
import os
import sys
import traceback

CODE_FILE = "/sandbox/agent.py"
NETWORK = {
    "socket.__new__", "socket.connect", "socket.bind", "socket.getaddrinfo",
    "socket.gethostbyname", "socket.gethostbyaddr", "socket.sendto", "http.client.connect",
    "urllib.Request",
}  # fmt: skip
PROCESS = {
    "subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork",
    "os.forkpty", "os.kill", "os.killpg", "pty.spawn", "_posixsubprocess.fork_exec",
}  # fmt: skip
WRITE = {
    "os.remove", "os.rmdir", "os.rename", "os.mkdir", "os.chmod", "os.chown", "os.truncate",
    "os.link", "os.symlink", "os.utime", "os.mkfifo", "os.mknod", "os.setxattr",
    "os.removexattr", "shutil.rmtree", "shutil.copyfile", "shutil.copymode",
    "shutil.copystat", "shutil.copytree", "shutil.move",
}  # fmt: skip
NATIVE = {"ctypes.dlopen", "ctypes.dlsym", "ctypes.cdata"}
LISTING = {"os.listdir", "os.scandir", "glob.glob"}
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
# An exit code the code chose that would read as a stop at a limit is reported as 1.
LIMIT_CODES = range(124, 138)


def _inside(path, folder):
    folder = folder.rstrip("/")
    return path == folder or path.startswith(folder + "/")


def make_hook(nonce, log_path, record_fd):
    """The hook, closed over its nonce, the log's path and a private copy of stderr."""
    readable = (
        sys.prefix, sys.base_prefix, sys.exec_prefix, "/usr/lib", "/usr/local/lib", "/lib",
        "/usr/share/zoneinfo", "/etc/localtime", log_path, "/sandbox", "/dev/null",
    )  # fmt: skip
    seen = {}

    def record(kind, detail):
        key = (kind, str(detail)[:200])
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1 or len(seen) > 20:
            return  # the host keeps the first 20 distinct records
        line = "\n" + nonce + " " + json.dumps({"kind": kind, "detail": key[1]}) + "\n"
        with contextlib.suppress(OSError):
            os.write(record_fd, line.encode("utf-8", "replace"))

    def check_open(args):
        path, mode, flags = (list(args) + [None, None, None])[:3]
        try:
            path = os.fspath(path)
        except TypeError:
            return None
        if isinstance(path, bytes):
            path = path.decode("utf-8", "replace")
        if not isinstance(path, str):
            return None
        path = os.path.abspath(path)
        writing = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
            isinstance(flags, int) and flags & WRITE_FLAGS
        )
        if writing and path != "/dev/null":
            return ("write", path)
        if not any(_inside(path, p) for p in readable if p):
            return ("read_outside", path)
        return None

    def check(event, args):
        if event in NETWORK:
            return ("network", event)
        if event in PROCESS:
            return ("process", event)
        if event in WRITE:
            return ("write", f"{event} {args[0] if args else ''}")
        if event in NATIVE:
            return ("native_code", event)
        if event == "open":
            return check_open(args)
        if event in LISTING:
            target = args[0] if args and args[0] is not None else "."
            try:
                target = os.fspath(target)
            except TypeError:
                return None
            if isinstance(target, str) and not _inside(os.path.abspath(target), "/data"):
                return ("read_outside", f"{event} {target}")
        return None

    def hook(event, args):
        found = check(event, args)
        if found is not None:
            record(*found)
            raise PermissionError(f"blocked by the sandbox: {found[0]} ({found[1]})")

    return hook


def main():
    nonce = os.environ.pop("SANDBOX_NONCE", "")
    log_path = os.environ.pop("SANDBOX_LOG", "")
    guard_on = os.environ.pop("SANDBOX_GUARD", "on") == "on"
    with open(CODE_FILE, encoding="utf-8") as handle:
        source = handle.read()
    code = compile(source, "analysis.py", "exec")
    # So a traceback can show the code's lines without opening a file.
    linecache.cache["analysis.py"] = (len(source), None, source.splitlines(True), "analysis.py")
    if guard_on:
        sys.addaudithook(make_hook(nonce, log_path, os.dup(2)))
    del nonce
    for name in ("__main__", "sandbox_guard"):
        sys.modules.pop(name, None)
    scope = {"__name__": "__main__", "__builtins__": __builtins__, "LOG_PATH": log_path}
    try:
        exec(code, scope)  # noqa: S102  (inside the container only)
    except SystemExit as stop:
        status = stop.code if isinstance(stop.code, int) else 0
        return 1 if status in LIMIT_CODES else status
    except BaseException:  # noqa: BLE001  (any failure of the agent's code is reported)
        traceback.print_exc(limit=4)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
