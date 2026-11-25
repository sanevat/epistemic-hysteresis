"""H8-V hook into the frozen runner. Additive and run-time only; no frozen file is edited.

``runner.py``, ``heldout.py`` and ``protocol.py`` are recorded in the H8 and H8-R
manifests and must not change. ``install()`` therefore extends them at run time,
for the current process only:

- it registers the new vocabularies t11–t14 (``h8v_design.register_surfaces``);
- ``runner.resolve_item`` resolves ``H8V_`` cell names from
  ``configs/h8v_families.json`` and delegates every other name to the frozen
  resolver unchanged;
- ``runner.Conversation.render`` renders PAER2, REC and LVL with ``paer_v2``
  and delegates every other method to the frozen ``render`` unchanged.

``scripts/h8v_verify.py`` re-renders all 1,200 H8-R prompts with the hook
installed and checks that every sha256 equals the H8-R manifest, so the hook
cannot change an earlier prompt.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from . import h8v_design, paer_v2, runner

FAMILIES = "configs/h8v_families.json"
_ORIG = {}


@lru_cache(maxsize=2)
def _families(path: str):
    return json.loads(Path(path).read_text(encoding="utf-8"))["families"]


def install(families_path: str = FAMILIES) -> None:
    if _ORIG:
        return
    h8v_design.register_surfaces()
    _ORIG["resolve"] = runner.resolve_item
    _ORIG["render"] = runner.Conversation.render

    def resolve_item(name, layout="a", source="A", para="t0"):
        if name.startswith("H8V_"):
            return h8v_design.item_for_cell(name, layout, source, para, _families(families_path))
        return _ORIG["resolve"](name, layout, source, para)

    def render(self, item, local, probe):
        if self.method in paer_v2.METHODS:
            return paer_v2.render_method(self.method, item, local, probe)
        return _ORIG["render"](self, item, local, probe)

    runner.resolve_item = resolve_item
    runner.Conversation.render = render
