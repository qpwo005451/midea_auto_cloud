from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from ha_stubs import load_t0xd9_default_mapping


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def t0xd9_default_mapping(repo_root: Path) -> dict:
    return load_t0xd9_default_mapping(repo_root)


@pytest.fixture(scope="session")
def t0xd9_expected_mapping(repo_root: Path) -> dict:
    fixture_path = repo_root / "tests" / "fixtures" / "t0xd9_deployed_contract.json"
    raw = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert "db_baby_lock" in raw["entities"]["switch"]
    assert "lock" not in raw["entities"] or "db_baby_lock" not in raw["entities"]["lock"]

    expected = copy.deepcopy(raw)
    expected["entities"]["switch"].pop("db_baby_lock")
    expected["entities"]["lock"] = {
        "db_baby_lock": {
            "rationale": [0, 1],
            "translation_key": "child_lock",
        }
    }
    return expected
