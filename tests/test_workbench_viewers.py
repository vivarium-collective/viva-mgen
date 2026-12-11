"""The 3D Cells viewer is contributed via the generic ``get_viewers()`` seam.

Pure test — no vivarium-workbench needed. Mirrors v2ecoli's workbench-viewer
contract test: the descriptor must declare an ``embed-3d`` viewer that requires
the ``3d_pack`` capability and names the ``viva_parsimony`` viewer bundle, so the
workbench surfaces exactly one per-study card (with the Open-in-panel /
Open-in-new-tab chooser) wherever a study advertises a 3D pack.
"""
from __future__ import annotations

import yaml

from viva_mgen import workbench_viewers


def test_get_viewers_declares_the_embed_3d_card():
    viewers = workbench_viewers.get_viewers(".")
    assert isinstance(viewers, list) and len(viewers) == 1
    v = viewers[0]
    assert v["kind"] == "embed-3d"
    assert v["requires"] == ["3d_pack"]
    assert v["bundle_package"] == "viva_parsimony"
    assert v["title"] == "3D Cells"
    # id must be url-safe for the workbench route ([a-z0-9][a-z0-9_-]*)
    assert v["id"] and v["id"][0].isalnum()


def test_workspace_hosts_a_viewer_url_for_every_3d_study():
    """Each pack named in ``ui.viz_viewer_urls`` is how the card opens the hosted
    full-mesh viewer; keep the keys aligned with the committed packs so a study's
    card resolves a viewer_url rather than the ellipsoid-prone local copy."""
    ws = yaml.safe_load(open("workspace.yaml", encoding="utf-8"))
    # the old rail panel is retired in favour of the get_viewers card
    assert "parsimony-3d" not in (ws.get("plugins") or [])
    urls = (ws.get("ui") or {}).get("viz_viewer_urls") or {}
    assert {"mgen_maritan_baseline", "mgen_reproduction_driven"} <= set(urls)
