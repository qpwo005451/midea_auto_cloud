from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

from ha_stubs import import_integration_modules


REPO_ROOT = Path(__file__).resolve().parents[1]


def load_modules(*module_names: str) -> dict[str, Any]:
    return import_integration_modules(REPO_ROOT, tuple(module_names))


def make_device(device_module, *, cloud=None, attributes: dict | None = None):
    # Synthetic package modules are removed after import; silence stack-inspecting logs.
    for level in ("debug", "info", "warning", "error"):
        setattr(device_module.MideaLogger, level, staticmethod(lambda *args, **kwargs: None))
    device = device_module.MiedaDevice(
        name="Test D9",
        device_id=123456,
        device_type=0xD9,
        ip_address=None,
        port=None,
        token=None,
        key=None,
        protocol=3,
        model="D9-test",
        subtype=None,
        manufacturer_code="0000",
        category=None,
        connected=True,
        sn="test-sn",
        sn8="testsn8",
        lua_file=None,
        cloud=cloud,
    )
    if attributes:
        device.attributes.update(attributes)
    return device


class RecordingCoordinator:
    def __init__(self, attributes: dict | None = None, *, fail: Exception | None = None):
        self.hass = SimpleNamespace()
        self.config_entry = None
        self.data = SimpleNamespace(attributes=dict(attributes or {}), available=True)
        self.fail = fail
        self.attribute_calls: list[tuple[str, Any]] = []
        self.attributes_calls: list[dict] = []

    async def async_set_attribute(self, attribute: str, value: Any) -> None:
        if self.fail:
            raise self.fail
        self.attribute_calls.append((attribute, value))

    async def async_set_attributes(self, attributes: dict) -> None:
        if self.fail:
            raise self.fail
        self.attributes_calls.append(dict(attributes))


class SetupDevice:
    device_id = 123456
    device_name = "Test D9"
    device_type = 0xD9
    sn = "test-sn"
    sn8 = "testsn8"
    model = "D9-test"
    subtype = None
    category = None

    def __init__(self):
        self._attributes = {}

    @property
    def attributes(self):
        return self._attributes

    def register_update(self, callback):
        return None


class UnsupportedCloudResponse:
    pass


def recognized_cloud(device_module, responses=None, *, control_result=True, control_error=None):
    base = device_module.MSmartHomeCloud

    class FakeMSmartHomeCloud(base):
        def __init__(self):
            self.responses = list(responses or [])
            self.calls = []
            self.controls = []
            self._lua_status_analysis_error = False
            self._lua_status_analysis_msg = None

        async def get_device_status(self, **kwargs):
            self.calls.append(dict(kwargs))
            response = self.responses.pop(0)
            self._lua_status_analysis_error = isinstance(response, UnsupportedCloudResponse)
            self._lua_status_analysis_msg = (
                "lua analysis exception" if self._lua_status_analysis_error else None
            )
            return None if self._lua_status_analysis_error else response

        async def send_device_control(self, **kwargs):
            self.controls.append(dict(kwargs))
            if control_error is not None:
                raise control_error
            return control_result

    return FakeMSmartHomeCloud()
