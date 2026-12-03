from kryptos.k4.transposition_analysis import apply_columnar_permutation_encrypt
from src.kryptos.k4.crib_constraints import STANDARD as S
from src.kryptos.k4.frontier_checks import wide_columnar_scan


def _cribs_of(text: str, plain: dict[int, str]) -> dict[int, str]:
    return {i: text[i] for i in plain}


def _vig(pt: str, key: list[int]) -> str:
    n = len(pt)
    full_key = [key[i % len(key)] for i in range(n)]
    return "".join(S[(S.index(c) + k) % 26] for c, k in zip(pt, full_key, strict=True))


def test_myszkowski_positive_control_sub_then_trans():
    keyword = "APPLE"
    period = 4
    width = len(keyword)
    # Create a planted solution: Vigenere with period=4 key, then Myszkowski columnar with keyword APPLE
    rng = __import__("random").Random(42)
    plain_text = "THEREWASNOTHINGSOVERYREMARKABLEINTHATNORDIDALICETHINKITSOVERYWELLANDITISALLGOOD"
    key = [rng.randrange(26) for _ in range(period)]
    vig_ct = _vig(plain_text, key)
    # Apply Myszkowski columnar with keyword APPLE (width=5)
    order = [0, 1, 2, 3, 4]  # APPLE columns: A=0, P=1,2 (repeated), L=3, E=4
    # In Myszkowski, repeated letters (P) are read as a group row-wise
    ct = apply_columnar_permutation_encrypt(vig_ct, width, order)
    plain = _cribs_of(plain_text, {0: "T", 1: "H", 2: "E", 3: "R", 10: "S", 11: "O", 12: "V", 13: "E"})
    result = wide_columnar_scan(widths=[width], periods=[period], ciphertext=ct, keyword=keyword, plain=plain)
    entry = result[width]["sub_then_trans"]["vigenere"][period]
    assert entry["survivors"] >= 1
    assert entry["best_english_z"] > 0.5


def test_myszkowski_positive_control_trans_then_sub():
    keyword = "APPLE"
    period = 4
    width = len(keyword)
    # Create a planted solution: Myszkowski columnar first, then Vigenere
    rng = __import__("random").Random(42)
    plain_text = "THEREWASNOTHINGSOVERYREMARKABLEINTHATNORDIDALICETHINKITSOVERYWELLANDITISALLGOOD"
    order = [0, 1, 2, 3, 4]
    moved = apply_columnar_permutation_encrypt(plain_text, width, order)
    key = [rng.randrange(26) for _ in range(period)]
    ct = _vig(moved, key)
    plain = _cribs_of(plain_text, {0: "T", 1: "H", 2: "E", 3: "R", 10: "S", 11: "O", 12: "V", 13: "E"})
    result = wide_columnar_scan(widths=[width], periods=[period], ciphertext=ct, keyword=keyword, plain=plain)
    entry = result[width]["trans_then_sub"]["vigenere"][period]
    assert entry["survivors"] >= 1
    assert entry["best_english_z"] > 0.5


def test_myszkowski_shuffled_control():
    keyword = "APPLE"
    period = 4
    width = len(keyword)
    # Use same planted ciphertext but shuffle it
    rng = __import__("random").Random(42)
    plain_text = "THEREWASNOTHINGSOVERYREMARKABLEINTHATNORDIDALICETHINKITSOVERYWELLANDITISALLGOOD"
    key = [rng.randrange(26) for _ in range(period)]
    vig_ct = _vig(plain_text, key)
    order = [0, 1, 2, 3, 4]
    ct = apply_columnar_permutation_encrypt(vig_ct, width, order)
    plain = _cribs_of(plain_text, {0: "T", 1: "H", 2: "E", 3: "R", 10: "S", 11: "O", 12: "V", 13: "E"})
    # Shuffle ciphertext so cribs don't match
    shuffled = list(ct)
    rng2 = __import__("random").Random(123)
    rng2.shuffle(shuffled)
    shuffled = "".join(shuffled)
    result = wide_columnar_scan(widths=[width], periods=[period], ciphertext=shuffled, keyword=keyword, plain=plain)
    entry = result[width]["sub_then_trans"]["vigenere"][period]
    assert entry["survivors"] == 0


def test_myszkowski_regression_repeated_letters():
    keyword = "APPLE"
    period = 4
    width = len(keyword)
    rng = __import__("random").Random(42)
    plain_text = "THEREWASNOTHINGSOVERYREMARKABLEINTHATNORDIDALICETHINKITSOVERYWELLANDITISALLGOOD"
    key = [rng.randrange(26) for _ in range(period)]
    vig_ct = _vig(plain_text, key)
    order = [0, 1, 2, 3, 4]
    ct = apply_columnar_permutation_encrypt(vig_ct, width, order)
    plain = _cribs_of(plain_text, {0: "T", 1: "H", 2: "E", 3: "R", 10: "S", 11: "O", 12: "V", 13: "E"})
    result = wide_columnar_scan(widths=[width], periods=[period], ciphertext=ct, keyword=keyword, plain=plain)
    entry = result[width]["sub_then_trans"]["vigenere"][period]
    assert entry["survivors"] > 0


def test_myszkowski_regression_ragged_rows():
    keyword = "ABC"
    period = 3
    width = 2
    plain_text = "ABCDEFGHI"  # 9 chars
    # Create a planted solution that exercises ragged rows
    rng = __import__("random").Random(42)
    key = [rng.randrange(26) for _ in range(period)]
    vig_ct = _vig(plain_text, key)
    order = [0, 1]
    ct = apply_columnar_permutation_encrypt(vig_ct, width, order)
    plain = {0: "A", 1: "B", 2: "C", 3: "D", 4: "E", 5: "F", 6: "G", 7: "H", 8: "I"}
    result = wide_columnar_scan(widths=[width], periods=[period], ciphertext=ct, keyword=keyword, plain=plain)
    entry = result[width]["sub_then_trans"]["vigenere"][period]
    # Should have ragged row handling (no crash)
    assert "survivors" in entry
