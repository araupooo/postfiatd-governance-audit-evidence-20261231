# Consolidated governance audit framework

## Scope and limits

This repository contains a standard-library-only Python model for auditing governance decisions: decision-record schema validation, hash-chained audit-log integrity, vote-tally recomputation, quorum-threshold boundaries, dissent preservation, a model rollback-review rule, and evidence-retention boundaries. It does not execute postfiatd, does not read any live validator set, and does not attest to any real governance decision. Audit policy rules (rollback review at one-third dissent, 365-day retention example) are model rules, labeled as such wherever they appear.

## Pinned upstream citations

Pinned commit: `0085a1ff885d6a446369cf73a4430f75af22be55` (postfiatorg/postfiatd). `verify_upstream.sh` checks that this commit resolves through the GitHub API.

- `include/xrpl/protocol/SystemParameters.h:83` at the pin defines the pre-amendment majority threshold as `std::ratio<204, 256>` (comment at line 81: pre-amendment threshold is ~80%).
- `include/xrpl/protocol/SystemParameters.h:85` at the pin defines the post-amendment majority threshold as `std::ratio<67, 100>` (comment at line 84: post-amendment threshold is 67%).
- `include/xrpl/protocol/SystemParameters.h:88` at the pin defines `amendmentMajorityTime` as two weeks (comment at lines 86-87: how long a majority must be held).

Pinned blob: https://github.com/postfiatorg/postfiatd/blob/0085a1ff885d6a446369cf73a4430f75af22be55/include/xrpl/protocol/SystemParameters.h#L80-L91

## Claims checked by harness.py

1. Tally recomputation (model): counts are recomputed from the voter list (204 yes / 52 no in the sample); a duplicate voter, an ineligible voter, or an unknown choice invalidates the tally instead of being silently dropped.
2. Threshold boundaries: 204/256 (which reduces to 51/64) meets the pre-amendment threshold and 203/256 misses it, so a single vote flips the boundary outcome; 67/100 meets the post-amendment threshold and 66/100 misses it. Abstentions count in the total in this model, so 67 yes of 101 total misses 67%. An empty electorate never passes.
3. Majority window: two weeks is 1209600 seconds, matching the pinned `amendmentMajorityTime` duration in magnitude.
4. Decision-record schema (model): required fields are decision_id, title, proposer, created_at, votes, outcome, and rationale; missing fields, unknown fields, and outcomes outside {adopted, rejected, deferred, rolled_back} are rejected.
5. Hash-chained audit log (model): each entry hashes its canonical JSON (sorted keys) together with the previous entry hash; the untampered chain verifies, edits at the first, middle, and last positions are each detected, reordering is detected, truncation changes the head hash, and out-of-order timestamps are rejected. Head hashes are full 64-hex SHA-256 values.
6. Dissent and rollback (model rules): dissenting votes are preserved verbatim in the record; a no-share at or above one-third triggers the model rollback-review rule, while a 10% no-share does not. This rule is a framework policy example, not an upstream constant.
7. Retention (model rule): a record is retained at the exact retention boundary and expired one second past it.

## Audit guidance derived from the model

- Recompute tallies from voter-level records; never audit from a summary count alone.
- Record the threshold rule and electorate definition inside the decision record so boundary outcomes can be re-derived later.
- Anchor the audit-log head hash outside the log itself; a hash chain detects edits but cannot by itself prove completeness against truncation.
- Preserve dissent and rationale as first-class fields; rollback decisions need the original dissent record.

## Reproduction

Run `python3 harness.py`. Expected final lines: a `cases=... passed=... failed=0` summary, a full 64-hex-character `results_sha256=...`, and `HARNESS OK`. Unedited output is preserved in `logs/harness.log` after the generate-evidence workflow runs.
