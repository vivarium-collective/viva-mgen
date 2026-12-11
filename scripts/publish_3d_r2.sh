#!/bin/zsh
# Publish viva-mgen's 3D molecular viewer (and, optionally, its packs/meshes) to
# Cloudflare R2, where the read-only hub card streams them from.
#
# Context: the hub "3D Cells" card (contributed by viva_mgen/workbench_viewers.py)
# opens the hosted viewer declared in workspace.yaml `ui.viz_viewer_urls`:
#     https://pub-….r2.dev/mgen-3d/viewer/index.html?file=…/<study>/viz/3d/<pack>.pack.json
# The viewer bundle itself is viva-parsimony's (viva_parsimony/viewer/) — the SAME
# code the in-repo/offline bundle uses — so a viewer change (e.g. the resizable
# side panel) reaches the hub ONLY when this script re-uploads mgen-3d/viewer/.
#
# This mirrors v2ecoli/3d-ecoli's structural/publish/04_publish_r2.sh, adapted to
# viva-mgen's own `mgen-3d/` prefix and its `?file=` (single-pack) boot. Unlike
# those, viva-mgen's packs are pre-built and committed, so there is no build step —
# the default run just republishes the viewer.
#
# ── Manual deploy only (never CI): it needs R2 credentials and writes to the
#    shared public bucket. Run it from a machine that has the creds file. ──
#
# Usage:
#   VERSION=53 ./scripts/publish_3d_r2.sh            # republish the viewer (bump VERSION each run)
#   SYNC_PACKS=1 ./scripts/publish_3d_r2.sh          # also sync packs + metas + committed (lod0/1) meshes
#
# NB: the repo commits only the coarse lod0/lod1 meshes (the full LOD set is
# ~350 MB/study and lives only on R2). SYNC_PACKS therefore refreshes the packs,
# metas and coarse meshes but never deletes R2's finer tiers (no --delete). To
# republish a freshly rebuilt full-LOD pack, point BUILD_DIR at that build output.
set -e

# ── config ───────────────────────────────────────────────────────────────
VERSION=${VERSION:-52}                       # ?v=N cache-bust — BUMP on every viewer change
CREDS=${CREDS:-/Users/eranagmon/code/r2-deploy/creds.env}
# The canonical viewer bundle (viva-parsimony). Override if your checkout differs.
VIEWER_SRC=${VIEWER_SRC:-/Users/eranagmon/code/viva-parsimony/viva_parsimony/viewer}
WS_ROOT=${WS_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}
BUILD_DIR=${BUILD_DIR:-$WS_ROOT/workspace/studies}   # per-study viz/3d lives here
PUB_BASE="https://pub-eb913fbbdc584bd7add047c823570b13.r2.dev"
BUCKET="s3://vivarium-3d/mgen-3d"
STUDIES=(s01-maritan-baseline s02-reproduction-driven)

[[ -f "$CREDS" ]] || { echo "::error:: creds not found at $CREDS"; exit 1; }
[[ -f "$VIEWER_SRC/viewer.js" ]] || { echo "::error:: viewer bundle not found at $VIEWER_SRC (is viva-parsimony checked out on main?)"; exit 1; }

set -a; source "$CREDS"; set +a
export AWS_ACCESS_KEY_ID=$R2_ACCESS_KEY_ID
export AWS_SECRET_ACCESS_KEY=$R2_SECRET_ACCESS_KEY
export AWS_DEFAULT_REGION=us-east-1
export AWS_REQUEST_CHECKSUM_CALCULATION=when_required   # else R2 rejects checksums
EP="https://${R2_ACCOUNT_ID}.r2.cloudflarestorage.com"

STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT

# ── viewer bundle → mgen-3d/viewer/ (with the ?v cache-bust bumped) ─────────
# viewer.js imports ./vr.js and ./vr-helpers.js, so all three MUST ship together
# (viewer.js alone 404s its imports and white-screens the viewer). index.html is
# stamped with ?v=$VERSION so returning visitors fetch the fresh viewer.js.
echo "==== viewer bundle (v=$VERSION) → $BUCKET/viewer ===="; date
sed -E "s#viewer\\.js\\?v=[0-9]+#viewer.js?v=${VERSION}#g" "$VIEWER_SRC/index.html" > "$STAGE/index.html"
aws s3 cp "$STAGE/index.html"          "$BUCKET/viewer/index.html"    --endpoint-url "$EP" --content-type text/html
aws s3 cp "$VIEWER_SRC/viewer.js"      "$BUCKET/viewer/viewer.js"     --endpoint-url "$EP" --content-type application/javascript
aws s3 cp "$VIEWER_SRC/vr.js"          "$BUCKET/viewer/vr.js"         --endpoint-url "$EP" --content-type application/javascript
aws s3 cp "$VIEWER_SRC/vr-helpers.js"  "$BUCKET/viewer/vr-helpers.js" --endpoint-url "$EP" --content-type application/javascript
aws s3 cp "$VIEWER_SRC/obj-worker.js"  "$BUCKET/viewer/obj-worker.js" --endpoint-url "$EP" --content-type application/javascript

# ── (optional) packs + metas + committed meshes → mgen-3d/<study>/viz/3d/ ───
if [[ "${SYNC_PACKS:-0}" == "1" ]]; then
  for s in "${STUDIES[@]}"; do
    SRC="$BUILD_DIR/$s/viz/3d"
    [[ -d "$SRC" ]] || { echo "  skip $s (no $SRC)"; continue; }
    echo "==== $s: packs + metas → $BUCKET/$s/viz/3d ===="; date
    for f in "$SRC"/*.pack.json "$SRC"/*.meta.json; do
      [[ -f "$f" ]] && aws s3 cp "$f" "$BUCKET/$s/viz/3d/$(basename "$f")" --endpoint-url "$EP" --content-type application/json
    done
    if [[ -d "$SRC/meshes" ]]; then
      echo "==== $s: meshes (coarse; no --delete) → $BUCKET/$s/viz/3d/meshes ===="; date
      aws s3 sync "$SRC/meshes" "$BUCKET/$s/viz/3d/meshes" --endpoint-url "$EP" --size-only --content-type text/plain --exclude "*.bin" | tail -1
    fi
  done
fi

echo "PUBLISHED v=$VERSION → $PUB_BASE/mgen-3d/viewer/index.html"; date
