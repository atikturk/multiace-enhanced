"""Actual SVG PTFE route intersection tests using Node.js."""
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "multiace/web/frontend/app.js"


def wiring_function():
    source = APP.read_text(encoding="utf-8")
    start = "    function recomputeWiring() {"
    end = "    function scheduleWiringRecompute() {"
    assert source.count(start) == 1
    assert source.count(end) == 1
    return source[source.index(start):source.index(end)]


JS = r"""
const fs = require('fs');
const vm = require('vm');
const source = fs.readFileSync(0, 'utf8');
const loaded = process.argv[1] === 'true';

function rect(x, y, w, h) {
  return {left:x, top:y, width:w, height:h,
          right:x+w, bottom:y+h};
}

// Match the relative source/target positions of the real panel.
const sourceX = [168, 303, 437, 571];
const targetX = [231, 524, 816, 1109];

const slotEls = {};
const thEls = {};

for (let i = 0; i < 4; i++) {
  slotEls[`0_${i}`] = {
    getBoundingClientRect: () =>
      rect(sourceX[i] - 45, 190, 90, 163),
    closest: () => ({
      getBoundingClientRect: () =>
        rect(90, 15, 560, 338)
    })
  };

  thEls[i] = {
    getBoundingClientRect: () =>
      rect(targetX[i] - 40, 500, 80, 150)
  };
}

const container = {
  getBoundingClientRect: () => rect(0, 0, 1250, 700),
  querySelector: selector => ({
    getBoundingClientRect: () =>
      selector === '.ace-grid'
        ? rect(90, 15, 560, 338)
        : rect(90, 466, 1160, 25)
  })
};

const context = {
  wiringContainerEl: {value:container},
  wiringPaths: {value:[]},
  wiringViewBox: {value:''},
  uiTheme: {value:'new'},
  slotEls,
  thEls,
  state: {
    mode:'multi',
    aces:[{
      idx:0,
      connected:true,
      slots:[0,1,2,3].map(idx => ({idx}))
    }],
    toolheads:[0,1,2,3].map(idx => ({
      idx, module_exist:true, manual:false, feeder:false
    })),
    wiring:loaded
      ? [{ace:0, slot:0, toolhead:0, color:'#ff0000'}]
      : []
  }
};

vm.runInNewContext(source + '\nrecomputeWiring();', context);
process.stdout.write(JSON.stringify(context.wiringPaths.value));
"""


def points(path):
    tokens = re.findall(
        r"[MVHL]|-?(?:\d+(?:\.\d*)?|\.\d+)", path
    )
    result = []
    i = 0
    x = y = 0.0

    while i < len(tokens):
        op = tokens[i]
        i += 1

        if op in ("M", "L"):
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
        elif op == "H":
            x = float(tokens[i])
            i += 1
        elif op == "V":
            y = float(tokens[i])
            i += 1
        else:
            raise AssertionError("Unknown SVG operation: " + op)

        result.append((x, y))

    return result


def segments(path):
    vertices = points(path)
    result = []

    for a, b in zip(vertices, vertices[1:]):
        if a == b:
            continue

        assert a[0] == b[0] or a[1] == b[1], (
            "Unexpected diagonal in single-ACE route"
        )
        result.append((a, b))

    return result


def overlap(a1, a2, b1, b2):
    return max(min(a1, a2), min(b1, b2)) <= min(
        max(a1, a2), max(b1, b2)
    )


def crossing(seg_a, seg_b):
    (ax, ay), (bx, by) = seg_a
    (cx, cy), (dx, dy) = seg_b

    av = ax == bx
    bv = cx == dx

    if av and bv:
        return ax == cx and overlap(ay, by, cy, dy)

    if not av and not bv:
        return ay == cy and overlap(ax, bx, cx, dx)

    if av:
        return (
            overlap(ay, by, cy, dy)
            and overlap(cx, cx, ax, bx)
        ) if bv else (
            min(ay, by) <= cy <= max(ay, by)
            and min(cx, dx) <= ax <= max(cx, dx)
        )

    return (
        min(ax, bx) <= cx <= max(ax, bx)
        and min(cy, dy) <= ay <= max(cy, dy)
    )


def render(loaded):
    assert shutil.which("node"), "Node.js is required"

    result = subprocess.run(
        ["node", "-e", JS, "true" if loaded else "false"],
        input=wiring_function(),
        text=True,
        capture_output=True,
        timeout=15,
    )

    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_single_ace_lane_order_is_reversed():
    source = wiring_function()
    assert "connectedAces.length === 1" in source
    assert "count - i : i + 1" in source


def test_multiace_lane_order_is_preserved():
    source = wiring_function()
    assert "count - i : i + 1" in source
    assert "connectedAces.length > 1" not in source


def test_four_ptfe_routes_do_not_intersect_when_empty():
    check_geometry(False)


def test_four_ptfe_routes_do_not_intersect_when_loaded():
    check_geometry(True)


def check_geometry(loaded):
    paths = render(loaded)
    tubes = [p for p in paths if p.get("kind") == "tube"]
    branches = [p for p in tubes if not p.get("trunk")]
    trunks = [p for p in tubes if p.get("trunk")]
    filaments = [
        p for p in paths if p.get("kind") == "filament"
    ]

    assert len(branches) == 4
    assert len(trunks) == 4
    assert len(filaments) == (1 if loaded else 0)

    assert {
        (p["slot"], p["toolhead"]) for p in branches
    } == {(0, 0), (1, 1), (2, 2), (3, 3)}

    routes = {}

    for head in range(4):
        route = [
            p for p in tubes
            if p["toolhead"] == head
        ]
        assert len(route) == 2
        routes[head] = [
            segment
            for p in route
            for segment in segments(p["d"])
        ]

    # Every pair of different physical PTFE routes
    # must be geometrically disjoint.
    for a in range(4):
        for b in range(a + 1, 4):
            for segment_a in routes[a]:
                for segment_b in routes[b]:
                    assert not crossing(
                        segment_a, segment_b
                    ), f"PTFE crossing: T{a+1} / T{b+1}"
