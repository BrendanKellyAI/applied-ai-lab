"""S5 E6's arm options: image detail, no images, the confirm instructions, and the image token
count the estimate uses."""

from pathlib import Path

from lab.agent.agent_estimate import image_tokens
from lab.agent.config import load_experiment
from lab.agent.instructions import INSTRUCTIONS, first_message
from lab.agent.run import load_cases

ROOT = Path(__file__).parents[2]
E6 = ROOT / "episodes" / "s5-e6-multimodal-agents"
IMAGES = ROOT / "datasets" / "halvard-cases" / "images"


def _photo_case():
    return next(c for c in load_cases(["dev"], ("D-005",)))


def test_configs_run_only_the_cases_with_photos():
    for name, size in (("config.yaml", 60), ("config-dev.yaml", 14)):
        experiment = load_experiment(E6 / name)
        cases = load_cases(experiment.cases, experiment.case_ids)
        assert len(cases) == size
        assert all(any(a.images for a in c.facts.appliances) for c in cases)
        assert [a.name for a in experiment.arms] == ["read", "read-low", "ask", "confirm"]


def test_read_is_the_reference_agent_unchanged():
    read = load_experiment(E6 / "config.yaml").arms[0]
    assert (read.images, read.image_detail, read.instructions) == ("attach", "high", "baseline")


def test_image_detail_and_no_images_reach_the_first_message():
    case = _photo_case()
    low = first_message(
        case.facts, case.message, "a@example.test", attach_images=True, detail="low"
    )
    assert low.images and all(i.detail == "low" for i in low.images)
    none = first_message(case.facts, case.message, "a@example.test", attach_images=False)
    assert not none.images and "(images not shown to you)" in none.text


def test_confirm_is_the_baseline_plus_a_photo_section():
    assert INSTRUCTIONS["confirm"].startswith(INSTRUCTIONS["baseline"])
    assert "do not guess" in INSTRUCTIONS["confirm"]


def test_low_detail_fits_each_image_in_512_pixels():
    receipt = IMAGES / "T-003-receipt.png"  # 560 by 760
    plate = IMAGES / "T-003-rating-plate.png"  # 640 by 300
    assert (image_tokens(receipt), image_tokens(plate)) == (519, 240)
    assert (image_tokens(receipt, "low"), image_tokens(plate, "low")) == (231, 154)
