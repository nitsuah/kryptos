"""Characterization tests for the split of four large K4 modules (epic #385).

Covers ``frontier_checks``, ``crib_constraints``, ``transposition_analysis`` and
``hypotheses``. Every expected value in ``k4_split_expected.json`` was recorded by running
this file against the code *before* it was moved; none is written by hand. To re-record
(only ever from a commit whose behaviour you trust)::

    python tests/functional/test_k4_split_characterization.py

Each case calls the code through the original module path, so it also checks that the
old imports still work and that patching a name on the original module still takes effect.
"""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import inspect
import io
import json
import math
import random
import sys
import types
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from kryptos.k4 import crib_constraints as cc
from kryptos.k4 import frontier_checks as fc
from kryptos.k4 import hypotheses as hyp
from kryptos.k4 import transposition_analysis as ta
from kryptos.k4.solver_config import SolverConfig

EXPECTED_PATH = Path(__file__).with_name("k4_split_expected.json")
MODULES = {"frontier_checks": fc, "crib_constraints": cc, "transposition_analysis": ta, "hypotheses": hyp}
CASES: dict[str, Callable[[pytest.MonkeyPatch], Any]] = {}

PLAIN = "THEUNITEDSTATESINTELLIGENCECOMMUNITYDISCOVEREDTHEHIDDENMESSAGECONCEALEDWITHINTHESCULPTUREATLANGLEY"
CT = fc.K4
WORDS = ["KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLIN", "CLOCK", "SHADOW", "SANBORN", "COMPASS", "URANIA", "EAST"]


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
    """Small results are stored whole; large ones as a digest plus their size."""
    value = _plain_value(x)
    text = json.dumps(value, sort_keys=True)
    if len(text) <= 1500:
        return json.loads(text)
    return {"sha256": hashlib.sha256(text.encode()).hexdigest(), "length": len(text)}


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


# ── frontier_checks ────────────────────────────────────────────────────────


@case
def fc_running_key(mp):
    runs = fc._runs(cc.crib_letters())
    return [runs, fc._pair_score(["THEQUICK", "BROWNFOX"]), fc.running_key_english(samples=60, seed=3)]


@case
def fc_ngram_tables(mp):
    t2, t4 = fc._gram_index(2), fc._gram_index(4)
    vals = np.random.RandomState(1).randint(0, 26, size=(4, 12))
    pos = np.array([[0, 1, 2, 3, 4, 9, 10, 11, 12, 13, 20, 21]] * 3 + [list(range(0, 48, 4))])
    return [
        [t2.shape, float(t2.sum()), t2[:40]],
        [t4.shape, float(t4.max()), t4[:40]],
        fc._batch_mean_logp(vals, [np.arange(0, 6), np.arange(6, 12)], t4),
        fc._scattered_runs_score(vals, pos, t4),
        fc._dense_table is fc._gram_index,
    ]


@case
def fc_transposition_running_key(mp):
    return fc.transposition_running_key_english(widths=[2, 3, 4], controls=2, seed=5)


@case
def fc_union_find(mp):
    uf = fc._PotentialUnionFind()
    steps = [uf.union("a", "b", 3), uf.union("b", "c", 4), uf.union("a", "c", 7), uf.union("a", "c", 8)]
    return [
        steps,
        uf.find("a"),
        uf.find("z"),
        fc._alphabet_system_consistent([("Pa", "K0", 1), ("Pb", "K0", 1)], "P"),
        fc._alphabet_system_consistent([("Pa", "K0", 1), ("Pb", "K0", 2)], "P"),
    ]


@case
def fc_general_alphabet(mp):
    return [fc.general_alphabet_periodic(), fc.general_alphabet_control_rate(5, trials=12, seed=2)]


@case
def fc_bearing_and_vocabulary(mp):
    scan = fc.bearing_route_scan(widths=range(4, 8), periods=range(1, 12), step_deg=15.0)
    # Planted: a Vigenere ciphertext under a two-word key must be found.
    phrase = "PALIMPSESTABSCISSA"
    plain = cc.crib_letters()
    planted = ["A"] * 97
    for i, ch in plain.items():
        planted[i] = cc.STANDARD[(cc.STANDARD.index(ch) + cc.STANDARD.index(phrase[i % len(phrase)])) % 26]
    return [
        scan,
        fc._route_survivors(scan),
        fc.vocabulary_phrase_keys(words=WORDS, max_words=2, min_len=10, max_len=30),
        fc.vocabulary_phrase_keys(words=WORDS[:4], max_words=2, min_len=18, max_len=18, ciphertext="".join(planted)),
    ]


@case
def fc_columnar_search(mp):
    alpha, fn = cc.families()["vigenere"]
    plain = _few_cribs(14)
    text = PLAIN[:48]
    key = "CLOCK"
    sub = "".join(cc.STANDARD[(cc.STANDARD.index(c) + cc.STANDARD.index(key[i % 5])) % 26] for i, c in enumerate(text))
    ct = ta.apply_columnar_permutation_encrypt(sub, 5, [2, 0, 4, 1, 3])
    return [
        [fc._columnar_backtrack(5, 5, m, alpha, fn, ct, plain, 10) for m in ("sub_then_trans", "trans_then_sub")],
        fc._best_columnar_decrypt_z([2, 0, 4, 1, 3], 5, 5, "sub_then_trans", alpha, fn, ct, plain),
        fc._best_columnar_decrypt_z([2, 0, 4, 1, 3], 5, 40, "sub_then_trans", alpha, fn, ct, plain),
        fc.wide_columnar_scan(widths=[5], periods=[3, 5], ciphertext=ct, plain=plain, max_solutions=6),
    ]


@case
def fc_text_helpers(mp):
    return [
        fc._noncrib_text("ABCDEFGH", {1: "B", 4: "E"}),
        fc._safe_english_z("abc"),
        fc._safe_english_z("The clock is in Berlin"),
        fc._periodic_consistent({0: 1, 3: 1, 4: 2}, 3),
        fc._periodic_consistent({0: 1, 3: 2}, 3),
    ]


@case
def fc_hill_exhaustive(mp):
    return [fc.hill_exhaustive((2, 4)), fc.hill_exhaustive((2,), plain=_few_cribs(2), max_matrices=500)]


@case
def fc_hill_rowspace(mp):
    return [
        fc.hill_rowspace_search(4, max_matrices=1000),
        fc.hill_rowspace_search(3, plain=_few_cribs(6), top=25, chunk=4000),
    ]


@case
def fc_hill_beam(mp):
    return [
        fc.hill_beam_search(3, offsets=[0, 1], plain=_few_cribs(6), beam=40),
        fc.hill_beam_search(5, offsets=[0], plain=_few_cribs(5)),
    ]


@case
def fc_reconstruction_plain(mp):
    return [fc.reconstruction_plain(), _raises(lambda: fc.reconstruction_plain("nope"))]


@case
def fc_reconstruction_suite(mp):
    out = fc.reconstruction_suite(columnar_widths=[2, 3, 4])
    return {k: _canonical(v) for k, v in out.items()}


@case
def fc_run_frontier_suite_wiring(mp):
    """Stub every check on the facade: records what the suite calls and how it assembles results."""
    calls: list[str] = []

    def stub(name, value):
        def _f(*a, **k):
            calls.append(f"{name}{a}{sorted((key, str(v)) for key, v in k.items())}")
            return value

        mp.setattr(fc, name, _f)

    for name in ("running_key_english", "recurrence_key", "general_alphabet_periodic", "vocabulary_phrase_keys"):
        stub(name, name)
    stub("general_alphabet_control_rate", 0.5)
    stub("dial_key_scan", {"vigenere": {"d": [1, 2]}})
    scan = {
        "mappings": 2,
        "sub_then_trans": {"f": {1: {"survivors": 1}}},
        "trans_then_sub": {"f": {1: {"survivors": 2}}},
    }
    stub("bearing_route_scan", scan)
    stub("hill_exhaustive", {4: "hill4"})
    stub("hill_rowspace_search", "hill5")
    stub("wide_columnar_scan", {10: {"m": {"f": {1: {"survivors": 3}}}}})
    stub("transposition_running_key_english", "crk")
    stub("reconstruction_suite", "recon")
    out = fc.run_frontier_suite(artifact_path=None)
    out.pop("timestamp")
    return [out, calls, fc.DEFAULT_FRONTIER_ARTIFACT]


@case
def fc_patched_globals(mp):
    mp.setattr(fc, "english_z", lambda s: float(len(s)))
    mp.setattr(fc, "reference_english", lambda: "ABCDEFGHIJKLMNOPQRSTUVWXYZ" * 20)
    mp.setattr(fc, "_runs", lambda positions: [[21, 22, 23, 24]])
    return [fc._safe_english_z("hello world"), fc.running_key_english(samples=5)]


@case
def fc_patched_private_helpers(mp):
    mp.setattr(fc, "_row_solutions", lambda n, bc, t: np.zeros((0, n), dtype=np.int64))
    mp.setattr(fc, "_noncrib_text", lambda text, plain: "")
    return [fc.hill_exhaustive((4,)), fc.hill_rowspace_search(4), fc.hill_beam_search(4, offsets=[1])]


# ── crib_constraints ───────────────────────────────────────────────────────


@case
def cc_basics(mp):
    fams = cc.families("BERLIN")
    return [
        cc.STANDARD,
        cc.DEFAULT_ARTIFACT_PATH,
        cc.keyed_alphabet("palimpsest 12!"),
        {name: [alpha, [fn(3, 20), fn(20, 3)]] for name, (alpha, fn) in fams.items()},
        cc.crib_letters(),
        cc.crib_letters({"x": ("AB", 3)}),
        {name: cc.key_values(alpha, fn) for name, (alpha, fn) in cc.families().items()},
        [cc._offset_consistent([]), cc._offset_consistent([(1, 4), (2, 5)]), cc._offset_consistent([(1, 4), (2, 9)])],
        cc.monoalphabetic_conflicts(),
    ]


@case
def cc_keystream_families(mp):
    return [
        _canonical(cc.ciphertext_autokey()),
        _canonical(cc.plaintext_autokey()),
        cc.ciphertext_autokey(min_constraints=30)["vigenere"],
        cc.linear_key(),
        cc.linear_key(plain={0: "O", 1: "B"})["vigenere"][:5],
        cc.progressive_key(periods=range(1, 14)),
        _canonical(cc.digit_key(cc.DIGIT_KEYWORDS)),
        cc.DIGIT_KEYWORDS,
    ]


@case
def cc_running_key(mp):
    corpus = {"plain": PLAIN * 2, "short": "ABC"}
    alpha, fn = cc.families()["vigenere"]
    kv = cc.key_values(alpha, fn)
    return [
        cc._best_alignment(PLAIN * 2, kv, alpha, 21, 73, True),
        cc._best_alignment(PLAIN * 2, kv, alpha, 21, 73, False),
        cc.running_key_scan(corpus),
        cc.running_key_scan(corpus, allow_offset=False, control_seed=None),
        {k: len(v) for k, v in cc.sculpture_corpus().items()},
        _canonical(cc.sculpture_corpus()),
    ]


@case
def cc_transposition_helpers(mp):
    perms = np.array([[0, 1, 2, 3], [2, 0, 3, 1], [3, 2, 1, 0]], dtype=np.int16)
    key = np.random.RandomState(2).randint(0, 3, size=(7, 9))
    slots = np.random.RandomState(3).randint(0, 4, size=(7, 9))
    lazy = cc._LazyLabels(perms)
    return [
        cc._columnar_pt_to_ct(4, perms, 97),
        cc._period_survivors(key, slots),
        cc._min_violations(key, slots, 4, chunk=3),
        [lazy[0], lazy[2]],
    ]


@case
def cc_columnar_and_geometry(mp):
    return [
        _canonical(cc.columnar_period_scan(widths=range(2, 6), periods=range(1, 20), tolerance=2)),
        _canonical(cc.geometry_period_scan(periods=range(1, 8))),
        _canonical(cc.geometry_period_scan(periods=[22], tolerance=1, max_examples=2)),
        cc.columnar_period_scan(widths=[3], periods=[26]),
    ]


@case
def cc_tolerance_study(mp):
    return cc.tolerance_study(widths=range(2, 5), periods=range(1, 27), tolerance=5, controls=2, seed=4)


@case
def cc_dictionary_sources(mp):
    fake = types.ModuleType("english_words")
    fake.get_english_words_set = lambda names, alpha, lower: {"ab", "cat", "Dog", "it's", "horse"}
    mp.setitem(sys.modules, "english_words", fake)
    first = [cc.dictionary_source(), cc.dictionary_words(), cc.dictionary_words(min_len=4)]
    mp.setitem(sys.modules, "english_words", None)
    mp.setattr("kryptos.k4.scoring.WORDLIST", {"BERLIN", "CLOCK", "AB"})
    return [first, cc.dictionary_source()]


@case
def cc_keyword_alphabets(mp):
    return [
        _canonical(cc.keyword_alphabet_scan(WORDS, periods=range(1, 27))),
        cc.keyword_alphabet_scan([]),
        cc.keyword_alphabet_scan(WORDS[:3], periods=[24, 26], max_examples=2),
        _canonical(cc.quagmire4_scan(WORDS, anchor_words=WORDS[:3], periods=range(1, 27))),
        _canonical(cc.quagmire4_dictionary_scan(WORDS, periods=[1, 7, 13, 22, 97])),
        cc.KRYPTOS_VOCABULARY,
    ]


@case
def cc_double_key(mp):
    return [
        cc._solvable_mod_prime([[1, 0], [0, 1]], [1, 1], 13),
        cc._solvable_mod_prime([[1, 1], [1, 1]], [0, 1], 2),
        cc._solvable_mod_prime([], [], 2),
        cc.double_periodic_consistency(14),
    ]


@case
def cc_summaries(mp):
    scan = cc.columnar_period_scan(widths=[4], periods=range(20, 27))[4]
    kw = cc.keyword_alphabet_scan(WORDS, periods=[1, 26])
    return [cc._summarize_scan(scan), cc._summarize_keywords(kw), cc._summarize_keywords({"alphabets": 0})]


@case
def cc_structural_summary(mp):
    return {k: _canonical(v) for k, v in cc._structural_summary().items()}


@case
def cc_run_suite_wiring(mp):
    """Stub the scans on the facade (as the existing suite test does) and record the assembly."""
    empty = {"mappings": 1, "sub_then_trans": {}, "trans_then_sub": {}}
    mp.setattr(cc, "columnar_period_scan", lambda widths: {w: {"permutations": w, **empty} for w in widths})
    mp.setattr(cc, "geometry_period_scan", lambda: empty)
    mp.setattr(cc, "dictionary_source", lambda: ("fake", ["AAA"]))
    for name in ("ciphertext_autokey", "plaintext_autokey", "linear_key", "progressive_key", "sculpture_corpus"):
        mp.setattr(cc, name, lambda _n=name: _n)
    mp.setattr(cc, "digit_key", lambda kws: len(kws))
    mp.setattr(cc, "running_key_scan", lambda corpus: corpus)
    mp.setattr(cc, "keyword_alphabet_scan", lambda words: {"alphabets": len(words)})
    mp.setattr(cc, "_structural_summary", lambda: "structural")
    saved: list[str] = []
    mp.setattr("kryptos.k4.run_store.save_run", lambda summary: saved.append(summary["status"]))
    out = cc.run_crib_constraint_suite(widths=[2, 3], artifact_path=None)
    out.pop("timestamp")
    return [out, saved]


@case
def cc_patched_globals(mp):
    mp.setattr(cc, "families", lambda keyword="KRYPTOS": {"only": ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", lambda c, p: 0)})
    return [
        cc.linear_key()["only"],
        cc.progressive_key(periods=[3]),
        cc.double_periodic_consistency(4),
        cc.running_key_scan({"a": PLAIN}, control_seed=None),
        cc.columnar_period_scan(widths=[2], periods=[5]),
    ]


# ── transposition_analysis ─────────────────────────────────────────────────

K3ISH = "ENDYAHROHNLSRHEOCPTEOIBIDYSHNAIACHTNREYULDSLLSLLNOHSNOSMRWXMNETPRNGATIHNRARPESLNNELEBLPIIACAE"


@case
def ta_period_detection(mp):
    return [
        ta.ENGLISH_IC,
        [ta.calculate_ioc(""), ta.calculate_ioc(PLAIN)],
        ta.detect_transposition_period("TOO SHORT"),
        _canonical(ta.detect_transposition_period(K3ISH)),
        _canonical(ta.detect_period_by_repeated_sequences(K3ISH)),
        ta.detect_period_by_repeated_sequences("ABCDEFGHIJ"),
        _canonical(ta.detect_period_combined(K3ISH, max_period=20)),
    ]


@case
def ta_scoring(mp):
    texts = ["", "A", "THEANDING", PLAIN, "QZXJKVBWPQZXJKV", "the clock, in Berlin!"]
    fns = (ta.score_bigrams, ta.score_trigrams, ta.score_combined, ta.score_words, ta.score_combined_with_words)
    return [ta.COMMON_BIGRAMS, ta.COMMON_TRIGRAMS, [[f(t) for f in fns] for t in texts]]


@case
def ta_columnar_and_rotation(mp):
    ct = ta.apply_columnar_permutation_encrypt("the quick brown fox", 5, [3, 1, 4, 0, 2])
    kinds = ["identity", "90cw", "90ccw", "180", "flip_h", "flip_v", "unknown"]
    return [
        ct,
        ta.apply_columnar_permutation_reverse(ct, 5, [3, 1, 4, 0, 2]),
        [ta.apply_rotation("ABCDEFGHIJK", 4, k) for k in kinds],
        ta.apply_rotation("", 4, "180"),
        ta.test_all_rotations(PLAIN, 7),
        ta.test_all_rotations(PLAIN, 5, top_n=6),
    ]


@case
def ta_hill_climb_solvers(mp):
    ct = ta.apply_columnar_permutation_encrypt(PLAIN, 6, [3, 0, 5, 1, 2, 4])
    random.seed(11)
    plain_hc = ta.solve_columnar_permutation(ct, 6, max_iterations=2500)
    random.seed(12)
    brute = ta.detect_period_by_brute_force(ct, min_period=4, max_period=7, top_n=3)
    random.seed(13)
    global_rng = ta.solve_columnar_permutation_multi_start(ct, 6, num_restarts=2, max_iterations=200)
    return [
        plain_hc,
        brute,
        global_rng,
        ta.solve_columnar_permutation_multi_start(ct, 6, num_restarts=3, max_iterations=300, rng=random.Random(1)),
        ta.solve_columnar_permutation_multi_start(
            ct, 6, config=SolverConfig(sa_num_restarts=2, hc_max_iterations=100, rng_seed=7)
        ),
        ta.solve_columnar_permutation_exhaustive(ct, 6),
        ta.solve_columnar_permutation_exhaustive(ct, 6, target_score=0.0),
        _raises(lambda: ta.solve_columnar_permutation_exhaustive(ct, 9)),
    ]


@case
def ta_annealing(mp):
    ct = ta.apply_columnar_permutation_encrypt(PLAIN, 7, [3, 0, 5, 1, 6, 2, 4])
    sa = ta.solve_columnar_permutation_simulated_annealing
    multi = ta.solve_columnar_permutation_simulated_annealing_multi_start
    cfg = SolverConfig(sa_max_iterations=300, sa_initial_temp=1.0, sa_cooling_rate=0.99, sa_num_restarts=2, rng_seed=5)
    return [
        sa(ct, 7, max_iterations=1500, rng=random.Random(0)),
        sa(ct, 7, max_iterations=200, rng=random.Random(2), seed_perm=[3, 0, 5, 1, 6, 2, 4]),
        sa(ct, 7, config=cfg),
        _raises(lambda: sa(ct, 7, seed_perm=[0, 1])),
        multi(ct, 7, num_restarts=3, max_iterations=400, rng=random.Random(3)),
        multi(ct, 7, num_restarts=2, max_iterations=100, rng=random.Random(4), seed_perm=[0, 1, 2, 3, 4, 5, 6]),
        multi(ct, 7, config=cfg),
    ]


@case
def ta_resolve_rng(mp):
    given = random.Random(1)
    seeded = ta._resolve_rng(None, SolverConfig(rng_seed=9))
    return [
        ta._resolve_rng(given, None) is given,
        ta._resolve_rng(None, None) is random,
        ta._resolve_rng(None, SolverConfig()) is random,
        seeded.random(),
    ]


@case
def ta_demos(mp):
    first = _stdout(ta.test_period_detection)
    random.seed(21)
    second = _stdout(ta.test_permutation_solver)
    return [first, second]


@case
def ta_patched_globals(mp):
    mp.setattr(ta, "score_combined", lambda text: float(text.startswith("A")))
    mp.setattr(ta, "score_bigrams", lambda text: float(len(text)))
    mp.setattr(ta, "detect_transposition_period", lambda ct, max_period=30: [(4, 0.8)])
    mp.setattr(ta, "detect_period_by_repeated_sequences", lambda ct: {6: 20})
    random.seed(5)
    return [
        ta.score_combined_with_words("THECLOCK"),
        ta.test_all_rotations("ABCDEFGH", 3),
        ta.solve_columnar_permutation_exhaustive("ABCDEFGH", 3),
        ta.solve_columnar_permutation_multi_start("ABCDEFGH", 3, num_restarts=1, max_iterations=5),
        ta.solve_columnar_permutation_simulated_annealing("ABCDEFGH", 3, max_iterations=5),
        ta.solve_columnar_permutation("ABCDEFGH", 3, max_iterations=5),
        ta.detect_period_combined("ABCDEFGH"),
    ]


@case
def ta_patched_collaborators(mp):
    mp.setattr(ta, "apply_columnar_permutation_reverse", lambda t, p, perm: f"P{p}")
    mp.setattr(ta, "calculate_ioc", lambda text: 0.5)
    mp.setattr(ta, "_resolve_rng", lambda rng, config: random.Random(99))
    mp.setattr(ta, "COMMON_BIGRAMS", {"AB": 10.0})
    mp.setattr(ta, "solve_columnar_permutation_simulated_annealing", lambda ct, p: ([p], 2.0))
    return [
        ta.detect_transposition_period("A" * 24, max_period=5),
        ta.score_bigrams("ABAB"),
        ta.detect_period_by_brute_force("ABCDEFGH", min_period=2, max_period=3),
        ta.solve_columnar_permutation_simulated_annealing_multi_start("ABCDEFGH", 3, num_restarts=2),
    ]


# ── hypotheses ─────────────────────────────────────────────────────────────

HCT = fc.K4
KEYS_2X2 = [[[a, b], [c, 1]] for a in (1, 3, 5) for b in (0, 2, 4) for c in (0, 2, 6)]


def _small_hill(mp):
    mp.setattr(hyp, "invertible_2x2_keys", lambda: KEYS_2X2)


@case
def hyp_simple_ciphers(mp):
    return [
        _canonical(hyp.SimpleSubstitutionHypothesis().generate_candidates(HCT, limit=30)),
        hyp.SimpleSubstitutionHypothesis().generate_candidates(HCT, limit=2),
        _canonical(hyp.VigenereHypothesis(max_key_length=8, explicit_keywords=["berlin"]).generate_candidates(HCT, 40)),
        hyp.VigenereHypothesis()._find_best_keys_for_length(HCT, 7),
        _canonical(hyp.AutokeyHypothesis().generate_candidates(HCT, limit=10)),
        _canonical(hyp.BerlinClockVigenereHypothesis().generate_candidates(HCT, limit=24)),
    ]


@case
def hyp_polygraphic(mp):
    pf = hyp.PlayfairHypothesis()
    return [
        _canonical(pf.generate_candidates(HCT, limit=10)),
        pf._build_playfair_grid("KRYPTOS"),
        pf._playfair_decrypt("JABBA", "BERLIN"),
        _canonical(hyp.FourSquareHypothesis().generate_candidates(HCT, limit=10)),
        _canonical(hyp.BifidHypothesis().generate_candidates(HCT, limit=16)),
        hyp.BifidHypothesis(keyword="CLOCK", periods=[7]).generate_candidates("JABBERWOCKY", limit=1),
    ]


@case
def hyp_hill(mp):
    _small_hill(mp)
    random.seed(31)
    np.random.seed(31)
    genetic = hyp.HillCipher3x3GeneticHypothesis(population_size=12, generations=2).generate_candidates(HCT, limit=3)
    return [hyp.HillCipher2x2Hypothesis().generate_candidates(HCT, limit=4), genetic]


@case
def hyp_transposition(mp):
    h = hyp.BerlinClockTranspositionHypothesis(widths=[5, 6], max_perms=40, prune=False)
    return [
        h.generate_candidates(HCT, limit=6),
        hyp.BerlinClockTranspositionHypothesis().widths,
        hyp.BerlinClockTranspositionHypothesis(widths=[7], max_perms=60).generate_candidates(HCT, limit=3),
    ]


@case
def hyp_composites(mp):
    _small_hill(mp)
    kw = {"transposition_widths": [5], "transposition_limit": 12}
    built = {
        "sub": hyp.SubstitutionThenTranspositionHypothesis(**kw),
        "hill": hyp.HillThenTranspositionHypothesis(hill_candidates=3, **kw),
        "autokey": hyp.AutokeyThenTranspositionHypothesis(autokey_candidates=3, **kw),
        "playfair": hyp.PlayfairThenTranspositionHypothesis(playfair_candidates=3, **kw),
        "vig": hyp.VigenereThenTranspositionHypothesis(vigenere_candidates=3, vigenere_max_key_length=3, **kw),
        "double": hyp.DoubleTranspositionHypothesis(
            stage1_candidates=2, stage2_limit=8, stage1_widths=[5], stage2_widths=[6]
        ),
        "trans_hill": hyp.TranspositionThenHillHypothesis(
            transposition_candidates=2, hill_limit=3, transposition_widths=[5]
        ),
        "vig_hill": hyp.VigenereThenHillHypothesis(vigenere_candidates=2, hill_limit=3, vigenere_max_key_length=2),
    }
    out = {}
    for name, h in built.items():
        cands = h.generate_candidates(PLAIN[:60], limit=4)
        out[name] = [
            type(h.stage1).__name__,
            type(h.stage2).__name__,
            h.stage1_candidates,
            len(cands),
            _canonical(cands),
        ]
    return out


@case
def hyp_patched_globals(mp):
    mp.setattr(
        hyp, "search_columnar", lambda ct, **k: [{"text": "T", "score": 1.0, "cols": k["min_cols"], "perm": [0]}]
    )
    mp.setattr(hyp, "invertible_2x2_keys", lambda: ["k"])
    mp.setattr(hyp, "score_decryptions", lambda ct, keys, limit: [{"key": [[1, 2], [3, 4]], "text": "H", "score": 1.5}])
    mp.setattr(hyp, "genetic_algorithm_hill3x3", lambda ct, **k: [([[1, 0, 0], [0, 1, 0], [0, 0, 1]], 2.5, "G")])
    mp.setattr("kryptos.k4.scoring.combined_plaintext_score", lambda text: float(len(text)))
    return [
        hyp.BerlinClockTranspositionHypothesis(widths=[5]).generate_candidates("ABC"),
        hyp.HillCipher2x2Hypothesis().generate_candidates("ABC"),
        hyp.HillCipher3x3GeneticHypothesis().generate_candidates("ABC"),
        hyp.TranspositionThenHillHypothesis(transposition_widths=[5]).generate_candidates("ABC", limit=2),
        hyp.BerlinClockVigenereHypothesis(hours=[1]).generate_candidates("ABC"),
    ]


@case
def hyp_patched_classes(mp):
    """Replacing a class on the facade must affect the composites that build it."""

    class FakeStage:
        def __init__(self, *a, **k):
            self.kwargs = sorted(k)

        def generate_candidates(self, ciphertext, limit=10):
            return [hyp.Candidate(id="fake", plaintext=ciphertext, key_info={}, score=float(limit))]

    for name in ("BerlinClockTranspositionHypothesis", "HillCipher2x2Hypothesis", "VigenereHypothesis"):
        mp.setattr(hyp, name, FakeStage)
    return [
        hyp.DoubleTranspositionHypothesis().generate_candidates("ABC", limit=2),
        hyp.VigenereThenHillHypothesis(hill_limit=7).generate_candidates("ABC", limit=2),
    ]


# ── public surface ─────────────────────────────────────────────────────────


def _surface(module: types.ModuleType) -> dict[str, str]:
    """Every non-dunder name on the module with its kind (and signature for callables)."""
    out = {}
    for name, value in vars(module).items():
        if name.startswith("__") and name.endswith("__"):
            continue
        if inspect.isfunction(value) or inspect.isclass(value):
            try:
                kind = f"{'class' if inspect.isclass(value) else 'def'} {inspect.signature(value)}"
            except (TypeError, ValueError):
                kind = "class"
        else:
            kind = type(value).__name__
        # Default values that are objects print with a memory address; drop it.
        out[name] = kind.split(" at 0x")[0]
    return out


def _run(name: str) -> Any:
    state = random.getstate(), np.random.get_state()
    try:
        with pytest.MonkeyPatch.context() as mp:
            return _canonical(CASES[name](mp))
    finally:
        random.setstate(state[0])
        np.random.set_state(state[1])


def _assert_same(actual: Any, expected: Any, path: str) -> None:
    if isinstance(expected, float) and isinstance(actual, (int, float)):
        assert math.isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-6), f"{path}: {actual} != {expected}"
    elif isinstance(expected, dict):
        assert isinstance(actual, dict) and actual.keys() == expected.keys(), f"{path}: {actual!r} != {expected!r}"
        for key in expected:
            _assert_same(actual[key], expected[key], f"{path}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list) and len(actual) == len(expected), f"{path}: {actual!r} != {expected!r}"
        for i, (a, e) in enumerate(zip(actual, expected, strict=True)):
            _assert_same(a, e, f"{path}[{i}]")
    else:
        assert actual == expected, f"{path}: {actual!r} != {expected!r}"


@pytest.fixture(scope="module")
def expected() -> dict[str, Any]:
    return json.loads(EXPECTED_PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(CASES))
def test_behaviour_matches_recording(name: str, expected: dict[str, Any]) -> None:
    _assert_same(_run(name), expected["cases"][name], name)


@pytest.mark.parametrize("module_name", sorted(MODULES))
def test_every_recorded_name_still_importable(module_name: str, expected: dict[str, Any]) -> None:
    now = _surface(MODULES[module_name])
    before = expected["surface"][module_name]
    assert set(before) - set(now) == set()
    assert {k: now[k] for k in before} == before


def _record() -> None:
    surface = {name: _surface(module) for name, module in MODULES.items()}
    data = {"surface": surface, "cases": {name: _run(name) for name in sorted(CASES)}}
    EXPECTED_PATH.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    _record()
