"""Case registry and result helpers for the K4 split characterization tests."""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
from collections.abc import Callable
from typing import Any

import numpy as np
import pytest

CASES: dict[str, Callable[[pytest.MonkeyPatch], Any]] = {}


PLAIN = "THEUNITEDSTATESINTELLIGENCECOMMUNITYDISCOVEREDTHEHIDDENMESSAGECONCEALEDWITHINTHESCULPTUREATLANGLEY"


def case(fn: Callable[[pytest.MonkeyPatch], Any]) -> Callable[[pytest.MonkeyPatch], Any]:
    CASES[fn.__name__] = fn
    return fn


def _plain_value(x: Any) -> Any:
    """Turn a result into JSON-compatible data without losing structure."""
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        return {
            "__class__": type(x).__name__,
            **{f.name: _plain_value(getattr(x, f.name)) for f in dataclasses.fields(x)},
        }
    if isinstance(x, dict):
        return {str(k): _plain_value(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain_value(v) for v in x]
    if isinstance(x, (set, frozenset)):
        return sorted(_plain_value(v) for v in x)
    if isinstance(x, np.ndarray):
        return _plain_value(x.tolist())
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, float):
        return round(x, 6)
    return x


def _canonical(x: Any) -> Any:
    """Results are stored whole, so float tolerance applies and a mismatch names its field."""
    return json.loads(json.dumps(_plain_value(x), sort_keys=True))


def _raises(fn: Callable[[], Any]) -> str:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - the type and message are the recorded behaviour
        return f"{type(exc).__name__}: {exc}"
    return "no error"


def _stdout(fn: Callable[[], Any]) -> str:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn()
    return buf.getvalue()


def _few_cribs(n: int) -> dict[int, str]:
    return dict(enumerate(PLAIN[:n]))
