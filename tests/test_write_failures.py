from __future__ import annotations

from types import SimpleNamespace

import pytest

from runtime_support import (
    RecordingCoordinator,
    SetupDevice,
    load_modules,
    make_device,
    recognized_cloud,
)


@pytest.mark.asyncio
async def test_coordinator_failed_write_raises_and_does_not_mirror_attributes() -> None:
    modules = load_modules("data_coordinator")
    coordinator_class = modules["data_coordinator"].MideaDataUpdateCoordinator
    error_class = modules["data_coordinator"].HomeAssistantError

    class Device:
        device_name = "Test D9"
        device_id = 123456
        _refresh_interval = 30
        _calculate_set = []
        _default_values = {}
        attributes = {"db_program": "standard"}

        async def set_attributes(self, attributes):
            return False

    coordinator = coordinator_class(
        SimpleNamespace(), SimpleNamespace(), Device(), cloud=None
    )
    coordinator.data = modules["data_coordinator"].MideaDeviceData(
        attributes={"db_program": "standard"}, available=True, connected=True
    )

    with pytest.raises(error_class):
        await coordinator.async_set_attributes({"db_program": "mixed_wash"})
    assert coordinator.data.attributes["db_program"] == "standard"
    assert coordinator.device.attributes["db_program"] == "standard"


@pytest.mark.asyncio
async def test_select_failed_write_keeps_last_option(t0xd9_default_mapping: dict) -> None:
    modules = load_modules("select", "data_coordinator")
    error = modules["data_coordinator"].HomeAssistantError("transport failed")
    coordinator = RecordingCoordinator({"db_program": "standard"}, fail=error)
    device = SetupDevice()
    device.attributes["db_program"] = "standard"
    entity = modules["select"].MideaSelectEntity(
        coordinator,
        device,
        "Midea",
        ["off", "on"],
        "db_program",
        t0xd9_default_mapping["entities"]["select"]["db_program"],
    )
    entity._last_option = "standard"

    with pytest.raises(type(error)):
        await entity.async_select_option("mixed_wash")
    assert entity._last_option == "standard"
    assert entity.current_option == "standard"


@pytest.mark.asyncio
@pytest.mark.parametrize("use_multiple", [False, True])
@pytest.mark.parametrize("transport", ["false", "exception"])
async def test_failed_location_write_restores_location_state(
    use_multiple: bool, transport: str
) -> None:
    modules = load_modules("core.device")
    cloud = recognized_cloud(
        modules["core.device"],
        control_result=False,
        control_error=RuntimeError("transport failed") if transport == "exception" else None,
    )
    device = make_device(
        modules["core.device"],
        cloud=cloud,
        attributes={
            "db_position": 1,
            "db_location": 1,
            "db_location_selection": "left",
        },
    )
    before = dict(device.attributes)

    async def write_location():
        if use_multiple:
            return await device.set_attributes({"db_location_selection": "right"})
        return await device.set_attribute("db_location_selection", "right")

    if transport == "exception":
        with pytest.raises(RuntimeError, match="transport failed"):
            await write_location()
    else:
        assert await write_location() is False

    assert device.attributes["db_location"] == before["db_location"]
    assert device.attributes["db_location_selection"] == before["db_location_selection"]


@pytest.mark.asyncio
@pytest.mark.parametrize("use_multiple", [False, True])
async def test_successful_location_write_commits_derived_location(
    use_multiple: bool,
) -> None:
    modules = load_modules("core.device")
    cloud = recognized_cloud(modules["core.device"], control_result=True)
    device = make_device(
        modules["core.device"],
        cloud=cloud,
        attributes={
            "db_position": 1,
            "db_location": 1,
            "db_location_selection": "left",
        },
    )

    if use_multiple:
        result = await device.set_attributes({"db_location_selection": "right"})
    else:
        result = await device.set_attribute("db_location_selection", "right")

    assert result is True
    assert cloud.controls[0]["control"] == {
        "db_location_selection": "right",
        "db_location": 2,
    }
    assert device.attributes["db_location"] == 2
