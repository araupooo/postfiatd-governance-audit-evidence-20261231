# Stdlib-only model of governance decision auditing.
# It does not execute postfiatd. Threshold constants mirror
# include/xrpl/protocol/SystemParameters.h at the pinned commit
# cited in REPORT.md; audit policy rules are model rules.
import copy
import hashlib
import json
from fractions import Fraction

PRE = Fraction(204, 256)
POST = Fraction(67, 100)
MAJORITY_SECONDS = 14 * 24 * 3600
REQUIRED = {'decision_id', 'title', 'proposer', 'created_at', 'votes', 'outcome', 'rationale'}
OUTCOMES = {'adopted', 'rejected', 'deferred', 'rolled_back'}

def passes(yes, total, threshold):
    return total > 0 and Fraction(yes, total) >= threshold

def tally(votes, eligible):
    seen = set()
    counts = {'yes': 0, 'no': 0, 'abstain': 0}
    for voter, choice in votes:
        if voter in seen or voter not in eligible or choice not in counts:
            return None
        seen.add(voter)
        counts[choice] += 1
    return counts

def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(',', ':'))

def chain(records):
    prev = '0' * 64
    out = []
    for record in records:
        entry = dict(record)
        entry['prev'] = prev
        entry['hash'] = hashlib.sha256(canonical(entry).encode()).hexdigest()
        prev = entry['hash']
        out.append(entry)
    return out

def verify_chain(entries):
    prev = '0' * 64
    last_time = -1
    for entry in entries:
        if entry.get('prev') != prev:
            return False
        body = {k: v for k, v in entry.items() if k != 'hash'}
        if hashlib.sha256(canonical(body).encode()).hexdigest() != entry.get('hash'):
            return False
        if entry['created_at'] < last_time:
            return False
        last_time = entry['created_at']
        prev = entry['hash']
    return True

def valid_record(record):
    if set(record) != REQUIRED:
        return False
    if record['outcome'] not in OUTCOMES:
        return False
    if not isinstance(record['created_at'], int) or record['created_at'] < 0:
        return False
    if not record['decision_id'] or not record['rationale']:
        return False
    return True

def rollback_review(counts):
    total = sum(counts.values())
    return total > 0 and Fraction(counts['no'], total) >= Fraction(1, 3)

def retained(created_at, now, retention_days):
    return now <= created_at + retention_days * 86400

cases = []
def check(name, ok, detail):
    cases.append((name, bool(ok), detail))

eligible = {'v%d' % i for i in range(300)}
votes = [('v%d' % i, 'yes') for i in range(204)] + [('v%d' % i, 'no') for i in range(204, 256)]
counts = tally(votes, eligible)
check('tally-recompute', counts == {'yes': 204, 'no': 52, 'abstain': 0}, '204 yes / 52 no recomputed from voter list')
check('duplicate-voter-rejected', tally(votes + [('v0', 'yes')], eligible) is None, 'second vote by same voter invalidates tally')
check('ineligible-voter-rejected', tally([('outsider', 'yes')], eligible) is None, 'voter outside eligible set invalidates tally')
check('invalid-choice-rejected', tally([('v0', 'maybe')], eligible) is None, 'unknown choice invalidates tally')
check('pre-threshold-value', PRE == Fraction(51, 64), '204/256 reduces to 51/64')
check('pre-boundary-pass', passes(204, 256, PRE), '204/256 meets pre-amendment threshold')
check('pre-boundary-fail', not passes(203, 256, PRE), '203/256 misses pre-amendment threshold')
check('post-boundary-pass', passes(67, 100, POST), '67/100 meets post-amendment threshold')
check('post-boundary-fail', not passes(66, 100, POST), '66/100 misses post-amendment threshold')
check('one-vote-sensitivity', passes(204, 256, PRE) != passes(203, 256, PRE), 'single vote flips boundary outcome')
check('zero-total-never-passes', not passes(0, 0, POST), 'empty electorate cannot pass')
check('majority-window-seconds', MAJORITY_SECONDS == 1209600, 'two weeks = 1209600 seconds')
check('abstain-counted-in-total', not passes(67, 101, POST), '67 yes of 101 total (incl. abstain) misses 67%')
records = [
    {'decision_id': 'd1', 'title': 'Enable feature', 'proposer': 'alice', 'created_at': 1000, 'votes': [['v0', 'yes']], 'outcome': 'adopted', 'rationale': 'tally met threshold'},
    {'decision_id': 'd2', 'title': 'Raise parameter', 'proposer': 'bob', 'created_at': 2000, 'votes': [['v1', 'no']], 'outcome': 'deferred', 'rationale': 'dissent recorded'},
    {'decision_id': 'd3', 'title': 'Rollback feature', 'proposer': 'carol', 'created_at': 3000, 'votes': [['v2', 'yes']], 'outcome': 'rolled_back', 'rationale': 'rollback criteria met'},
]
entries = chain(records)
check('schema-valid', all(valid_record(r) for r in records), 'all sample records satisfy schema')
bad = dict(records[0]); del bad['rationale']
check('schema-missing-field', not valid_record(bad), 'missing rationale rejected')
bad2 = dict(records[0]); bad2['extra'] = 1
check('schema-unknown-field', not valid_record(bad2), 'unknown field rejected')
bad3 = dict(records[0]); bad3['outcome'] = 'maybe'
check('schema-bad-outcome', not valid_record(bad3), 'outcome outside enum rejected')
check('chain-verifies', verify_chain(entries), 'untampered hash chain verifies')
check('chain-head-full-hash', len(entries[-1]['hash']) == 64, 'head hash is full 64 hex chars')
for pos in (0, 1, 2):
    tampered = copy.deepcopy(entries)
    tampered[pos]['title'] = 'Forged title'
    check('tamper-pos-%d' % pos, not verify_chain(tampered), 'edit at position %d detected' % pos)
reordered = [entries[1], entries[0], entries[2]]
check('reorder-detected', not verify_chain(reordered), 'reordered entries detected')
check('truncation-head-mismatch', chain(records[:2])[-1]['hash'] != entries[-1]['hash'], 'truncated log head differs from full head')
check('canonical-key-order', canonical({'b': 1, 'a': 2}) == canonical({'a': 2, 'b': 1}), 'canonical JSON independent of key order')
check('rollback-review-trigger', rollback_review({'yes': 60, 'no': 40, 'abstain': 0}), 'no-share 40% triggers model rollback review')
check('rollback-review-clear', not rollback_review({'yes': 90, 'no': 10, 'abstain': 0}), 'no-share 10% does not trigger review')
check('dissent-preserved', entries[1]['votes'] == [['v1', 'no']] and entries[1]['outcome'] == 'deferred', 'dissenting vote retained in record')
check('retention-boundary-in', retained(1000, 1000 + 365 * 86400, 365), 'record retained at exact retention boundary')
check('retention-boundary-out', not retained(1000, 1001 + 365 * 86400, 365), 'record expired one second past boundary')
check('monotonic-time-enforced', not verify_chain(chain([records[1], records[0]])), 'out-of-order timestamps rejected')

lines = []
passed = 0
for name, ok, detail in cases:
    lines.append('case %s %s %s' % (name, 'PASS' if ok else 'FAIL', detail))
    passed += 1 if ok else 0
body = '\n'.join(lines) + '\n'
print(body, end='')
print('cases=%d passed=%d failed=%d' % (len(cases), passed, len(cases) - passed))
print('results_sha256=' + hashlib.sha256(body.encode()).hexdigest())
print('HARNESS OK' if passed == len(cases) else 'HARNESS FAIL')
