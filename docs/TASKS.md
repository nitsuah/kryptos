# Tasks

> 🧭 [kryptos](../README.md) · [Index](./INDEX.md) · [Features](./FEATURES.md) · [Roadmap](./ROADMAP.md) · **Tasks** · [Changelog](./CHANGELOG.md) · [Metrics](./METRICS.md) <!-- nav -->

Last Updated: 2026-11-24

---

## In Progress

- _None._

## Todo

Two queues: code that can be built here (Phase 9 and platform), and sourcing that needs a person (Phase 8). The ranked
rationale for the code items is in [`docs/analysis/K4_NEGATIVE_SPACE.md`](./analysis/K4_NEGATIVE_SPACE.md#open-ranked).

### Cryptanalysis frontier — code (Phase 9)

Each item needs exact search or shuffled-ciphertext controls, a positive-control test, and a ledger entry with the
right tier (see `docs/GOVERN.md`).

- [ ] **Irregular transpositions + periodic key** — every tied Myszkowski pattern, widths 3–8, is eliminated; keyed columnar widths 15–26 and bearing routes were already covered. Still untested: disrupted or incomplete columnar and turning grilles, which need a declared key space first.
- [x] **Length-changing masking** — letters inserted or dropped between the two crib blocks are covered to period 23 (`nulls_between_cribs`); a change inside a crib word would contradict the published positions. With a transposition it stays open in the ledger.
- [x] **Two non-periodic layers** — columnar + autokey now reaches width 8 and columnar + English running key width 9; neither shows signal above its controls.
- [x] **Named running-key sources under transposition** — K1–K3 ciphertexts, K0 Morse and Cyrillic Projector keywords: no signal above shuffled controls (`frontier_scoped.named_running_key_scan`). The Projector's full plaintext is not in this repo.
- [x] **Hill 6×6+ with partial blocks** — not testable from the cribs: at most 3 full blocks give 3 equations for 6 or more unknowns per row, and a transposition adds none.
- [x] **Per-letter Weltzeituhr lookup keys** — two declared traversals of the 2017 transcription (city initials, cities per face) show no signal. Other rules need declaring first.

### Platform

- [x] **Retire Netlify leftovers** — deleted `netlify.toml` and the `kryptos-k4.netlify.app` CORS entries.
- [x] **"Try a hypothesis" dashboard module** — in the Lab tab.
- [x] **Candidate submission gate (code)** — length, crib, reproduction, ledger-conflict and attempt-record checks (`kryptos.k4.candidate_checks`).
- [ ] **Owner:** cancel the `kryptos-k4` site and its plan in the Netlify account.
- [ ] **Owner:** approve or edit `docs/SUBMISSION_POLICY.md`.
- [ ] **Owner:** run `python -m kryptos.k4.rescore_candidates` with your `DATABASE_URL` and paste the output on #332.

### Primary-source sourcing — needs you (Phase 8)

- [ ] **Owner:** send the compass-rose bearing question, by the drafts in [OWNER_DRAFTS](./reference/OWNER_DRAFTS.md) (FOIA or Elonka Dunin).
- [ ] **Owner:** send the research-visit question to CIA Public Affairs, by the draft in [OWNER_DRAFTS](./reference/OWNER_DRAFTS.md).
- [ ] **Source the Weltzeituhr's pre-1997 faces and physical orientation** — the 2017 top/bottom transcription is now captured as provisional data in `kryptos.k4.world_clock_faces_2017`, but the clock was renovated in 1997 and the 1990 city names/zone assignments are not established. Find pre-1997 photos (look for LENINGRAD, ALMA ATA and BRATISLAVA), complete the physical ring order, and document the relevant orientation. The wind-rose mosaic's bearing is also still unmeasured. Progress: `docs/sources/WELTZEITUHR_PRE1997.md` transcribes eight faces from a 1970 photo and lists unread 1989/1990 photos.
  - Priority: P2
  - Type: Research (physical)
- [ ] **Check Sanborn's quotes against the primary pages** — `docs/sources/SANBORN_QUOTES.md` gives each quote a confidence tier; several source pages blocked automated fetches. A manual read of those pages would firm up the "masking" and "not a math solution" statements the open fronts lean on.
  - Priority: P3
  - Type: Research

---

## Done

- **2026-11-24 — Dashboard browser journeys (#328).** Playwright specs in `frontend/e2e/journeys.spec.ts` run against `vite preview` with every `/api` call stubbed: the K4 grid renders 97 cell buttons with the 24 known-plaintext cells labelled, every module opens by hash deep link and by the next arrow (with wrap-around), and an unreachable or 503 API shows OFFLINE and the unreachable notice instead of stale ONLINE. New `frontend-e2e` CI job in the pinned Playwright image.
- **2026-10-09 — Long clue-derived columnar frontier.** Added an exact crib-gated test of conventional column orders derived from transcribed World Clock city labels and city+K1/K2-key combinations at widths 15–26. Tests both layer orders, periods 1–22, three alphabet seeds and five substitution families; a planted control verifies the checker. This is a bounded null/coverage expansion, not closure of the broader irregular-transposition or per-letter-clock-key tasks. See `docs/analysis/K4_KEYED_COLUMNAR_FRONTIER.md`.
- **2026-09-30 — Single-page dashboard.** Tabs replaced by one fixed-height screen: five modules (K4, Ledger, Attacks, Lab, System) on a ring, each fitting the viewport without page scrolling; a drawing of the Weltzeituhr replaces the Mengenlehreuhr lamp clock; paper-and-lavender styling instead of teal screens; ledger and job history now have UI (`docs/reference/DASHBOARD.md`).
- **2026-09-30 — Docs pass.** README rewritten around where K4 stands; ROADMAP, TASKS, INDEX, FEATURES, METRICS, GOVERN and the analysis docs brought up to date; the unbuilt Akira spec archived.
- **2026-09-28 — Frontier checks (P22)** in `kryptos.k4.frontier_checks`: recurrence keys, periodic key + arbitrary mixed alphabet, dial keys, bearing routes and Hill 4×4 eliminated; wide columnar widths 10–14 by exact search; running keys from any English text and Hill 5×5 statistical; the full-plaintext reconstruction fits no tested family.
- **2026-09-28 — Main scorer on real n-gram tables.** `scoring` loads `data/ngrams/english_{2,3,4}grams.tsv` (the old tables held about ten entries each). English vs shuffled English on 97 letters: Cohen's d 4.2 → 9.4, overlap 30/300 → 0 (`test_k4_ngram_calibration.py`). Score thresholds that depended on the old scale were recalibrated: the pipeline's partial-score pruning floor (-560 over 40 letters), the hypothesis pruning floor (-420 over 30 letters), and the composite Eureka snapshot floor (-1300; the old 80 could never be reached). `EurekaSignal` itself is crib-based and unchanged. Stored top candidates from earlier sweeps were ranked with the old tables.
- **2026-09-28 — Crib-constraint engine (P21)** in `kryptos.k4.crib_constraints`: autokey, linear, progressive, digit and sculpture-corpus running keys; dictionary Quagmire I–III (231,933 alphabets); columnar (2–9) and geometric transposition × periodic key.
- **2026-09-28 — Structural checks** in `kryptos.k4.structural_checks`: double periodic keys (p1 + p2 ≤ 24), Quagmire IV (vocabulary × dictionary and dictionary × dictionary), K3-style double rotation, columnar + autokey/running key, nulls, Hill 2×2/3×3, output-alphabet eliminations, Chaocipher (sampled), error-tolerant scans against 15 shuffled controls.
- **2026-09-28 — Real scoring word list**: 261k words (`english-words`), English/random separation 1.55 → 1.91.
- **2026-09-28 — Persistence**: crib-constraint runs in `k4_constraint_runs`, attack jobs in `k4_attack_jobs`.

_Earlier completed tasks were moved verbatim to [archive/2026-completed-roadmap-and-tasks.md](./archive/2026-completed-roadmap-and-tasks.md)
in the 2027 planning reset (2026-09-24) and summarized in [FEATURES](./FEATURES.md); per-vector results live in
`docs/analysis/K4_ACTIVE_RESEARCH.md` / `K4_CAPABILITY_TABLE.md`._
