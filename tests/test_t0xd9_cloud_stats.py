from __future__ import annotations

from types import SimpleNamespace

import pytest

from runtime_support import load_modules


DUAL_STAT_KEYS = {
    "cloud_water_month_da",
    "cloud_water_month_db",
    "cloud_water_year_da",
    "cloud_water_year_db",
    "cloud_power_month_da",
    "cloud_power_month_db",
    "cloud_power_year_da",
    "cloud_power_year_db",
}


def test_d9_cloud_stats_injection_preserves_sensors_and_adds_exact_dual_set(
    t0xd9_default_mapping: dict,
) -> None:
    modules = load_modules("device_mapping._cloud_stats")
    cloud_stats = modules["device_mapping._cloud_stats"]
    original_sensor_keys = set(t0xd9_default_mapping["entities"]["sensor"])

    merged = cloud_stats.merge_cloud_stats_mapping(t0xd9_default_mapping, 0xD9)
    merged_sensors = merged["entities"]["sensor"]

    assert set(t0xd9_default_mapping["entities"]["sensor"]) == original_sensor_keys
    assert set(merged_sensors) - original_sensor_keys == DUAL_STAT_KEYS
    assert merged["cloud_queries"] == {
        "water_power": {"interval": 300, "dual_drum": True}
    }
    for key in DUAL_STAT_KEYS:
        sensor = merged_sensors[key]
        assert sensor["state_class"] == "total_increasing"
        if "water" in key:
            assert sensor["device_class"] == "water"
            assert sensor["unit_of_measurement"] == "L"
        else:
            assert sensor["device_class"] == "energy"
            assert sensor["unit_of_measurement"] == "kWh"


@pytest.mark.asyncio
async def test_d9_cloud_stats_keep_da_db_month_year_totals_separate() -> None:
    modules = load_modules("data_coordinator", "core.cloud")
    coordinator_module = modules["data_coordinator"]
    cloud_module = modules["core.cloud"]
    month = {
        "da": {
            "water": [{"amount": 1000}, {"amount": "2500"}],
            "power": [{"amount": 10000}, {"amount": "5000"}],
        },
        "db": {
            "water": [{"amount": 4000}],
            "power": [{"amount": 20000}],
        },
    }
    year = {
        "da": {"water": [{"amount": 10000}], "power": [{"amount": 30000}]},
        "db": {"water": [{"amount": 20000}], "power": [{"amount": 40000}]},
    }

    class FakeCloud(cloud_module.MeijuCloud):
        def __init__(self):
            self.calls = []

        async def query_wash_water_power(self, appliance_id, **kwargs):
            self.calls.append((appliance_id, dict(kwargs)))
            return month if kwargs["result_type"] == 2 else year

    cloud = FakeCloud()
    attributes = {}
    device = SimpleNamespace(
        device_name="Test D9",
        device_id=123456,
        device_type=0xD9,
        _refresh_interval=30,
        _ip_address=None,
        _cloud_queries={"water_power": {"interval": 300, "dual_drum": True}},
        attributes=attributes,
        _attributes=attributes,
        connected=False,
    )
    coordinator = coordinator_module.MideaDataUpdateCoordinator(
        SimpleNamespace(), SimpleNamespace(), device, cloud=cloud
    )

    await coordinator._poll_cloud_stats()

    assert [call[1]["result_type"] for call in cloud.calls] == [2, 3]
    assert all(call[1]["device_type"] == 0xD9 for call in cloud.calls)
    assert all(len(call[1]["time"]) == 8 for call in cloud.calls)
    assert device.attributes == {
        "cloud_water_month_da": 3.5,
        "cloud_power_month_da": 1.5,
        "cloud_water_month_db": 4.0,
        "cloud_power_month_db": 2.0,
        "cloud_water_year_da": 10.0,
        "cloud_power_year_da": 3.0,
        "cloud_water_year_db": 20.0,
        "cloud_power_year_db": 4.0,
    }
