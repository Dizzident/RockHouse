"""Kit research prototype: fewer stone shapes and less machining per piece. See docs/kit_research.md.

  uv run python -m rockhouse.kitlab              catalogue, v2 against kit by kind, cost lines, machining, quick checks
  uv run python -m rockhouse.kitlab --check      self-check (about 40 s); exit code 1 if anything fails
  uv run python -m rockhouse.kitlab --rib        rib study: v2 diaphragm, the kit ring, identical voussoirs (about 40 s)
  uv run python -m rockhouse.kitlab --machining  sawing and positioned work per piece, v2 block against kit bar
  uv run python -m rockhouse.kitlab --json FILE  the kit as a bill that rockhouse.cost can price
  uv run python -m rockhouse.kitlab --v2         re-measure the v2 blocks (only in a tree whose rockhouse.stone is v2)

Nothing here is imported by the rest of rockhouse, and nothing here edits the model. plan.py is a snapshot of the v2
shell in inches; baseline_v2.json is a copy of the v2 bill, used when out/v2/bill.json is not in the tree."""
