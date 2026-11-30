"""Demo G-code API isolation."""

from .test_mock_mode import _load_main


def test_mock_gcode_isolation(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=True)

    class ForbiddenClient:
        def __init__(self, *args, **kwargs):
            raise AssertionError("Demo contacted Moonraker")

    monkeypatch.setattr(main.httpx, "AsyncClient", ForbiddenClient)

    with TestClient(main.app) as client:
        response = client.post(
            "/api/plugin-api/gcode?mock=0",
            json={"script": "SET_ACE_MODE MODE=multi"},
        )

    assert response.status_code == 200
    assert response.json()["mock"] is True
    assert response.json()["script"] == "SET_ACE_MODE MODE=multi"
