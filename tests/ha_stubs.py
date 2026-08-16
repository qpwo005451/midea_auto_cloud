from __future__ import annotations

import importlib
import importlib.util
import sys
import types
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


_MISSING = object()
_PACKAGE_NAME = "tests_midea_auto_cloud"


def _entity_type(name: str) -> type:
    return type(name, (), {})


def build_homeassistant_stubs() -> dict[str, types.ModuleType]:
    homeassistant = types.ModuleType("homeassistant")
    components = types.ModuleType("homeassistant.components")
    helpers = types.ModuleType("homeassistant.helpers")
    const = types.ModuleType("homeassistant.const")
    config_entries = types.ModuleType("homeassistant.config_entries")
    core = types.ModuleType("homeassistant.core")
    exceptions = types.ModuleType("homeassistant.exceptions")
    entity_platform = types.ModuleType("homeassistant.helpers.entity_platform")
    event = types.ModuleType("homeassistant.helpers.event")
    update_coordinator = types.ModuleType("homeassistant.helpers.update_coordinator")
    debounce = types.ModuleType("homeassistant.helpers.debounce")
    device_registry = types.ModuleType("homeassistant.helpers.device_registry")
    entity = types.ModuleType("homeassistant.helpers.entity")

    homeassistant.__path__ = []
    components.__path__ = []
    helpers.__path__ = []

    class Platform:
        BINARY_SENSOR = "binary_sensor"
        BUTTON = "button"
        CLIMATE = "climate"
        COVER = "cover"
        FAN = "fan"
        HUMIDIFIER = "humidifier"
        LIGHT = "light"
        LOCK = "lock"
        NUMBER = "number"
        SELECT = "select"
        SENSOR = "sensor"
        SWITCH = "switch"
        TEXT = "text"
        VACUUM = "vacuum"
        WATER_HEATER = "water_heater"

    class UnitOfElectricPotential:
        pass

    class UnitOfEnergy:
        KILO_WATT_HOUR = "kWh"

    class UnitOfVolume:
        LITERS = "L"

    class UnitOfTemperature:
        pass

    class UnitOfTime:
        MINUTES = "min"

    const.Platform = Platform
    const.UnitOfElectricPotential = UnitOfElectricPotential
    const.UnitOfEnergy = UnitOfEnergy
    const.UnitOfVolume = UnitOfVolume
    const.UnitOfTemperature = UnitOfTemperature
    const.UnitOfTime = UnitOfTime

    sensor = types.ModuleType("homeassistant.components.sensor")
    sensor.SensorEntity = _entity_type("SensorEntity")
    sensor.SensorStateClass = type(
        "SensorStateClass",
        (),
        {"MEASUREMENT": "measurement", "TOTAL_INCREASING": "total_increasing"},
    )
    sensor.SensorDeviceClass = type(
        "SensorDeviceClass",
        (),
        {
            "DURATION": "duration",
            "BATTERY": "battery",
            "ENUM": "enum",
            "TIMESTAMP": "timestamp",
            "WATER": "water",
            "ENERGY": "energy",
        },
    )

    binary_sensor = types.ModuleType("homeassistant.components.binary_sensor")
    binary_sensor.BinarySensorEntity = _entity_type("BinarySensorEntity")
    binary_sensor.BinarySensorDeviceClass = type(
        "BinarySensorDeviceClass",
        (),
        {"OPENING": "opening", "PROBLEM": "problem"},
    )

    switch = types.ModuleType("homeassistant.components.switch")
    switch.SwitchEntity = _entity_type("SwitchEntity")
    switch.SwitchDeviceClass = type("SwitchDeviceClass", (), {"SWITCH": "switch"})

    select = types.ModuleType("homeassistant.components.select")
    select.SelectEntity = _entity_type("SelectEntity")
    number = types.ModuleType("homeassistant.components.number")
    number.NumberEntity = _entity_type("NumberEntity")
    lock = types.ModuleType("homeassistant.components.lock")
    lock.LockEntity = _entity_type("LockEntity")

    class ConfigEntry:
        entry_id = "test-entry"

        def async_on_unload(self, callback):
            return callback

    class HomeAssistant:
        def __init__(self):
            self.data = {}

    def callback(function):
        return function

    class HomeAssistantError(Exception):
        pass

    class DataUpdateCoordinator:
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, hass=None, logger=None, **kwargs):
            self.hass = hass
            self.config_entry = kwargs.get("config_entry")
            self.data = None

        def async_set_updated_data(self, data):
            self.data = data

    class CoordinatorEntity:
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, coordinator):
            self.coordinator = coordinator

        @property
        def name(self):
            return None

    class Entity:
        @property
        def name(self):
            return None

    class DeviceInfo(dict):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)

    class Debouncer:
        def __init__(self, **kwargs):
            self.function = kwargs.get("function")

        async def async_shutdown(self):
            return None

    class AddEntitiesCallback:
        def __call__(self, entities):
            return None

    def async_call_later(hass, delay, action):
        def cancel():
            return None

        return cancel

    config_entries.ConfigEntry = ConfigEntry
    core.CALLBACK_TYPE = object
    core.HomeAssistant = HomeAssistant
    core.callback = callback
    exceptions.HomeAssistantError = HomeAssistantError
    entity_platform.AddEntitiesCallback = AddEntitiesCallback
    event.async_call_later = async_call_later
    update_coordinator.DataUpdateCoordinator = DataUpdateCoordinator
    update_coordinator.CoordinatorEntity = CoordinatorEntity
    debounce.Debouncer = Debouncer
    device_registry.DeviceInfo = DeviceInfo
    entity.Entity = Entity
    entity.EntityCategory = type("EntityCategory", (), {"DIAGNOSTIC": "diagnostic"})

    homeassistant.const = const
    homeassistant.components = components
    homeassistant.config_entries = config_entries
    homeassistant.core = core
    homeassistant.exceptions = exceptions
    homeassistant.helpers = helpers
    components.sensor = sensor
    components.binary_sensor = binary_sensor
    components.switch = switch
    components.select = select
    components.number = number
    components.lock = lock
    helpers.entity_platform = entity_platform
    helpers.event = event
    helpers.update_coordinator = update_coordinator
    helpers.debounce = debounce
    helpers.device_registry = device_registry
    helpers.entity = entity

    return {
        "homeassistant": homeassistant,
        "homeassistant.const": const,
        "homeassistant.components": components,
        "homeassistant.components.sensor": sensor,
        "homeassistant.components.binary_sensor": binary_sensor,
        "homeassistant.components.switch": switch,
        "homeassistant.components.select": select,
        "homeassistant.components.number": number,
        "homeassistant.components.lock": lock,
        "homeassistant.config_entries": config_entries,
        "homeassistant.core": core,
        "homeassistant.exceptions": exceptions,
        "homeassistant.helpers": helpers,
        "homeassistant.helpers.entity_platform": entity_platform,
        "homeassistant.helpers.event": event,
        "homeassistant.helpers.update_coordinator": update_coordinator,
        "homeassistant.helpers.debounce": debounce,
        "homeassistant.helpers.device_registry": device_registry,
        "homeassistant.helpers.entity": entity,
    }


@contextmanager
def stub_homeassistant_modules() -> Iterator[None]:
    stubs = build_homeassistant_stubs()
    original_modules = {
        module_name: sys.modules.get(module_name, _MISSING)
        for module_name in stubs
    }
    sys.modules.update(stubs)
    try:
        yield
    finally:
        for module_name, original_module in original_modules.items():
            if original_module is _MISSING:
                sys.modules.pop(module_name, None)
            else:
                sys.modules[module_name] = original_module


def load_t0xd9_default_mapping(repo_root: Path) -> dict:
    with stub_homeassistant_modules():
        module_path = (
            repo_root
            / "custom_components"
            / "midea_auto_cloud"
            / "device_mapping"
            / "T0xD9.py"
        )
        spec = importlib.util.spec_from_file_location("tests_t0xd9_mapping", module_path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.DEVICE_MAPPING["default"]


def import_integration_modules(repo_root: Path, module_names: tuple[str, ...]) -> dict[str, types.ModuleType]:
    source_root = repo_root / "custom_components" / "midea_auto_cloud"
    package = types.ModuleType(_PACKAGE_NAME)
    package.__path__ = [str(source_root)]
    package.__package__ = _PACKAGE_NAME

    async def load_device_config(*args, **kwargs):
        return {}

    package.load_device_config = load_device_config
    original_package = sys.modules.get(_PACKAGE_NAME, _MISSING)
    imported: dict[str, types.ModuleType] = {}
    with stub_homeassistant_modules():
        sys.modules[_PACKAGE_NAME] = package
        try:
            for module_name in module_names:
                qualified_name = f"{_PACKAGE_NAME}.{module_name}"
                imported[module_name] = importlib.import_module(qualified_name)
        finally:
            for loaded_name in tuple(sys.modules):
                if loaded_name == _PACKAGE_NAME or loaded_name.startswith(f"{_PACKAGE_NAME}."):
                    sys.modules.pop(loaded_name, None)
            if original_package is not _MISSING:
                sys.modules[_PACKAGE_NAME] = original_package
    return imported
