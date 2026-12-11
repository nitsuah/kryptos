"""The four modules split for epic #385 are facades: re-exports plus patch forwarding."""

from __future__ import annotations

import contextlib
import importlib
import io
import pickle
import runpy
import sys
from pathlib import Path

import pytest

FACADES = {
    "crib_constraints": ["crib_core", "crib_dictionary", "crib_keystream", "crib_running_key", "crib_transposition"],
    "frontier_checks": [
        "frontier_alphabet",
        "frontier_columnar",
        "frontier_hill",
        "frontier_keyed_scans",
        "frontier_reconstruction",
        "frontier_running_key",
        "frontier_scoring",
    ],
    "hypotheses": [
        "hypotheses_base",
        "hypotheses_composites",
        "hypotheses_polygraphic",
        "hypotheses_search",
        "hypotheses_substitution",
    ],
    "transposition_analysis": [
        "transposition_annealing",
        "transposition_demo",
        "transposition_grid",
        "transposition_period",
        "transposition_scoring",
        "transposition_solvers",
    ],
}


def _load(name: str):
    return importlib.import_module(f"kryptos.k4.{name}")


def _own_names(module) -> list[str]:
    return [n for n in vars(module) if not n.startswith("__")]


@pytest.mark.parametrize("facade_name", sorted(FACADES))
def test_shared_names_are_the_same_object(facade_name):
    facade = _load(facade_name)
    for part_name in FACADES[facade_name]:
        part = _load(part_name)
        for name in _own_names(part):
            if name in vars(facade):
                assert vars(part)[name] is vars(facade)[name], f"{part_name}.{name}"


@pytest.mark.parametrize("facade_name", sorted(FACADES))
def test_everything_defined_in_a_part_is_re_exported(facade_name):
    facade = _load(facade_name)
    for part_name in FACADES[facade_name]:
        part = _load(part_name)
        for name, value in vars(part).items():
            if getattr(value, "__module__", None) == part.__name__:
                assert getattr(facade, name) is value, f"{part_name}.{name}"


@pytest.mark.parametrize("facade_name", sorted(FACADES))
def test_patching_the_facade_reaches_every_part_and_is_undone(facade_name):
    facade = _load(facade_name)
    parts = [_load(p) for p in FACADES[facade_name]]
    for part in parts:
        for name in _own_names(part):
            if name not in vars(facade):
                continue
            holders = [p for p in parts if name in vars(p)]
            original = getattr(facade, name)
            sentinel = object()
            with pytest.MonkeyPatch.context() as mp:
                mp.setattr(facade, name, sentinel)
                assert all(vars(p)[name] is sentinel for p in holders), name
            assert getattr(facade, name) is original
            assert all(vars(p)[name] is original for p in holders), name


@pytest.mark.parametrize("facade_name", sorted(FACADES))
def test_deleting_from_the_facade_reaches_the_parts_and_is_undone(facade_name):
    facade = _load(facade_name)
    part = _load(FACADES[facade_name][0])
    name = next(n for n in _own_names(part) if n in vars(facade) and n != "annotations")
    original = getattr(facade, name)
    with pytest.MonkeyPatch.context() as mp:
        mp.delattr(facade, name)
        assert name not in vars(part)
    assert getattr(facade, name) is original
    assert vars(part)[name] is original


def test_loggers_keep_their_old_names():
    assert _load("crib_transposition").logger.name == "kryptos.k4.crib_constraints"
    assert _load("crib_dictionary").logger is _load("crib_constraints").logger
    assert _load("transposition_solvers").logger.name == "kryptos.k4.transposition_analysis"
    assert _load("transposition_period").logger is _load("transposition_analysis").logger


def test_candidate_pickles_round_trip_and_old_path_resolves():
    hypotheses = _load("hypotheses")
    candidate = hypotheses.Candidate(id="a", plaintext="B", key_info={}, score=1.0)
    assert pickle.loads(pickle.dumps(candidate)) == candidate
    # A pickle written before the split names kryptos.k4.hypotheses.Candidate.
    assert pickle.loads(b"ckryptos.k4.hypotheses\nCandidate\n.") is hypotheses.Candidate


@pytest.mark.parametrize("part_name", sorted(p for parts in FACADES.values() for p in parts))
def test_split_files_stay_small(part_name):
    assert len(Path(_load(part_name).__file__).read_text(encoding="utf-8").splitlines()) <= 500


@pytest.mark.parametrize("run_name", [None, "__main__"])
def test_running_a_facade_through_runpy_registers_nothing(run_name):
    main_class = type(sys.modules["__main__"])
    with contextlib.redirect_stdout(io.StringIO()):
        runpy.run_module("kryptos.k4.hypotheses", run_name=run_name)
    assert type(sys.modules["__main__"]) is main_class
