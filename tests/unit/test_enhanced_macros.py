"""Enhanced 2.0 macro discovery tests."""
import asyncio

from .test_mock_mode import _load_main, mock_client


def test_mock_macro_api(mock_client):
    r = mock_client.get("/api/enhanced/macros")
    assert r.status_code == 200
    data = r.json()
    assert data["mock"] is True
    assert data["counts"]["visible"] >= 25
    assert data["counts"]["visible"] == sum(
        len(items) for items in data["categorized"].values()
    )
    assert any(
        item["name"] == "ACEG__Status"
        for item in data["all"]
    )
    assert set(data["categorized"]) == {
        "multiace", "print", "calibration",
        "filament", "other",
    }


def test_real_macro_grouping_and_visibility(monkeypatch, tmp_path):
    main = _load_main(monkeypatch, tmp_path, mock=False)

    async def fake_get(path):
        if path == "/printer/objects/list":
            return {"result": {"objects": [
                "gcode_macro ACE_STATUS",
                "gcode_macro PAUSE",
                "gcode_macro BED_MESH_CALIBRATE",
                "gcode_macro LOAD_FILAMENT",
                "gcode_macro CUSTOM",
                "gcode_macro _PRIVATE",
                "gcode_macro WRAPPER",
                "gcode_macro ACEH__UPDATE_TEST",
            ]}}
        if path == "/printer/objects/query?configfile":
            return {"result": {"status": {
                "configfile": {"settings": {
                    "gcode_macro wrapper": {
                        "rename_existing": "WRAPPER_BASE"
                    }
                }}
            }}}
        raise AssertionError(path)

    monkeypatch.setattr(main, "_mr_get", fake_get)
    data = asyncio.run(main.list_enhanced_macros(None))

    assert data["counts"] == {
        "all": 8, "visible": 5, "hidden": 3
    }
    assert all(
        len(data["categorized"][group]) == 1
        for group in (
            "multiace", "print", "calibration",
            "filament", "other"
        )
    )
    assert {x["name"] for x in data["hidden"]} == {
        "_PRIVATE", "WRAPPER", "ACEH__UPDATE_TEST"
    }
