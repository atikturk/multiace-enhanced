"""Offline Control Center camera API regression tests."""
import httpx
import pytest
from fastapi.testclient import TestClient

from .test_mock_mode import _load_main


def camera_entries():
    return [
        {
            "name": "multiACE",
            "service": "iframe",
            "stream_url": "/multiace/?panel=1",
            "enabled": True,
        },
        {
            "name": "Disabled",
            "service": "mjpegstreamer",
            "stream_url": "/disabled",
            "enabled": False,
        },
        {
            "name": "No URL",
            "service": "mjpegstreamer",
            "stream_url": "",
            "enabled": True,
        },
        {
            "name": "Display",
            "service": "iframe",
            "stream_url": "/screen/",
            "enabled": True,
        },
        {
            "name": "MJPEG",
            "service": "mjpegstreamer",
            "stream_url": "/webcam/?action=stream",
            "snapshot_url": "/webcam/?action=snapshot",
            "enabled": True,
        },
        {
            "name": "WebRTC",
            "service": "webrtc-camerastreamer",
            "stream_url": "/webrtc",
            "snapshot_url": "/snapshot",
            "enabled": True,
        },
    ]


@pytest.fixture
def camera_app(monkeypatch, tmp_path):
    main = _load_main(monkeypatch, tmp_path, mock=False)
    calls = []
    entries = camera_entries()

    async def fake_moonraker(path):
        calls.append(path)
        assert path == "/server/webcams/list"
        return {"result": {"webcams": entries}}

    monkeypatch.setattr(main, "_mr_get", fake_moonraker)
    return main, calls, entries


def test_default_camera_and_single_moonraker_query(camera_app):
    main, calls, _ = camera_app

    with TestClient(main.app) as client:
        response = client.get("/api/webcam/info")

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "MJPEG"
    assert data["kind"] == "mjpeg"
    assert data["proxy_path"] == "/api/webcam/stream"
    assert data["snapshot_path"] == "/api/webcam/snapshot"
    assert "stream_url" not in data
    assert "snapshot_url" not in data
    assert calls == ["/server/webcams/list"]

    assert [c["name"] for c in data["cameras"]] == [
        "Display", "MJPEG", "WebRTC"
    ]


@pytest.mark.parametrize(
    "requested,kind,path",
    [
        ("MJPEG", "mjpeg", "proxy_path"),
        ("WebRTC", "webrtc", "signal_path"),
        ("Display", "iframe", "iframe_url"),
        ("Unknown", "mjpeg", "proxy_path"),
    ],
)
def test_camera_selection(camera_app, requested, kind, path):
    main, calls, _ = camera_app

    with TestClient(main.app) as client:
        result = client.get(
            "/api/webcam/info", params={"cam": requested}
        ).json()

    assert result["kind"] == kind
    assert path in result
    assert len(calls) == 1

    if kind == "iframe":
        assert result["iframe_url"] == "/screen/"
    else:
        assert "stream_url" not in result
        assert "snapshot_url" not in result


def test_missing_camera(camera_app):
    main, calls, entries = camera_app
    entries.clear()

    with TestClient(main.app) as client:
        result = client.get("/api/webcam/info")

    assert result.status_code == 200
    assert result.json()["available"] is False
    assert result.json()["cameras"] == []
    assert len(calls) == 1


def test_moonraker_failure_is_reported(camera_app, monkeypatch):
    main, _, _ = camera_app

    async def failure(path):
        raise httpx.ConnectTimeout("offline")

    monkeypatch.setattr(main, "_mr_get", failure)

    with TestClient(main.app) as client:
        result = client.get("/api/webcam/info")

    assert result.status_code == 200
    assert result.json()["available"] is False
    assert "moonraker" in result.json()["reason"]


def fake_camera_network(monkeypatch, main, handler):
    original_client = httpx.AsyncClient
    transport = httpx.MockTransport(handler)

    def factory(*args, **kwargs):
        kwargs["transport"] = transport
        return original_client(*args, **kwargs)

    monkeypatch.setattr(main.httpx, "AsyncClient", factory)


def test_mjpeg_stream_is_proxied(camera_app, monkeypatch):
    main, _, _ = camera_app
    requests = []

    class MockMJPEGStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b"--frame\r\ntest-frame\r\n"

        async def aclose(self):
            pass

    def handler(request):
        requests.append((request.method, str(request.url)))
        return httpx.Response(
            200,
            headers={
                "content-type":
                "multipart/x-mixed-replace; boundary=frame"
            },
            stream=MockMJPEGStream(),
        )

    fake_camera_network(monkeypatch, main, handler)

    with TestClient(main.app) as client:
        response = client.get("/api/webcam/stream?cam=MJPEG")

    assert response.status_code == 200
    assert b"test-frame" in response.content
    assert "multipart/x-mixed-replace" in (
        response.headers["content-type"]
    )
    assert response.headers["cache-control"] == "no-store"
    assert len(requests) == 1
    assert requests[0][0] == "GET"
    assert "action=stream" in requests[0][1]


def test_webrtc_signalling_is_proxied(camera_app, monkeypatch):
    main, _, _ = camera_app
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "type": "offer",
                "id": "synthetic-offer",
                "sdp": "synthetic-sdp",
            },
        )

    fake_camera_network(monkeypatch, main, handler)

    with TestClient(main.app) as client:
        response = client.post(
            "/api/webcam/webrtc-signal?cam=WebRTC",
            json={"type": "request"},
        )

    assert response.status_code == 200
    assert response.json()["id"] == "synthetic-offer"
    assert len(requests) == 1
    assert requests[0].method == "POST"
    assert requests[0].url.path == "/webrtc"


def test_snapshot_is_proxied(camera_app, monkeypatch):
    main, _, _ = camera_app

    def handler(request):
        assert request.method == "GET"
        assert request.url.query == b"action=snapshot"
        return httpx.Response(
            200,
            content=b"synthetic-jpeg",
            headers={"content-type": "image/jpeg"},
        )

    fake_camera_network(monkeypatch, main, handler)

    with TestClient(main.app) as client:
        response = client.get(
            "/api/webcam/snapshot?cam=MJPEG"
        )

    assert response.status_code == 200
    assert response.content == b"synthetic-jpeg"
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "url", [
        "/api/webcam/stream?cam=WebRTC",
        "/api/webcam/webrtc-signal?cam=MJPEG",
    ],
)
def test_wrong_camera_protocol_is_refused(camera_app, url):
    main, _, _ = camera_app

    with TestClient(main.app) as client:
        if "webrtc-signal" in url:
            response = client.post(
                url, json={"type": "request"}
            )
        else:
            response = client.get(url)

    assert response.status_code == 503


def test_mock_mode_refuses_camera_media(monkeypatch, tmp_path):
    main = _load_main(monkeypatch, tmp_path, mock=True)

    with TestClient(main.app) as client:
        assert client.get("/api/webcam/stream").status_code == 503
        assert client.get("/api/webcam/snapshot").status_code == 503
        assert client.post(
            "/api/webcam/webrtc-signal",
            json={"type": "request"},
        ).status_code == 503
