from __future__ import annotations

from types import SimpleNamespace

import pytest

from runtime_support import SetupDevice, load_modules


class CoordinatorDevice(SetupDevice):
    _refresh_interval = 30
    _ip_address = None
    _cloud_queries = {}
    _calculate_set = []
    _default_values = {}
    connected = False

    def __init__(self, *, refresh_results=None, write_result=True):
        super().__init__()
        self.refresh_results = list(refresh_results or [])
        self.write_result = write_result
        self.write_calls = []

    async def refresh_status(self):
        return self.refresh_results.pop(0)

    async def set_attributes(self, attributes):
        self.write_calls.append(dict(attributes))
        return self.write_result


@pytest.mark.asyncio
async def test_cloud_only_availability_threshold_and_recovery() -> None:
    modules = load_modules("data_coordinator")
    coordinator_module = modules["data_coordinator"]
    device = CoordinatorDevice(refresh_results=[False, False, False, True])
    coordinator = coordinator_module.MideaDataUpdateCoordinator(
        SimpleNamespace(), SimpleNamespace(), device, cloud=SimpleNamespace()
    )

    results = [await coordinator.poll_device_state() for _ in range(4)]

    assert [result.available for result in results] == [True, True, False, True]
    assert coordinator._consecutive_poll_failures == 0
    assert all(result.attributes is not device.attributes for result in results)


@pytest.mark.asyncio
async def test_successful_control_mirrors_fresh_snapshots() -> None:
    modules = load_modules("data_coordinator")
    coordinator_module = modules["data_coordinator"]
    device = CoordinatorDevice(write_result=True)
    device.attributes.update({"db_program": "standard", "nested": {"value": 1}})
    coordinator = coordinator_module.MideaDataUpdateCoordinator(
        SimpleNamespace(), None, device, cloud=None
    )
    coordinator.data = coordinator._snapshot(available=True)

    await coordinator.async_set_attributes({"db_program": "mixed_wash"})
    first = coordinator.data
    await coordinator.async_set_attributes({"db_program": "cotton"})
    second = coordinator.data

    assert device.write_calls == [
        {"db_program": "mixed_wash"},
        {"db_program": "cotton"},
    ]
    assert first.attributes["db_program"] == "mixed_wash"
    assert second.attributes["db_program"] == "cotton"
    assert first is not second
    assert first.attributes is not second.attributes
    assert first.attributes["nested"] is not second.attributes["nested"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("module_name", "class_name", "entity_key", "config_platform", "action", "value"),
    [
        ("switch", "MideaSwitchEntity", "db_appointment", "switch", "async_turn_on", None),
        ("select", "MideaSelectEntity", "db_program", "select", "async_select_option", "mixed_wash"),
        ("number", "MideaNumberEntity", "db_appointment_time", "number", "async_set_native_value", 480),
        ("lock", "MideaLockEntity", "db_baby_lock", "lock", "async_lock", None),
    ],
)
async def test_entity_write_failure_propagates_without_optimistic_mirror(
    module_name: str,
    class_name: str,
    entity_key: str,
    config_platform: str,
    action: str,
    value,
    t0xd9_default_mapping: dict,
) -> None:
    modules = load_modules(module_name, "data_coordinator")
    coordinator_module = modules["data_coordinator"]
    device = CoordinatorDevice(write_result=False)
    initial = {
        "db_appointment": 0,
        "db_program": "standard",
        "db_appointment_time": "30",
        "db_baby_lock": 0,
    }
    device.attributes.update(initial)
    coordinator = coordinator_module.MideaDataUpdateCoordinator(
        SimpleNamespace(), None, device, cloud=None
    )
    coordinator.data = coordinator._snapshot(available=True)
    entity_class = getattr(modules[module_name], class_name)
    entity = entity_class(
        coordinator,
        device,
        "Midea",
        ["off", "on"],
        entity_key,
        t0xd9_default_mapping["entities"][config_platform][entity_key],
    )
    method = getattr(entity, action)

    with pytest.raises(coordinator_module.HomeAssistantError):
        if value is None:
            await method()
        else:
            await method(value)

    assert device.attributes == initial
    assert coordinator.data.attributes == initial
