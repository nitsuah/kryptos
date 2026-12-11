"""Search-based hypotheses: Hill 2x2, genetic Hill 3x3 and columnar transposition."""

from __future__ import annotations

from .hill_cipher import invertible_2x2_keys
from .hill_genetic import genetic_algorithm_hill3x3
from .hill_search import score_decryptions
from .hypotheses_base import Candidate
from .transposition import search_columnar


class HillCipher2x2Hypothesis:
    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        keys = invertible_2x2_keys()

        results = score_decryptions(ciphertext, keys, limit=len(keys))

        candidates = []
        for i, result in enumerate(results[:limit]):
            key_matrix = result['key']
            candidates.append(
                Candidate(
                    id=f"hill_2x2_{i}_{key_matrix[0][0]}_{key_matrix[0][1]}_{key_matrix[1][0]}_{key_matrix[1][1]}",
                    plaintext=result['text'],
                    key_info={'matrix': key_matrix, 'size': 2},
                    score=result['score'],
                ),
            )

        return candidates


class HillCipher3x3GeneticHypothesis:
    def __init__(
        self,
        population_size: int = 1000,
        generations: int = 100,
        mutation_rate: float = 0.1,
        elite_fraction: float = 0.2,
    ):
        """Initialize the Hill 3x3 genetic algorithm hypothesis."""
        self.population_size = population_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        self.elite_fraction = elite_fraction

    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        results = genetic_algorithm_hill3x3(
            ciphertext,
            population_size=self.population_size,
            generations=self.generations,
            mutation_rate=self.mutation_rate,
            elite_fraction=self.elite_fraction,
        )

        candidates = []
        for i, (key_matrix, score, plaintext) in enumerate(results[:limit]):
            flat_key = [key_matrix[i][j] for i in range(3) for j in range(3)]
            key_str = "_".join(str(x) for x in flat_key)

            candidates.append(
                Candidate(
                    id=f"hill_3x3_genetic_{i}_{key_str[:20]}",
                    plaintext=plaintext,
                    key_info={'matrix': key_matrix, 'size': 3, 'method': 'genetic_algorithm'},
                    score=score,
                ),
            )

        return candidates


class BerlinClockTranspositionHypothesis:
    def __init__(self, widths: list[int] | None = None, prune: bool = True, max_perms: int = 5000):
        self.widths = widths or [5, 6, 7, 8, 10, 11, 12, 15, 24]
        self.prune = prune
        self.max_perms = max_perms

    def generate_candidates(self, ciphertext: str, limit: int = 10) -> list[Candidate]:
        all_results = []
        for n_cols in self.widths:
            max_perms_actual = min(self.max_perms, 720)
            results = search_columnar(
                ciphertext,
                min_cols=n_cols,
                max_cols=n_cols,
                max_perms_per_width=max_perms_actual,
                prune=self.prune,
                partial_length=30,
                # 30-letter English scores >= -355; shuffled text median -545 (real n-gram tables).
                partial_min_score=-420.0,
            )
            all_results.extend(results)
        all_results.sort(key=lambda r: r['score'], reverse=True)
        seen_texts = set()
        unique_results = []
        for r in all_results:
            if r['text'] not in seen_texts:
                seen_texts.add(r['text'])
                unique_results.append(r)
                if len(unique_results) >= limit:
                    break

        candidates = []
        for result in unique_results[:limit]:
            perm_str = '_'.join(str(p) for p in result['perm'])
            candidates.append(
                Candidate(
                    id=f"transposition_cols{result['cols']}_{perm_str[:50]}",
                    plaintext=result['text'],
                    key_info={'columns': result['cols'], 'permutation': result['perm']},
                    score=result['score'],
                ),
            )

        return candidates
