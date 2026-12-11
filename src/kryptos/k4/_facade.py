"""Keep patching a facade module working after its code moved into sibling modules.

``frontier_checks``, ``crib_constraints``, ``transposition_analysis`` and ``hypotheses``
re-export names from smaller modules. A function resolves the names it calls in its own
module, so without help ``monkeypatch.setattr(transposition_analysis, "score_combined", f)``
would change the re-export and nothing else. ``forward_patches`` makes such an assignment
(and the later restore) apply to every one of those sibling modules that holds the name.
Reloading a facade module is not supported: the sibling modules keep what they imported.
"""

from __future__ import annotations

import sys
from types import ModuleType
from typing import Any


class _FacadeModule(ModuleType):
    def __setattr__(self, name: str, value: Any) -> None:
        super().__setattr__(name, value)
        for part in self.__dict__.get("_forward_to", {}).get(name, ()):
            setattr(part, name, value)

    def __delattr__(self, name: str) -> None:
        super().__delattr__(name)
        for part in self.__dict__.get("_forward_to", {}).get(name, ()):
            if name in part.__dict__:
                delattr(part, name)


def forward_patches(namespace: dict[str, Any], *parts: ModuleType) -> None:
    """Forward later assignments on the module owning ``namespace`` to the ``parts`` that share each name.

    Does nothing when the code runs outside its imported module, as under ``runpy``.
    """
    facade = sys.modules.get(namespace["__name__"])
    if facade is None or facade.__dict__ is not namespace:
        return
    targets: dict[str, list[ModuleType]] = {}
    for part in parts:
        for name in part.__dict__:
            if not name.startswith("__") and name in facade.__dict__:
                targets.setdefault(name, []).append(part)
    facade.__dict__["_forward_to"] = targets
    facade.__class__ = _FacadeModule
