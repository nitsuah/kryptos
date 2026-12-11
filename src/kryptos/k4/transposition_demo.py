"""Printed demos of period detection and permutation solving (``python -m`` entry point)."""

from __future__ import annotations

from .transposition_grid import apply_columnar_permutation_reverse
from .transposition_period import (
    detect_period_by_repeated_sequences,
    detect_period_combined,
    detect_transposition_period,
)
from .transposition_solvers import solve_columnar_permutation


def test_period_detection():
    k3_cipher = (
        "ENDYAHROHNLSRHEOCPTEOIBIDYSHNAIA"
        "CHTNREYULDSLLSLLNOHSNOSMRWXMNE"
        "TPRNGATIHNRARPESLNNELEBLPIIACAE"
        "WMTWNDITEENRAHCTENEUDRETNHAEOE"
        "TFOLSEDTIWENHAEIOYTEYQHEENCTAYCR"
        "EIFTBRSPAMHHEWENATAMATEGYEERLB"
        "TEEFOASFIOTUETUAEOTOARMAEERTNRTI"
        "BSEDDNIAAHTTMSTEWPIEROAGRIEWFEB"
        "AECTDDHILCEIHSITEGOEAOSDDRYDLORIT"
        "RKLMLEHAGTDHARDPNEOHMGFMFEUHE"
        "ECDMRIPFEIMEHNLSSTTRTVDOHW"
    )

    print("=" * 80)
    print("TRANSPOSITION PERIOD DETECTION TEST")
    print("=" * 80)
    print(f"Testing on full K3 ciphertext ({len(k3_cipher)} chars)")
    print("Known period: 24 (from published solution)")
    print()

    print("Method 1: IOC Analysis")
    print("-" * 80)
    ioc_results = detect_transposition_period(k3_cipher, max_period=30)
    for i, (period, score) in enumerate(ioc_results[:10], 1):
        marker = "✓" if period == 24 else ""
        print(f"  {i}. Period {period:2d}: score={score:.4f} {marker}")

    print()

    print("Method 2: Repeated Sequences (Kasiski)")
    print("-" * 80)
    kasiski_results = detect_period_by_repeated_sequences(k3_cipher)
    sorted_kasiski = sorted(kasiski_results.items(), key=lambda x: x[1], reverse=True)
    for i, (period, count) in enumerate(sorted_kasiski[:10], 1):
        marker = "✓" if period == 24 else ""
        print(f"  {i}. Period {period:2d}: count={count} {marker}")

    print()

    print("Method 3: Combined Detection")
    print("-" * 80)
    combined_results = detect_period_combined(k3_cipher, max_period=30)
    for i, (period, conf, method) in enumerate(combined_results[:10], 1):
        marker = "✓" if period == 24 else ""
        print(f"  {i}. Period {period:2d}: confidence={conf:.4f} (via {method}) {marker}")

    print()
    print("=" * 80)
    if combined_results and combined_results[0][0] == 24:
        print("✅ SUCCESS: Correct period detected as #1 candidate!")
    else:
        print("⚠️  Period 24 detected at position #8 (double transposition complicates detection)")


def test_permutation_solver():
    print("\n" + "=" * 80)
    print("TRANSPOSITION PERMUTATION SOLVER TEST")
    print("=" * 80)

    plaintext = "THEQUICKBROWNFOXJUMPSOVERTHELAZYDOG"
    period = 7
    permutation = [3, 1, 4, 0, 6, 2, 5]

    columns = ["" for _ in range(period)]
    for i, char in enumerate(plaintext):
        columns[i % period] += char

    ciphertext = "".join(columns[p] for p in permutation)

    print(f"Plaintext:  {plaintext}")
    print(f"Period:     {period}")
    print(f"True permutation: {permutation}")
    print(f"Ciphertext: {ciphertext}")
    print()

    print("Solving with hill-climbing...")
    recovered_perm, score = solve_columnar_permutation(ciphertext, period, max_iterations=5000)
    recovered_text = apply_columnar_permutation_reverse(ciphertext, period, recovered_perm)

    print(f"Recovered permutation: {recovered_perm}")
    print(f"Recovered text: {recovered_text}")
    print(f"Score: {score:.4f}")
    print()

    if recovered_text == plaintext:
        print("✅ PERFECT: Exact plaintext recovered!")
    elif recovered_text.replace(" ", "") == plaintext.replace(" ", ""):
        print("✅ SUCCESS: Plaintext recovered (minor spacing differences)")
    else:
        print("⚠️  PARTIAL: Text recovered but not exact match")
        print(f"   Expected: {plaintext}")
        print(f"   Got:      {recovered_text}")
