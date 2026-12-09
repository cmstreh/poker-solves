#!/usr/bin/env python3
"""Create tracker.csv from records.json + coverage_review.csv. Run ONCE; afterwards tracker.csv is the source of truth
(updated by update_tracker.py). Refuses to overwrite an existing tracker."""
import csv, json, os, sys, datetime
import os as _os; _os.chdir(_os.path.dirname(_os.path.abspath(__file__)))  # run from anywhere
OUT = '../tracker.csv'
if os.path.exists(OUT) and '--force' not in sys.argv: sys.exit('tracker.csv exists; refusing to overwrite')
recs = json.load(open('records.json'))
rev = {(r['subject'], r['program_slug'], r['record_slug']): r for r in csv.DictReader(open('coverage_review.csv'))}
unc = set()
for f in ['coverage_uncertain.csv', 'uncertain_extra.csv']:
    for r in csv.DictReader(open(f)): unc.add((r['subject'], r['program_slug'], r['record_slug']))
today = datetime.date.today().isoformat()
F = ['subject', 'program_slug', 'record_slug', 'status_in_list', 'question', 'source_hint', 'our_status', 'findings_row_ref', 'date', 'notes']
with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=F, quoting=csv.QUOTE_MINIMAL); w.writeheader()
    for r in recs:
        k = (r['subject'], r['program_slug'], r['record_slug']); v = rev.get(k)
        notes = []
        if r['extra_questions']: notes.append(f"list says +{r['extra_questions']} more questions not shown")
        if r['truncated']: notes.append('question text truncated (…) in list')
        if k in unc: notes.append('possible match in existing findings: see pipeline/coverage_uncertain.csv / uncertain_extra.csv (not auto-marked)')
        if v and v['decision'] == 'todo': notes.append(f"title-matched existing row {v['findings_row_ref']} but question still open: {v['reason']}")
        elif v: notes.append(v['reason'])
        w.writerow(dict(subject=r['subject'], program_slug=r['program_slug'], record_slug=r['record_slug'],
                        status_in_list=r['status_in_list'], question=r['question'].replace('\n', ' '),
                        source_hint=r['source_hint'].replace('\n', ' '), our_status=v['decision'] if v else 'todo',
                        findings_row_ref=v['findings_row_ref'] if v else '', date=today if v and v['decision'] != 'todo' else '',
                        notes='; '.join(notes)))
print('tracker rows', len(recs))
