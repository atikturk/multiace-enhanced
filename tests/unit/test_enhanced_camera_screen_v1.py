"""Offline regression tests for camera screen availability and bitmap cleanup."""
import ast
import asyncio
import json
from pathlib import Path
import shutil
import subprocess

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]
MAIN = ROOT / "multiace/web/backend/main.py"
APP = ROOT / "multiace/web/frontend/app.js"


def screen_handler():
    tree = ast.parse(MAIN.read_text(encoding="utf-8"))
    node = next(
        n for n in tree.body
        if isinstance(n, ast.AsyncFunctionDef)
        and n.name == "screen_available"
    )
    node.decorator_list = []
    module = ast.Module(body=[node], type_ignores=[])
    namespace = {
        "httpx": httpx,
        "SCREEN_PROBE_URL": "http://127.0.0.1:8092/snapshot",
    }
    exec(compile(module, str(MAIN), "exec"), namespace)
    return namespace["screen_available"]


@pytest.mark.parametrize(
    "head,get,expected",
    [
        (200, 200, True),
        (401, 200, False),
        (403, 200, False),
        (404, 200, False),
        (500, 200, False),
        (405, 200, True),
        (405, 502, False),
        (501, 200, True),
    ],
)
def test_screen_probe_statuses(monkeypatch, head, get, expected):
    calls = []

    class Response:
        def __init__(self, status):
            self.status_code = status

    class Stream:
        async def __aenter__(self):
            return Response(get)

        async def __aexit__(self, *args):
            return False

    class Client:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def head(self, url):
            calls.append("HEAD")
            return Response(head)

        def stream(self, method, url):
            assert method == "GET"
            calls.append("GET")
            return Stream()

    monkeypatch.setattr(httpx, "AsyncClient", Client)

    result = asyncio.run(screen_handler()())

    assert result["available"] is expected
    assert calls == (
        ["HEAD", "GET"] if head in (405, 501)
        else ["HEAD"]
    )


def test_screen_probe_connection_failure(monkeypatch):
    class Client:
        def __init__(self, timeout):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def head(self, url):
            raise httpx.ConnectError("screen offline")

    monkeypatch.setattr(httpx, "AsyncClient", Client)

    result = asyncio.run(screen_handler()())
    assert result["available"] is False


def poll_function():
    text = APP.read_text(encoding="utf-8")
    start = "    async function pollScreen() {"
    end = "    function screenCoords(ev) {"
    assert text.count(start) == 1
    assert text.count(end) == 1
    return text[text.index(start):text.index(end)]


NODE = r"""
const fs = require('fs');
const vm = require('vm');
const source = fs.readFileSync(0, 'utf8');
const shouldThrow = process.argv[1] === 'throw';
let drawn = 0;
let closed = 0;

const canvas = {
  width: 0, height: 0,
  getContext() {
    return {
      drawImage() {
        drawn++;
        if (shouldThrow) throw Error('test canvas failure');
      }
    };
  }
};

const context = {
  pollScreenBusy: false,
  screenEtag: {value: ''},
  screenFps: {value: 0},
  frameCount: 0,
  lastFpsTs: 0,
  performance: {now: () => 1200},
  SCREEN: '/screen',
  _liveScreenCanvases: () => [canvas],
  fetch: async () => ({
    status: 200,
    ok: true,
    headers: {get: () => '"abc"'},
    blob: async () => ({})
  }),
  createImageBitmap: async () => ({
    width: 1024, height: 600,
    close: () => {closed++;}
  })
};

vm.runInNewContext(
  source + '\npollScreen()', context
).then(() => {
  process.stdout.write(JSON.stringify({
    drawn,
    closed,
    etag: context.screenEtag.value,
    busy: context.pollScreenBusy
  }));
}).catch(err => {
  process.stderr.write(String(err));
  process.exitCode = 1;
});
"""


@pytest.mark.parametrize("failure", [False, True])
def test_screen_bitmap_is_released(failure):
    assert shutil.which("node"), "Node.js required"

    result = subprocess.run(
        ["node", "-e", NODE, "throw" if failure else "ok"],
        input=poll_function(),
        text=True,
        capture_output=True,
        timeout=10,
    )

    assert result.returncode == 0, result.stderr

    data = json.loads(result.stdout)
    assert data["drawn"] == 1
    assert data["closed"] == 1
    assert data["busy"] is False
    assert data["etag"] == ("" if failure else "abc")
