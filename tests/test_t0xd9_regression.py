from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest


def _read_translation(repo_root: Path, language: str) -> dict:
    translation_path = repo_root / "custom_components" / "midea_auto_cloud" / "translations" / language
    return json.loads(translation_path.read_text(encoding="utf-8"))


def test_t0xd9_default_queries_include_db_and_dc(t0xd9_default_mapping: dict) -> None:
    queries = t0xd9_default_mapping["queries"]
    assert queries, "T0xD9 default queries should not be empty"

    query_types = []
    for index, query in enumerate(queries):
        assert isinstance(query, dict), f"T0xD9 query entry {index} should be a dict, got {type(query).__name__}"
        assert "query_type" in query, f"T0xD9 query entry {index} is missing query_type: {query}"
        query_types.append(query["query_type"])

    assert {"db", "dc"} <= set(query_types), (
        "T0xD9 default queries should include both drum channels; "
        f"got query types {sorted(query_types)}"
    )


def test_t0xd9_mapping_exposes_required_dual_drum_entities(t0xd9_default_mapping: dict) -> None:
    entities = t0xd9_default_mapping["entities"]
    required_by_platform = {
        "switch": {"db_wash_dry_link", "dc_appointment", "db_appointment"},
        "select": {"dc_program"},
        "number": {"dc_appointment_time", "db_appointment_time"},
        "sensor": {
            "dc_running_status",
            "dc_appointment_end_time",
            "db_appointment_end_time",
        },
    }

    missing = {
        platform: sorted(required - set(entities.get(platform, {})))
        for platform, required in required_by_platform.items()
        if required - set(entities.get(platform, {}))
    }
    assert not missing, f"T0xD9 is missing required D9 entities: {missing}"


def test_t0xd9_mapping_does_not_expose_dc_location_selection(t0xd9_default_mapping: dict) -> None:
    all_entity_keys = {
        entity_key
        for platform_entities in t0xd9_default_mapping["entities"].values()
        for entity_key in platform_entities
    }
    assert "dc_location_selection" not in all_entity_keys


@pytest.mark.parametrize("language", ["en.json", "zh-Hans.json"])
def test_t0xd9_translation_effective_keys_and_select_states(
    repo_root: Path, language: str, t0xd9_default_mapping: dict
) -> None:
    data = _read_translation(repo_root, language)
    translations = data["entity"]
    missing_entities = []
    missing_states = []

    for platform, platform_entities in t0xd9_default_mapping["entities"].items():
        translated_platform = translations.get(platform, {})
        for entity_key, config in platform_entities.items():
            effective_key = config.get("translation_key", entity_key)
            translated_entity = translated_platform.get(effective_key)
            if not isinstance(translated_entity, dict):
                missing_entities.append(f"{platform}.{effective_key}")
                continue
            if platform != "select":
                continue

            states = translated_entity.get("state", {})
            option_keys = set((config.get("options") or {}).keys())
            translatable_options = {
                key for key in option_keys
                if re.fullmatch(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?", key)
            }
            actual_keys = {
                key for key, label in states.items()
                if isinstance(label, str) and label.strip()
            }
            absent = sorted(translatable_options - actual_keys)
            if absent:
                missing_states.append(f"{effective_key}: {absent}")
            assert not (option_keys - translatable_options) & set(states), (
                f"{language} {effective_key} exposes non-ASCII raw options as translation state keys"
            )
            if effective_key in {"db_program", "dc_program"}:
                assert set(states) == option_keys, (
                    f"{language} {effective_key} state keys differ from its exact option set"
                )

    assert not missing_entities, f"{language} missing effective entity keys: {missing_entities}"
    assert not missing_states, f"{language} missing non-empty select states: {missing_states}"

@pytest.mark.parametrize("language", ["en.json", "zh-Hans.json"])
def test_translation_state_keys_are_hassfest_compatible(
    repo_root: Path, language: str
) -> None:
    translations = _read_translation(repo_root, language)["entity"]
    invalid = []
    pattern = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")

    for platform, entities in translations.items():
        if not isinstance(entities, dict):
            continue
        for entity_key, config in entities.items():
            if not isinstance(config, dict):
                continue
            for state_key in config.get("state", {}):
                if not pattern.fullmatch(state_key):
                    invalid.append(f"{platform}.{entity_key}.state.{state_key}")

    assert not invalid, f"{language} has hassfest-invalid state keys: {invalid}"


def test_integration_declares_config_entry_only_schema(repo_root: Path) -> None:
    init_path = repo_root / "custom_components" / "midea_auto_cloud" / "__init__.py"
    tree = ast.parse(init_path.read_text(encoding="utf-8"))

    has_cv_import = any(
        isinstance(node, ast.Import)
        and any(
            alias.name == "homeassistant.helpers.config_validation" and alias.asname == "cv"
            for alias in node.names
        )
        for node in tree.body
    )
    schema_assignments = [
        node for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "CONFIG_SCHEMA"
            for target in node.targets
        )
    ]

    assert has_cv_import
    assert len(schema_assignments) == 1
    value = schema_assignments[0].value
    assert isinstance(value, ast.Call)
    assert isinstance(value.func, ast.Attribute)
    assert isinstance(value.func.value, ast.Name) and value.func.value.id == "cv"
    assert value.func.attr == "config_entry_only_config_schema"
    assert len(value.args) == 1
    assert isinstance(value.args[0], ast.Name) and value.args[0].id == "DOMAIN"


def _read_deployed_contract(repo_root: Path) -> dict:
    fixture_path = repo_root / "tests" / "fixtures" / "t0xd9_deployed_contract.json"
    return json.loads(fixture_path.read_text(encoding="utf-8"))


def test_t0xd9_complete_mapping_contract(
    t0xd9_default_mapping: dict, t0xd9_expected_mapping: dict
) -> None:
    assert t0xd9_default_mapping == t0xd9_expected_mapping


def test_t0xd9_db_program_options_match_deployed_contract(
    repo_root: Path, t0xd9_default_mapping: dict
) -> None:
    expected = _read_deployed_contract(repo_root)["entities"]["select"]["db_program"]["options"]
    actual = t0xd9_default_mapping["entities"]["select"]["db_program"]["options"]
    assert actual == expected


def test_t0xd9_dc_program_options_match_deployed_contract(
    repo_root: Path, t0xd9_default_mapping: dict
) -> None:
    expected = _read_deployed_contract(repo_root)["entities"]["select"]["dc_program"]["options"]
    actual = t0xd9_default_mapping["entities"]["select"]["dc_program"]["options"]
    assert actual == expected


def test_candidate_manifest_metadata(repo_root: Path) -> None:
    manifest_path = repo_root / "custom_components" / "midea_auto_cloud" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["domain"] == "midea_auto_cloud"
    assert manifest["requirements"] == ["lupa>=2.0"]
    assert manifest["codeowners"] == ["@qpwo005451"]
    assert manifest["documentation"] == "https://github.com/qpwo005451/midea_auto_cloud#readme"
    assert manifest["issue_tracker"] == "https://github.com/qpwo005451/midea_auto_cloud/issues"
    assert manifest["version"] == "v0.4.13-d9.2"
