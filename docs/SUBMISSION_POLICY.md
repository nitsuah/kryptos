# K4 candidate submission policy

> 🧭 [kryptos](../README.md) · [Index](./INDEX.md) · [Features](./FEATURES.md) · [Roadmap](./ROADMAP.md) · [Tasks](./TASKS.md) · [Changelog](./CHANGELOG.md) · [Metrics](./METRICS.md) <!-- nav -->

> **Status: DRAFT, awaiting owner approval.** Until the owner approves this file (a comment on #332 or a
> merge that removes this banner), the gate stays closed: no automatic submission, and no agent submits
> a guess to Paradigm's checker.

## Why a policy

Paradigm's K4 checker accepts guesses at $1 each and compares them with a keyed SHA-256/HMAC commitment
(see `docs/analysis/K4_ACTIVE_RESEARCH.md`). The fee exists to stop bulk guessing, so each guess should be
rare and already well supported. Each guess costs money and may be visible to the verifier operator.

## Rules

1. **Human in the loop.** Submission is always a manual act by the owner. No agent, job or script may
   call the checker. The gate below only decides whether a candidate is *eligible* to be proposed.
2. **Eligibility checks (all required).**
   - Passes `kryptos.k4.candidate_checks.check_candidate` with `all_checks_pass: true`: exactly 97 letters,
     all known cribs agree, and the stated family and key reproduce the plaintext from the K4 ciphertext.
   - Has an attempt record that gives the method, parameters and the control run, so the result can be
     repeated.
   - Is not already recorded as submitted or rejected (no duplicate guesses).
   - The score used to rank it is not from the placeholder n-gram tables (rows ranked before 2026-09-28
     must be re-scored first; see the re-score item in `docs/TASKS.md`).
3. **Explanation required.** A derivation that explains how the visible ciphertext becomes the plaintext
   under an explicit model. Matching a recovered archive phrase or passing a partial crib check is not enough.
4. **Budget.** At most 3 submissions per calendar month and $10 in total per quarter, unless the owner
   raises the cap in writing on #332.
5. **Record.** After a submission the owner records the date, the candidate hash (not the plaintext, until
   the result is known) and the verifier response in the attempt records.
6. **Disclosure.** Any claimed solve is published only after the owner decides; follow Paradigm's rules
   for the CTF.

## Open items for the owner

- Confirm or change the budget in rule 4.
- Confirm that the duplicate check in rule 2 should block on "submitted" or "rejected" only, not on any prior attempt.
- Approve, or reply with edits, on #332.

Rule 2's checks are in `kryptos.k4.candidate_checks`. They read attempt records from `config/k4_attempts.json`
(a list of `candidate_sha256`, `method`, `parameters`, `control`, `status`), block on "submitted" or "rejected" only, and
also refuse a key that an eliminated ledger entry already covers. The re-score condition is not checked in code.
