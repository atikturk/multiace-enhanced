"""Enhanced 2.0 motion controls: mock isolation and server guards."""

from .test_mock_mode import _load_main


def test_mock_motion_simulation(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=True)

    async def forbidden(*args, **kwargs):
        raise AssertionError("Mock motion contacted Moonraker")

    monkeypatch.setattr(main, "_mr_get", forbidden)
    monkeypatch.setattr(main, "_mr_post", forbidden)

    with TestClient(main.app) as client:
        base = "/api/enhanced/motion"

        state = client.get(base).json()
        assert state["mock"] is True
        assert state["homed_axes"] == ""

        assert client.post(
            base, json={"action": "jog", "axis": "X", "step": 10}
        ).status_code == 409

        result = client.post(
            base, json={"action": "home", "axis": "X"}
        )
        assert result.status_code == 200
        assert result.json()["homed_axes"] == "x"

        result = client.post(
            base, json={"action": "jog", "axis": "X", "step": 10}
        )
        assert result.status_code == 200
        assert result.json()["position"]["X"] == 10

        assert client.post(
            base, json={"action": "jog", "axis": "X", "step": 999}
        ).status_code == 400

        result = client.post(
            base, json={"action": "motors_off"}
        )
        assert result.status_code == 200
        assert result.json()["homed_axes"] == ""


def test_live_motion_guards(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=False)
    sent = []

    status = {
        "toolhead": {
            "homed_axes": "xyz",
            "position": [0, 0, 0, 0],
        },
        "print_stats": {"state": "standby"},
    }

    async def fake_status():
        return status

    async def fake_post(path, body=None, timeout=30.0):
        sent.append(body["script"])
        return {"result": "ok"}

    monkeypatch.setattr(main, "_print_status", fake_status)
    monkeypatch.setattr(main, "_mr_post", fake_post)
    monkeypatch.setattr(main, "_homing_active", lambda: False)

    with TestClient(main.app) as client:
        base = "/api/enhanced/motion"

        status["print_stats"]["state"] = "printing"
        assert client.post(
            base, json={"action": "jog", "axis": "X", "step": 10}
        ).status_code == 409
        assert sent == []

        status["print_stats"]["state"] = "standby"
        status["toolhead"]["homed_axes"] = ""
        assert client.post(
            base, json={"action": "jog", "axis": "X", "step": 10}
        ).status_code == 409
        assert sent == []

        status["toolhead"]["homed_axes"] = "xyz"
        result = client.post(
            base, json={"action": "jog", "axis": "X", "step": 10}
        )
        assert result.status_code == 200
        assert "G1 X10 F6000" in sent[-1]

        result = client.post(
            base, json={"action": "home", "axis": "Z"}
        )
        assert result.status_code == 200
        assert sent[-1] == "G28 Z"

        result = client.post(
            base, json={"action": "motors_off"}
        )
        assert result.status_code == 200
        assert sent[-1] == "M84"
