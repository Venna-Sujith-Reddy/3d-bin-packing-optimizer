"""The browser demo runs a JavaScript port of the heuristic. These tests make
sure the port gives exactly the same packing as the Python code."""
import json
import os
import shutil
import subprocess

import pytest

from binpack3d import best_heuristic, lower_bound
from binpack3d.instances import generate

NODE = shutil.which("node")
RUNNER = os.path.join(os.path.dirname(__file__), "js_runner.mjs")


@pytest.mark.skipif(NODE is None, reason="node not installed")
@pytest.mark.parametrize("cls", ["1", "4", "5", "7", "8", "ecommerce"])
@pytest.mark.parametrize("support", [0.0, 1.0])
def test_js_matches_python(cls, support):
    items, box = generate(cls, 60, 11)
    py = best_heuristic(items, box, min_support=support)
    payload = {"items": [it.__dict__ for it in items], "box": box.__dict__, "minSupport": support}
    out = subprocess.run([NODE, RUNNER], input=json.dumps(payload), capture_output=True, text=True, check=True)
    js = json.loads(out.stdout)
    assert js["n_bins"] == py.n_bins
    assert js["method"] == py.method
    assert js["lower_bound"] == lower_bound(items, box)
    key = lambda d: (d["item_id"], d["bin"], d["x"], d["y"], d["z"], d["dx"], d["dy"], d["dz"])  # noqa: E731
    assert sorted(map(key, js["placements"])) == sorted(key(p.__dict__) for p in py.placements)
