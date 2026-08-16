from __future__ import annotations

import pytest

from runtime_support import RecordingCoordinator, SetupDevice, load_modules, make_device


class _Unsupported:
    pass


def _recognized_cloud(device_module, responses):
    base = device_module.MSmartHomeCloud

    class FakeMSmartHomeCloud(base):
        def __init__(self):
            self.responses = list(responses)
            self.calls = []
            self.controls = []
            self._lua_status_analysis_error = False
            self._lua_status_analysis_msg = None

        async def get_device_status(self, **kwargs):
            self.calls.append(dict(kwargs))
            response = self.responses.pop(0)
            self._lua_status_analysis_error = response is _Unsupported
            self._lua_status_analysis_msg = "lua analysis exception" if response is _Unsupported else None
            return None if response is _Unsupported else response

        async def send_device_control(self, **kwargs):
            self.controls.append(dict(kwargs))
            return True

    return FakeMSmartHomeCloud()


@pytest.mark.asyncio
async def test_dual_drum_polling_keeps_both_channels_and_skips_unsupported_query() -> None:
    modules = load_modules("core.device")
    cloud = _recognized_cloud(
        modules["core.device"],
        [
            {"db_program": "mixed_wash", "db_running_status": "off"},
            {"dc_program": "cotton", "dc_running_status": "off"},
            _Unsupported,
            {"dc_program": "fiber"},
            {"dc_program": "wool"},
        ],
    )
    device = make_device(
        modules["core.device"],
        cloud=cloud,
        attributes={"db_position": 1, "db_location": 1},
    )
    device.set_queries([{"query_type": "db"}, {"query_type": "dc"}])

    assert await device.refresh_status() is True
    assert [call["query"]["query_type"] for call in cloud.calls] == ["db", "dc"]
    assert device.attributes["db_program"] == "mixed_wash"
    assert device.attributes["dc_program"] == "cotton"

    assert await device.refresh_status() is True
    assert await device.refresh_status() is True
    assert [call["query"]["query_type"] for call in cloud.calls] == ["db", "dc", "db", "dc", "dc"]
    assert device._skipped_queries == {(("query_type", "db"),)}
    assert device.attributes["dc_program"] == "wool"


@pytest.mark.asyncio
async def test_entity_boundary_payloads_preserve_wire_values(t0xd9_default_mapping: dict) -> None:
    modules = load_modules("select", "number", "switch", "lock")
    attributes = {
        "db_program": "standard",
        "db_appointment_time": "30",
        "db_appointment": 0,
        "db_baby_lock": 0,
    }
    coordinator = RecordingCoordinator(attributes)
    device = SetupDevice()
    device.attributes.update(attributes)
    entities = t0xd9_default_mapping["entities"]

    select = modules["select"].MideaSelectEntity(
        coordinator, device, "Midea", ["off", "on"], "db_program", entities["select"]["db_program"]
    )
    number = modules["number"].MideaNumberEntity(
        coordinator, device, "Midea", ["off", "on"], "db_appointment_time", entities["number"]["db_appointment_time"]
    )
    switch = modules["switch"].MideaSwitchEntity(
        coordinator, device, "Midea", ["off", "on"], "db_appointment", entities["switch"]["db_appointment"]
    )
    lock = modules["lock"].MideaLockEntity(
        coordinator, device, "Midea", ["off", "on"], "db_baby_lock", entities["lock"]["db_baby_lock"]
    )

    await select.async_select_option("mixed_wash")
    await number.async_set_native_value(480)
    await switch.async_turn_on()
    await lock.async_lock()

    assert coordinator.attributes_calls == [
        {"db_program": "mixed_wash"},
        {"db_baby_lock": 1},
    ]
    assert coordinator.attribute_calls == [
        ("db_appointment_time", "480"),
        ("db_appointment", 1),
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("db_position", "expected_location"),
    [(1, 1), (0, 2)],
)
async def test_device_boundary_db_payloads_include_computed_location(
    db_position: int, expected_location: int
) -> None:
    modules = load_modules("core.device")
    cloud = _recognized_cloud(modules["core.device"], [])
    device = make_device(
        modules["core.device"],
        cloud=cloud,
        attributes={
            "db_position": db_position,
            "db_location": 1,
            "db_program": "standard",
            "db_appointment_time": "30",
            "db_appointment": 0,
        },
    )

    assert await device.set_attributes({"db_program": "mixed_wash"}) is True
    assert await device.set_attributes({"db_appointment_time": "480"}) is True
    assert await device.set_attributes({"db_appointment": 1}) is True

    controls = [call["control"] for call in cloud.controls]
    assert controls == [
        {"db_program": "mixed_wash", "db_location": expected_location},
        {"db_appointment_time": "480", "db_location": expected_location},
        {"db_appointment": 1, "db_location": expected_location},
    ]


@pytest.mark.asyncio
async def test_device_boundary_dc_write_has_no_location_side_effects() -> None:
    modules = load_modules("core.device")
    cloud = _recognized_cloud(modules["core.device"], [])
    device = make_device(
        modules["core.device"],
        cloud=cloud,
        attributes={
            "db_position": 0,
            "db_location": 1,
            "db_location_selection": "left",
            "dc_program": "cotton",
        },
    )

    before = dict(device.attributes)
    assert await device.set_attributes({"dc_program": "fiber"}) is True
    control = cloud.controls[0]["control"]
    assert control == {"dc_program": "fiber"}
    assert device.attributes["db_location"] == before["db_location"]
    assert device.attributes["db_location_selection"] == before["db_location_selection"]


@pytest.mark.asyncio
async def test_invalid_db_position_preserves_current_location() -> None:
    modules = load_modules("core.device")
    cloud = _recognized_cloud(modules["core.device"], [])
    device = make_device(
        modules["core.device"],
        cloud=cloud,
        attributes={
            "db_position": 7,
            "db_location": 1,
            "db_program": "standard",
        },
    )

    assert await device.set_attributes({"db_program": "mixed_wash"}) is True
    assert cloud.controls[0]["control"] == {
        "db_program": "mixed_wash",
        "db_location": 1,
    }
    assert device.attributes["db_location"] == 1


@pytest.mark.asyncio
async def test_ordinary_db_write_never_commits_centralized_selection_route() -> None:
    modules = load_modules("core.device")
    cloud = _recognized_cloud(modules["core.device"], [])
    device = make_device(
        modules["core.device"],
        cloud=cloud,
        attributes={
            "db_position": 0,
            "db_location": 1,
            "db_location_selection": "left",
            "db_program": "standard",
        },
    )
    device.set_centralized(["db_location_selection"])
    before = dict(device.attributes)

    assert await device.set_attributes({"db_program": "mixed_wash"}) is True
    assert cloud.controls[0]["control"] == {
        "db_location_selection": "left",
        "db_program": "mixed_wash",
        "db_location": 2,
    }
    assert device.attributes["db_location"] == before["db_location"]
    assert device.attributes["db_location_selection"] == before["db_location_selection"]
