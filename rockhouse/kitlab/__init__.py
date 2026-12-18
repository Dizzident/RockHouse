"""Kit research prototype: fewer stone shapes and less machining per piece. See docs/kit_research.md.

  uv run python -m rockhouse.kitlab              catalogue, v2 against kit by kind, cost lines, machining, quick checks
  uv run python -m rockhouse.kitlab --check      self-check (about 40 s); exit code 1 if anything fails
  uv run python -m rockhouse.kitlab --rib        rib study: v2 diaphragm, the kit ring, identical voussoirs (about 40 s)
  uv run python -m rockhouse.kitlab --machining  sawing and positioned work per piece, v2 block against kit bar
  uv run python -m rockhouse.kitlab --json FILE  the kit as a bill that rockhouse.cost can price
  uv run python -m rockhouse.kitlab --v2         re-measure the v2 blocks (only in a tree whose rockhouse.stone is v2)

Nothing here is imported by the rest of rockhouse, and nothing here edits the model. plan.py is a snapshot of the v2
shell in inches; baseline_v2.json is a copy of the v2 bill from before the kit.

The kit is now built into the model itself (rockhouse.stone.Kit, rockhouse.pieces.Shell). This package stays as the
study behind docs/kit_research.md: its numbers are the proposal measured against v2, not the house as it is now modelled."""
