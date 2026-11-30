"""Verify physical PTFE routes with a single ACE in multi mode."""
import json
from pathlib import Path
import shutil
import subprocess

import pytest

APP = (
    Path(__file__).resolve().parents[2]
    / "multiace/web/frontend/app.js"
)


def extract_wiring_function():
    source = APP.read_text(encoding="utf-8")
    start = "    function recomputeWiring() {"
    end = "    function scheduleWiringRecompute() {"

    assert source.count(start) == 1
    assert source.count(end) == 1

    return source[
        source.index(start):
        source.index(end)
    ]


def test_single_ace_has_static_physical_route_branch():
    code = extract_wiring_function()

    assert (
        'state.mode === "multi" && connectedAces.length >= 1'
        in code
    )
    assert "for (const sl of ace.slots || [])" in code
    assert 'kind: "tube"' in code


@pytest.mark.skipif(
    shutil.which("node") is None,
    reason="Node.js not installed",
)
@pytest.mark.parametrize("with_filament", [False, True])
def test_one_ace_draws_four_physical_tubes(with_filament):
    javascript = r"""
const fs = require('fs');
const vm = require('vm');

const functionCode = fs.readFileSync(0, 'utf8');
const filamentLoaded = process.argv[1] === 'true';

function rect(left, top, width, height) {
  return {
    left, top, width, height,
    right: left + width,
    bottom: top + height
  };
}

const container = {
  getBoundingClientRect: () => rect(0, 0, 1000, 700),
  querySelector: (selector) => ({
    getBoundingClientRect: () =>
      selector === '.ace-grid'
        ? rect(0, 100, 700, 350)
        : rect(0, 510, 1000, 25)
  })
};

const slotEls = {};
const thEls = {};

for (let i = 0; i < 4; i++) {
  slotEls[`0_${i}`] = {
    getBoundingClientRect: () =>
      rect(180 + i * 110, 220, 90, 155),
    closest: () => ({
      getBoundingClientRect: () =>
        rect(150, 100, 560, 350)
    })
  };

  thEls[i] = {
    getBoundingClientRect: () =>
      rect(170 + i * 225, 550, 120, 150)
  };
}

const context = {
  wiringContainerEl: {value: container},
  wiringPaths: {value: []},
  wiringViewBox: {value: ''},
  uiTheme: {value: 'new'},
  slotEls,
  thEls,
  state: {
    mode: 'multi',
    aces: [{
      idx: 0,
      connected: true,
      slots: [0, 1, 2, 3].map(idx => ({idx}))
    }],
    toolheads: [0, 1, 2, 3].map(idx => ({
      idx,
      module_exist: true,
      manual: false,
      feeder: false
    })),
    wiring: filamentLoaded
      ? [{ace: 0, slot: 0, toolhead: 0, color: '#ff0000'}]
      : []
  }
};

vm.runInNewContext(
  functionCode + '\nrecomputeWiring();',
  context
);

process.stdout.write(JSON.stringify(context.wiringPaths.value));
"""

    result = subprocess.run(
        [
            "node", "-e", javascript,
            "true" if with_filament else "false",
        ],
        input=extract_wiring_function(),
        text=True,
        capture_output=True,
        timeout=10,
    )

    assert result.returncode == 0, result.stderr

    paths = json.loads(result.stdout)

    tubes = [
        p for p in paths
        if p.get("kind") == "tube"
        and not p.get("trunk")
    ]

    assert len(tubes) == 4
    assert {p["slot"] for p in tubes} == {0, 1, 2, 3}
    assert {p["toolhead"] for p in tubes} == {0, 1, 2, 3}
    assert all(p["d"].startswith("M") for p in tubes)

    filaments = [
        p for p in paths
        if p.get("kind") == "filament"
    ]

    assert len(filaments) == (1 if with_filament else 0)
