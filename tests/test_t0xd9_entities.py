from __future__ import annotations

from types import SimpleNamespace

import pytest

from runtime_support import RecordingCoordinator, SetupDevice, load_modules


PLATFORM_MODULES = {
    "binary_sensor": "binary_sensor",
    "switch": "switch",
    "select": "select",
    "number": "number",
    "sensor": "sensor",
    "lock": "lock",
}
ENTITY_CLASSES = {
    "binary_sensor": "MideaBinarySensorEntity",
    "switch": "MideaSwitchEntity",
    "select": "MideaSelectEntity",
    "number": "MideaNumberEntity",
    "sensor": "MideaSensorEntity",
    "lock": "MideaLockEntity",
}


@pytest.mark.asyncio
async def test_real_platform_setup_creates_complete_d9_inventory(
    t0xd9_default_mapping: dict,
) -> None:
    module_names = ("platform_setup", *PLATFORM_MODULES.values())
    modules = load_modules(*module_names)
    platform_setup = modules["platform_setup"]
    device = SetupDevice()
    coordinator = RecordingCoordinator()
    coordinator.device = device
    entry = SimpleNamespace(entry_id="entry-1")
    hass = SimpleNamespace(
        data={
            "midea_auto_cloud": {
                "accounts": {
                    "entry-1": {
                        "device_list": {device.device_id: {"type": 0xD9, "sn8": device.sn8}},
                        "coordinator_map": {device.device_id: coordinator},
                    }
                }
            }
        }
    )

    async def load_device_config(*args, **kwargs):
        return t0xd9_default_mapping

    platform_setup.load_device_config = load_device_config

    for platform, module_name in PLATFORM_MODULES.items():
        created = []
        entity_class = getattr(modules[module_name], ENTITY_CLASSES[platform])
        await platform_setup.async_setup_platform_entities(
            hass,
            entry,
            created.extend,
            platform,
            lambda coord, dev, manufacturer, rationale, key, cfg, cls=entity_class: cls(
                coord, dev, manufacturer, rationale, key, cfg
            ),
        )
        expected_keys = list(t0xd9_default_mapping["entities"][platform])
        assert [entity._entity_key for entity in created] == expected_keys
        assert [entity._attr_unique_id for entity in created] == [
            f"midea_auto_cloud.{device.device_id}_{key}" for key in expected_keys
        ]

    assert "db_baby_lock" in t0xd9_default_mapping["entities"]["lock"]
    assert "db_baby_lock" not in t0xd9_default_mapping["entities"]["switch"]
    assert "dc_baby_lock" in t0xd9_default_mapping["entities"]["switch"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("value", "wire_value"),
    [(480, "480"), (10, "30"), (1500, "1440")],
)
async def test_number_clamps_and_sends_string_payload(
    value: float, wire_value: str, t0xd9_default_mapping: dict
) -> None:
    modules = load_modules("number")
    coordinator = RecordingCoordinator({"db_appointment_time": "30"})
    device = SetupDevice()
    entity = modules["number"].MideaNumberEntity(
        coordinator,
        device,
        "Midea",
        ["off", "on"],
        "db_appointment_time",
        t0xd9_default_mapping["entities"]["number"]["db_appointment_time"],
    )

    assert entity.native_min_value == 30
    assert entity.native_max_value == 1440
    assert entity.native_step == 30
    assert entity._attr_native_unit_of_measurement == "min"
    await entity.async_set_native_value(value)
    assert coordinator.attribute_calls == [("db_appointment_time", wire_value)]
