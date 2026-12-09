#!/usr/bin/env python3
"""Conservative title->record matching. Writes coverage_confident.csv and coverage_uncertain.csv."""
import csv, json, re, sys
import os as _os; _os.chdir(_os.path.dirname(_os.path.abspath(__file__)))  # run from anywhere
csv.field_size_limit(10**9)
recs = json.load(open('records.json'))
ALIAS = {'tgtb': 'good beautiful', 'mus': 'math u see', 'mif': 'math in focus', 'em': 'everyday mathematics',
         'aar': 'all about reading', 'aas': 'all about spelling', 'ba': 'beast academy', 'tt': 'teaching textbooks',
         'mlle': 'math lessons living education', 'etc': 'explode the code', 'rs': 'rod staff', 'math': 'math'}
SYN = {'mathematics': 'math', 'arithmetic': 'arithmetic', '&': 'and', 'gr': 'grade', 'lvl': 'level'}
STOP = {'the', 'and', 'of', 'a', 'an', 'for', 'with', 'set', 'book', 'books', 'level', 'grade', 'student', 'edition', 'ed', 'homeschool'}
def toks(s):
    s = s.lower().replace('&', ' and ').replace('’', "'")
    out = []
    for t in re.findall(r'[a-z0-9]+', s):
        t = SYN.get(t, t); out.append(t)
    return out
def rec_tokens(slug):
    out = []
    for t in slug.split('-'):
        if not t: continue
        out += ALIAS[t].split() if t in ALIAS else [SYN.get(t, t)]
    return out
def nums(ts): return {t for t in ts if t.isdigit() and len(t) < 4}
findings = []
for src, path in [('master', '/workspace/curriculum-toc/master_unresolved_toc_findings.csv'), ('new', '/workspace/curriculum-toc/new_toc_rows.csv')]:
    rows = list(csv.reader(open(path, encoding='utf-8')))
    for i, row in enumerate(rows[1:], 2):
        if len(row) > 1: findings.append((src, i, row[1], row[0]))
conf, unc = [], []
for r in recs:
    rt = [t for t in rec_tokens(r['record_slug']) if t not in STOP]
    if not rt: continue
    rn = nums(rt)
    for src, ln, title, isbn in findings:
        tt = toks(title + ' ' + isbn); ts = set(tt) | {t.rstrip('s') for t in tt}
        hit = [t for t in rt if t in ts or t.rstrip('s') in ts]
        frac = len(hit) / len(rt)
        tn = {n for n in nums(tt) if int(n) <= 12}
        if not rn <= nums(tt): continue          # every number in the record slug must appear in title
        if rn == set() and tn: num_ok = False     # title has a level number, record has none
        else: num_ok = tn <= rn or not tn
        row = dict(subject=r['subject'], program_slug=r['program_slug'], record_slug=r['record_slug'], findings_file=src,
                   findings_line=ln, title=title, token_overlap=round(frac, 2))
        if frac == 1.0 and num_ok and len(rt) >= 2: conf.append(row)
        elif frac >= 0.7 and num_ok and len(hit) >= 2 and rt[0] in hit and (rn or not tn): unc.append(row)
ck = {(c['subject'], c['program_slug'], c['record_slug']) for c in conf}
unc = [u for u in unc if (u['subject'], u['program_slug'], u['record_slug']) not in ck]
for name, data in [('coverage_confident.csv', conf), ('coverage_uncertain.csv', unc)]:
    with open(name, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['subject', 'program_slug', 'record_slug', 'findings_file', 'findings_line', 'title', 'token_overlap'])
        w.writeheader(); w.writerows(data)
print('confident pairs', len(conf), 'records', len(ck))
print('uncertain pairs', len(unc), 'records', len({(u['subject'], u['program_slug'], u['record_slug']) for u in unc}))
