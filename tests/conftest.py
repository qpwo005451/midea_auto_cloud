from __future__ import annotations

from pathlib import Path

import pytest

from ha_stubs import load_t0xd9_default_mapping


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def t0xd9_default_mapping(repo_root: Path) -> dict:
    return load_t0xd9_default_mapping(repo_root)
