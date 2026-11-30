"""Enhanced 2.0 read-only diagnostics API."""

from .test_mock_mode import _load_main


def test_mock_diagnostics(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=True)

    async def forbidden(*args, **kwargs):
        raise AssertionError("Demo diagnostics contacted Moonraker")

    monkeypatch.setattr(main, "_mr_get", forbidden)

    with TestClient(main.app) as client:
        r = client.get("/api/enhanced/diagnostics")
        assert r.status_code == 200
        data = r.json()
        assert data["mock"] is True
        assert len(data["services"]) == 4
        assert len(data["sources"]) == 4

        r = client.get(
            "/api/enhanced/diagnostics/logs",
            params={"source": "web", "level": "error"},
        )
        assert r.status_code == 200
        assert r.json()["total"] == 1
        assert r.json()["lines"][0]["level"] == "error"

        r = client.get(
            "/api/enhanced/diagnostics/logs",
            params={"source": "web", "query": "retry"},
        )
        assert r.json()["total"] == 1

        r = client.get(
            "/api/enhanced/diagnostics/download",
            params={"source": "web"},
        )
        assert r.status_code == 200
        assert "attachment" in r.headers["content-disposition"]

        assert client.get(
            "/api/enhanced/diagnostics/download",
            params={"source": "../../etc/passwd"},
        ).status_code == 400


def test_live_diagnostics_log_allowlist(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=False)
    monkeypatch.setattr(main, "MULTIACE_PRINTER_DATA", str(tmp_path))

    logdir = tmp_path / "logs"
    logdir.mkdir()
    (logdir / "multiace_web.log").write_text(
        "INFO ready\\nWARNING retry\\nERROR failure\\n"
    )

    with TestClient(main.app) as client:
        r = client.get(
            "/api/enhanced/diagnostics/logs",
            params={"source": "web", "level": "error"},
        )
        assert r.status_code == 200
        assert r.json()["total"] == 1
        assert "failure" in r.json()["lines"][0]["text"]

        assert client.get(
            "/api/enhanced/diagnostics/logs",
            params={"source": "unknown"},
        ).status_code == 400

        r = client.get(
            "/api/enhanced/diagnostics/download",
            params={"source": "web"},
        )
        assert r.status_code == 200
        assert b"ERROR failure" in r.content


def test_live_spoolman_diagnostic_status(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=False)

    async def fake_mr(path, *args, **kwargs):
        if path == "/server/info":
            return {"result": {"klippy_state": "ready"}}
        return {}

    async def fake_spoolman():
        return {"ok": True, "version": "test"}

    monkeypatch.setattr(main, "_mr_get", fake_mr)
    monkeypatch.setattr(main, "spoolman_ping", fake_spoolman)
    monkeypatch.setattr(main, "MULTIACE_PRINTER_DATA", str(tmp_path))

    with TestClient(main.app) as client:
        result = client.get("/api/enhanced/diagnostics")
        assert result.status_code == 200
        states = {
            item["id"]: item["state"]
            for item in result.json()["services"]
        }
        assert states["web"] == "online"
        assert states["moonraker"] == "online"
        assert states["klipper"] == "ready"
        assert states["spoolman"] == "online"


def test_diagnostics_rejects_log_symlink_escape(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=False)
    monkeypatch.setattr(main, "MULTIACE_PRINTER_DATA", str(tmp_path))

    logdir = tmp_path / "logs"
    logdir.mkdir()

    outside = tmp_path / "outside.log"
    outside.write_text("SECRET OUTSIDE LOG")
    (logdir / "multiace_web.log").symlink_to(outside)

    with TestClient(main.app) as client:
        result = client.get(
            "/api/enhanced/diagnostics/download",
            params={"source": "web"},
        )
        assert result.status_code == 403
        assert b"SECRET OUTSIDE LOG" not in result.content


def test_ace_connection_snapshot_classification(monkeypatch, tmp_path):
    main = _load_main(monkeypatch, tmp_path, mock=True)
    sample = [
        {"idx": 0, "connected": True, "model": "ACE Pro"},
        {"idx": 1, "connected": False,
         "connect_error": "USB disconnected"},
        {"idx": 2, "connected": False, "fw_hold": True},
        {"idx": 3},
    ]

    result = main._diag_ace_snapshot(sample)
    assert [a["state"] for a in result] == [
        "online", "offline", "held", "unknown"
    ]
    assert result[1]["connect_error"] == "USB disconnected"
    assert main._diag_ace_snapshot(sample, demo=True)[1]["state"] == "demo"
    assert main._diag_ace_snapshot(None) == []


def test_live_diagnostics_reports_ace_connections(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=False)
    calls = []

    async def fake_mr(path, *args, **kwargs):
        assert path == "/server/info"
        return {"result": {"klippy_state": "ready"}}

    async def fake_state():
        calls.append("read")
        return {"ace": {"aces": [
            {"idx": 0, "connected": True, "model": "ACE Pro"},
            {"idx": 1, "connected": False,
             "connect_error": "No USB device"},
        ]}}

    async def fake_spoolman():
        return {"ok": False, "reason": "no_url"}

    monkeypatch.setattr(main, "_mr_get", fake_mr)
    monkeypatch.setattr(main, "_query_state_gated", fake_state)
    monkeypatch.setattr(main, "spoolman_ping", fake_spoolman)
    monkeypatch.setattr(main, "MULTIACE_PRINTER_DATA", str(tmp_path))

    with TestClient(main.app) as client:
        response = client.get("/api/enhanced/diagnostics")

    assert response.status_code == 200
    data = response.json()
    assert data["aces_available"] is True
    assert [item["state"] for item in data["aces"]] == [
        "online", "offline"
    ]
    assert data["aces"][1]["connect_error"] == "No USB device"
    assert calls == ["read"]


def test_diagnostics_does_not_query_ace_if_klipper_unready(
        monkeypatch, tmp_path):
    from fastapi.testclient import TestClient

    main = _load_main(monkeypatch, tmp_path, mock=False)

    async def fake_mr(path, *args, **kwargs):
        return {"result": {"klippy_state": "startup"}}

    async def forbidden():
        raise AssertionError("ACE state queried while Klipper unavailable")

    async def fake_spoolman():
        return {"ok": False, "reason": "no_url"}

    monkeypatch.setattr(main, "_mr_get", fake_mr)
    monkeypatch.setattr(main, "_query_state_gated", forbidden)
    monkeypatch.setattr(main, "spoolman_ping", fake_spoolman)
    monkeypatch.setattr(main, "MULTIACE_PRINTER_DATA", str(tmp_path))

    with TestClient(main.app) as client:
        response = client.get("/api/enhanced/diagnostics")

    assert response.status_code == 200
    assert response.json()["aces"] == []
    assert response.json()["aces_available"] is False
