"""The 3D Cells viewer is contributed via the generic ``get_viewers()`` seam.

Pure test — no vivarium-workbench needed. Mirrors v2ecoli's workbench-viewer
contract test: the descriptor must declare an ``embed-3d`` viewer that requires
the ``3d_pack`` capability and names the ``viva_parsimony`` viewer bundle, so the
workbench surfaces exactly one per-study card (with the Open-in-panel /
Open-in-new-tab chooser) wherever a study advertises a 3D pack.
"""
from __future__ import annotations

import sys
import types

import yaml

from viva_mgen import workbench_viewers


def test_get_viewers_declares_the_embed_3d_card():
    viewers = workbench_viewers.get_viewers(".")
    assert isinstance(viewers, list)
    three_d = [v for v in viewers if v.get("kind") == "embed-3d"]   # beside the Explorer's card, if installed
    assert len(three_d) == 1
    v = three_d[0]
    assert v["kind"] == "embed-3d"
    assert v["requires"] == ["3d_pack"]
    assert v["bundle_package"] == "viva_parsimony"
    assert v["title"] == "3D Cells"
    # id must be url-safe for the workbench route ([a-z0-9][a-z0-9_-]*)
    assert v["id"] and v["id"][0].isalnum()


def test_the_workspace_turns_on_the_plugin_that_shows_get_viewers_cards():
    """The workbench shows ``get_viewers()`` cards only through its ``viewers-bridge`` plugin,
    which a workspace must enable (opt-in since vivarium-workbench#1900). Without it the 3D
    Cells card and the Whole-Cell Explorer's are declared but never appear."""
    assert workbench_viewers.get_viewers("."), "this workspace declares viewer cards"
    ws = yaml.safe_load(open("workspace.yaml", encoding="utf-8"))
    assert "viewers-bridge" in (ws.get("plugins") or [])


def test_workspace_hosts_a_viewer_url_for_every_3d_study():
    """Each pack named in ``ui.viz_viewer_urls`` is how the card opens the hosted
    full-mesh viewer; keep the keys aligned with the committed packs so a study's
    card resolves a viewer_url rather than the ellipsoid-prone local copy."""
    ws = yaml.safe_load(open("workspace.yaml", encoding="utf-8"))
    # the parsimony-3d plugin now coexists with the per-study get_viewers card
    urls = (ws.get("ui") or {}).get("viz_viewer_urls") or {}
    assert {"mgen_maritan_baseline", "mgen_reproduction_driven"} <= set(urls)


# The Whole-Cell Explorer's card: handed on when its package loads, left out (alone) when it does not.

def _explorer_package(monkeypatch, explorer_viewer):
    pkg = types.ModuleType("viva_wholecell_explorer")
    mod = types.ModuleType("viva_wholecell_explorer.workbench_viewers")
    mod.explorer_viewer = explorer_viewer
    pkg.workbench_viewers = mod
    monkeypatch.setitem(sys.modules, "viva_wholecell_explorer", pkg)
    monkeypatch.setitem(sys.modules, "viva_wholecell_explorer.workbench_viewers", mod)


def test_the_explorer_card_is_the_packages_own_after_3d_cells(monkeypatch, tmp_path):
    card = {"id": "an-explorer", "kind": "launcher"}
    asked = []
    _explorer_package(monkeypatch, lambda ws: asked.append(ws) or card)
    viewers = workbench_viewers.get_viewers(tmp_path)
    assert [v["id"] for v in viewers[:-1]] == ["mgen-3d"]
    assert viewers[-1] is card and asked == [tmp_path]


def test_without_the_explorer_only_3d_cells(monkeypatch, tmp_path):
    for name in ("viva_wholecell_explorer", "viva_wholecell_explorer.workbench_viewers"):
        monkeypatch.setitem(sys.modules, name, None)                          # import fails
    assert [v["id"] for v in workbench_viewers.get_viewers(tmp_path)] == ["mgen-3d"]


def test_a_broken_explorer_drops_its_card_and_says_why(monkeypatch, tmp_path, caplog):
    def broken(ws):
        raise RuntimeError("no model identity")
    _explorer_package(monkeypatch, broken)
    with caplog.at_level("WARNING"):
        assert [v["id"] for v in workbench_viewers.get_viewers(tmp_path)] == ["mgen-3d"]
    assert "no model identity" in caplog.text
