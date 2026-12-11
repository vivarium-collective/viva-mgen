"""Vivarium-workbench analysis viewers contributed by viva-mgen.

The workbench (vivarium-workbench) discovers a ``<pkg>.workbench_viewers`` module
on the **workspace package** (and every installed ``pbg-*`` distribution) and calls
its ``get_viewers(ws_root)`` to render extra viewer cards on the study/Analyses
page. This is the generic, reusable contribution seam — the same one v2ecoli uses
for its 3D E. coli viewer (``v2ecoli.structural.workbench_viewers``). We use it to
surface the **3D Cells** viewer for M. genitalium.

The viewer is declared as an ``embed-3d`` tool with ``requires=["3d_pack"]``: the
workbench capability-matches it against the studies that advertise a 3D pack
(``vivarium_workbench.lib.analysis_tools_3d.studies_with_3d_pack``), which counts
BOTH a study's local ``viz/3d/*.pack.json`` packs AND a hosted pack declared in
``workspace.yaml`` ``ui.viz_viewer_urls``. So exactly one card appears per study
that has a 3D view (s01-maritan-baseline, s02-reproduction-driven), and clicking
it offers the standard **"Open in panel" / "Open in new tab"** chooser.

Because ``workspace.yaml`` ``ui.viz_viewer_urls`` maps each pack name to its hosted
(Cloudflare R2) viewer URL, the card opens that hosted full-mesh viewer directly.
Where no hosted URL is configured, the workbench serves the committed local pack
through the viewer bundle that ``bundle_package`` (``viva_parsimony``) ships, under
``/contributed-viewer/viva_parsimony/`` — so the card still works offline / in a
published bundle (coarse LODs).

This replaces the former ``parsimony-3d`` rail *panel* (which globbed every
``*.pack.json`` across the published bundle, including report-tree copies, and so
listed each pack three times — some rendering only ellipsoid placeholders). The
per-study ``embed-3d`` match is grouped by study, so the gallery is exactly the two
real, mesh-backed packs.

Discovery is on the **top-level** workspace package (``viva_mgen``) only — not on
submodules — which is why this lives at ``viva_mgen/workbench_viewers.py`` even
though the pack is built under ``viva_mgen.structural``.
"""
from __future__ import annotations


def get_viewers(ws_root) -> list:
    """Contribute the **3D Cells** viewer (``embed-3d``).

    Surfaced wherever a study advertises a 3D pack — a local
    ``viz/3d/*.pack.json`` or a hosted ``ui.viz_viewer_urls`` entry. The workbench
    matches it against those packs and opens the hosted view, or serves a local
    pack through the ``viva_parsimony`` viewer bundle.
    """
    return [
        {
            "id": "mgen-3d",
            "icon": "cell",
            "title": "3D Cells",
            "description": (
                "Open an interactive 3D molecular view of the M. genitalium "
                "cell — every molecule placed in real 3D space by parsimony "
                "packing — in the structural viewer."
            ),
            "kind": "embed-3d",
            "requires": ["3d_pack"],
            "bundle_package": "viva_parsimony",
        },
    ]
