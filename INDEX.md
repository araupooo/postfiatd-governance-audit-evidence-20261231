# Index

| Claim | Harness case(s) | Source |
| --- | --- | --- |
| Tally recomputation from voter list | tally-recompute | harness.py model |
| Duplicate/ineligible/invalid votes invalidate tally | duplicate-voter-rejected, ineligible-voter-rejected, invalid-choice-rejected | harness.py model |
| Pre-amendment threshold 204/256 | pre-threshold-value, pre-boundary-pass, pre-boundary-fail, one-vote-sensitivity | include/xrpl/protocol/SystemParameters.h:83 at pin 0085a1ff885d6a446369cf73a4430f75af22be55 |
| Post-amendment threshold 67/100 | post-boundary-pass, post-boundary-fail, abstain-counted-in-total, zero-total-never-passes | include/xrpl/protocol/SystemParameters.h:85 at pin |
| Majority window two weeks | majority-window-seconds | include/xrpl/protocol/SystemParameters.h:88 at pin |
| Decision-record schema | schema-valid, schema-missing-field, schema-unknown-field, schema-bad-outcome | harness.py model |
| Hash-chained audit log integrity | chain-verifies, chain-head-full-hash, tamper-pos-0/1/2, reorder-detected, truncation-head-mismatch, canonical-key-order, monotonic-time-enforced | harness.py model |
| Dissent preservation and rollback review | dissent-preserved, rollback-review-trigger, rollback-review-clear | harness.py model rules |
| Evidence retention boundary | retention-boundary-in, retention-boundary-out | harness.py model rule |
| Upstream pin resolves | logs/upstream-pin.log | verify_upstream.sh |
