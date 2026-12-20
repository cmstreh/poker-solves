#!/usr/bin/env python3
"""Build queue.csv: one row per (subject, program) in research order.
priority = records per research unit (instrument/part variants of one book share an answer) * (0.5 + share of records with a concrete source hint)
           * 0.4 if most records are BACKUP MECHANIC (already searched hard upstream) ; ties -> more records first.
Only records whose tracker status is 'todo' count."""
import csv, json, re, collections
import os as _os; _os.chdir(_os.path.dirname(_os.path.abspath(__file__)))  # run from anywhere
CLEAR = re.compile(r'https?://|ISBN|isbn|[Ss]ettled by|[Ww]ould settle|sample|table of contents|contents page|contents note|scope and sequence|syllabus|pacing guide', re.I)
tr = list(csv.DictReader(open('../tracker.csv', encoding='utf-8')))
by = collections.defaultdict(list)
for t in tr:
    if t['our_status'] == 'todo': by[(t['subject'], t['program_slug'])].append(t)
INSTR = set('flute oboe bassoon clarinet clarinets saxophone sax trumpet cornet horn trombone baritone euphonium tuba percussion bells bell mallet mallets snare timpani bass violin viola cello piano guitar keyboard bc tc bb eb b e f flat alto tenor bari contrabass electric string strings drum drums recorder conductor score teacher teachers'.split())
def book_key(slug): return '-'.join(t for t in slug.split('-') if t and t not in INSTR)
qprog = collections.defaultdict(set)
for t in tr: qprog[t['question']].add((t['subject'], t['program_slug']))
def unit(t):  # records sharing a unit share one answer
    return book_key(t['record_slug'])   # instrument/part variants of one book share one answer
rows = []
for (s, p), v in by.items():
    nq = len({unit(t) for t in v})
    hint = sum(bool(CLEAR.search(t['question'] + ' ' + t['source_hint'])) for t in v) / len(v)
    bm = sum(t['status_in_list'].startswith('BACKUP') for t in v) / len(v)
    pr = (len(v) / nq) * (0.5 + hint) * (0.4 if bm > 0.5 else 1.0)
    rows.append(dict(subject=s, program_slug=p, todo_records=len(v), research_units=nq, clear_hint_share=round(hint, 2),
                     backup_share=round(bm, 2), priority=round(pr, 3)))
rows.sort(key=lambda r: (-r['priority'], -r['todo_records'], r['program_slug']))
# User request 2026-12-20: international programs (UK GCSE/KS3/A-Level, Cambridge International/IGCSE, IB,
# Australian, Canadian, Singapore, Chinese PEP, UK/Canadian music exam boards) go to the bottom of the queue.
# The list is pipeline/international_programs.csv; within each group the priority order is kept.
import os
INTL = set()
if os.path.exists('international_programs.csv'):
    INTL = {(x['subject'], x['program_slug']) for x in csv.DictReader(open('international_programs.csv', encoding='utf-8'))}
rows = [r for r in rows if (r['subject'], r['program_slug']) not in INTL] + [r for r in rows if (r['subject'], r['program_slug']) in INTL]
for i, r in enumerate(rows, 1): r['rank'] = i
with open('../queue.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['rank', 'subject', 'program_slug', 'todo_records', 'research_units', 'clear_hint_share', 'backup_share', 'priority'])
    w.writeheader(); w.writerows(rows)
print('queued programs', len(rows), 'todo records', sum(r['todo_records'] for r in rows))
for r in rows[:25]: print(r)
