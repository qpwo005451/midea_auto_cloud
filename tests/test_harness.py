from __future__ import annotations

import importlib.metadata
import platform
import struct
import sys
from pathlib import Path

import aiofiles
import aiohttp
import Crypto
import lupa
import requests

from ha_stubs import import_integration_modules, load_t0xd9_default_mapping


DIRECT_VERSIONS = {
    "aiofiles": "24.1.0",
    "aiohttp": "3.11.18",
    "lupa": "2.4",
    "pycryptodome": "3.23.0",
    "requests": "2.32.3",
    "pytest": "8.3.5",
    "pytest-asyncio": "0.25.3",
}
TARGET_MODULES = (
    "device_mapping.T0xD9",
    "select",
    "number",
    "lock",
    "platform_setup",
    "core.device",
    "data_coordinator",
)


def test_clean_python_312_environment() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    expected_prefix = (repo_root / ".venv").resolve()
    actual_prefix = Path(sys.prefix).resolve()

    assert sys.version_info[:2] == (3, 12)
    assert platform.python_implementation() == "CPython"
    assert struct.calcsize("P") * 8 == 64
    assert actual_prefix == expected_prefix
    assert sys.prefix != sys.base_prefix

    for module in (aiofiles, aiohttp, Crypto, lupa, requests):
        module_file = Path(module.__file__).resolve()
        assert module_file.is_relative_to(actual_prefix), module_file

    for package, version in DIRECT_VERSIONS.items():
        assert importlib.metadata.version(package) == version


def test_upstream_modules_import_with_explicit_stubs() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    modules = import_integration_modules(repo_root, TARGET_MODULES)
    assert tuple(modules) == TARGET_MODULES
    source_root = (repo_root / "custom_components" / "midea_auto_cloud").resolve()
    for module in modules.values():
        assert Path(module.__file__).resolve().is_relative_to(source_root)

    mapping = load_t0xd9_default_mapping(repo_root)
    assert mapping["queries"]
    assert mapping["entities"]
