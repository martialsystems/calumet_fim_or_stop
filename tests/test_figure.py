# Copyright (c) 2026 Martial Systems LLC

from pathlib import Path

import pytest

from calumetfim.errors import GateError
from calumetfim.figure import (
    STOP_FIG_NAME,
    restamp_stop_schematic,
    stop_copy,
    write_stop_schematic,
)
from calumetfim.pipeline import stage0_fixture

REPO = Path(__file__).resolve().parents[1]
STAGE_A = REPO / "logs" / "live" / "stage_a_report.json"
README = (REPO / "README.md").read_text(encoding="utf-8")


def test_readme_uses_live_stop_not_fixture_four_wet() -> None:
    assert f"logs/live/{STOP_FIG_NAME}" in README
    assert "four_wet.png" not in README
    assert "](logs/stage0_fixture/" not in README


def test_stop_copy_from_stage_a_json() -> None:
    import json

    report = json.loads(STAGE_A.read_text(encoding="utf-8"))
    title, hand_lab, lib_lab, n_line, footer = stop_copy(report)
    assert "do not overlap" in title
    assert "04040001" in hand_lab
    assert "07120003" in lib_lab
    assert n_line == "finite HAND cells on window: 0"
    assert "Not a FIRM" in footer


def test_restamp_stop_schematic_from_json_only(tmp_path: Path) -> None:
    dest = tmp_path / STOP_FIG_NAME
    out = restamp_stop_schematic(STAGE_A, dest=dest)
    assert out == dest
    assert dest.is_file() and dest.stat().st_size > 0


def test_stop_schematic_refuses_nonempty_overlap(tmp_path: Path) -> None:
    report = {
        "huc8_hand": "04040001",
        "huc8_library": "07120003",
        "overlap_empty": False,
        "window": {"n_hand_finite": 12},
    }
    with pytest.raises(GateError, match="empty overlap"):
        write_stop_schematic(tmp_path / STOP_FIG_NAME, report)


def test_fixture_still_writes_four_wet(tmp_path: Path) -> None:
    stage0_fixture(tmp_path)
    assert (tmp_path / "four_wet.png").is_file()
    assert not (tmp_path / STOP_FIG_NAME).is_file()
