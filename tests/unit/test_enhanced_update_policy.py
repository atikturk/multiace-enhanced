
"""Enhanced update policy must block installation until rollback is ready."""
import pytest
from fastapi.testclient import TestClient

from .test_mock_mode import _load_main


@pytest.mark.parametrize("mock_mode", [True, False])
def test_update_policy_and_apply_guard(monkeypatch, tmp_path, mock_mode):
    main = _load_main(monkeypatch, tmp_path, mock=mock_mode)
    monkeypatch.setattr(main, "MULTIACE_MANAGED", False)

    async def forbidden(*args, **kwargs):
        raise AssertionError("Updater must not run")

    monkeypatch.setattr(main, "_run_update_script", forbidden)

    with TestClient(main.app) as client:
        status = client.get("/api/update/status")
        assert status.status_code == 200
        policy = status.json()
        assert policy["enhanced_repo"] == "atikturk/multiace-enhanced"
        assert policy["upstream_repo"] == "decay71/multiACE"
        assert policy["apply_ready"] is False
        assert policy["apply_block_reason"] == (
            "verified_backup_and_rollback_pending"
        )

        response = client.post("/api/update/apply")
        assert response.status_code == 409
        assert "rollback" in response.json()["detail"]


def test_apply_policy_is_not_controlled_by_request_parameters(
        monkeypatch, tmp_path):
    main = _load_main(monkeypatch, tmp_path, mock=True)
    monkeypatch.setattr(main, "MULTIACE_MANAGED", False)

    async def forbidden(*args, **kwargs):
        raise AssertionError("Updater must not run")

    monkeypatch.setattr(main, "_run_update_script", forbidden)

    with TestClient(main.app) as client:
        for url in (
            "/api/update/apply?force=true",
            "/api/update/apply?force=false",
        ):
            assert client.post(url).status_code == 409
