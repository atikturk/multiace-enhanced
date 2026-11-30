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
