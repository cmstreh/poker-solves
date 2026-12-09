#!/usr/bin/env python3
"""Apply one researched batch: python3 pipeline/apply_batch.py batches/bNNN/batch.json
batch.json = {"batch": "b001", "date": "YYYY-MM-DD",
  "rows": [ {13 findings columns by header name...} ],
  "records": [ {"subject","program_slug","record_slug","our_status","row_title" (or ""), "notes"} ] }
Steps: back up findings_all.csv + tracker.csv into backups/, append rows, update tracker, validate, roll back on failure."""
import csv, json, sys, os, shutil, hashlib, datetime
csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FA, TR = os.path.join(ROOT, 'findings_all.csv'), os.path.join(ROOT, 'tracker.csv')
HEADER = ['ISBN_or_edition', 'Title', 'Table_of_contents', 'Number_of_lessons', 'Lessons_per_week', 'Number_of_weeks', 'Minutes_per_lesson',
          'Days_per_lesson', 'Page_count', 'Problems_or_exercises', 'Components', 'Grade_level', 'Notes']
STATUSES = {'todo', 'resolved', 'partial', 'no_public_source', 'already_covered'}
b = json.load(open(sys.argv[1], encoding='utf-8'))
stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
bk = os.path.join(ROOT, 'backups', f"{b['batch']}-{stamp}"); os.makedirs(bk)
shutil.copy2(FA, bk); shutil.copy2(TR, bk)
old = open(FA, 'rb').read(); old_hash = hashlib.sha256(old).hexdigest()
def fail(msg):
    shutil.copy2(os.path.join(bk, 'findings_all.csv'), FA); shutil.copy2(os.path.join(bk, 'tracker.csv'), TR)
    sys.exit('ROLLED BACK: ' + msg)
existing = list(csv.reader(open(FA, encoding='utf-8')))
titles = {r[1].strip().lower() for r in existing[1:]}
nrows = len(existing)
clean = lambda s: ' '.join(str(s).split())  # no line breaks inside cells
with open(FA, 'a', newline='', encoding='utf-8') as f:
    if not old.endswith(b'\n'): f.write('\n')
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL, lineterminator='\n')
    for r in b['rows']:
        if set(r) != set(HEADER): fail(f"row keys != header: {r.get('Title')}")
        if r['Title'].strip().lower() in titles: fail('duplicate title: ' + r['Title'])
        titles.add(r['Title'].strip().lower()); w.writerow([clean(r[h]) for h in HEADER])
# tracker update
tr = list(csv.DictReader(open(TR, encoding='utf-8'))); F = list(tr[0].keys())
idx = {(t['subject'], t['program_slug'], t['record_slug']): t for t in tr}
title_line = {}
for i, r in enumerate(csv.reader(open(FA, encoding='utf-8'))):
    if i: title_line[r[1]] = i + 1
for rec in b['records']:
    k = (rec['subject'], rec['program_slug'], rec['record_slug'])
    if k not in idx: fail(f'record not in tracker: {k}')
    if rec['our_status'] not in STATUSES: fail('bad status ' + rec['our_status'])
    t = idx[k]
    if t['our_status'] not in ('todo', 'partial'): fail(f'record already {t["our_status"]}: {k}')
    ref = ''
    if rec.get('row_title'):
        if rec['row_title'] not in title_line: fail('row_title not found: ' + rec['row_title'])
        ref = f"findings_all:{title_line[rec['row_title']]}"
    t.update(our_status=rec['our_status'], findings_row_ref=ref, date=b['date'],
             notes=clean(f"[{b['batch']}] {rec.get('notes', '')}" + (f" | {t['notes']}" if t['notes'] else '')))
tmp = TR + '.tmp'
with open(tmp, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=F, lineterminator='\n'); w.writeheader(); w.writerows(tr)
os.replace(tmp, TR)
# validation
new = open(FA, 'rb').read()
if hashlib.sha256(new[:len(old)]).hexdigest() != old_hash: fail('prefix of findings_all.csv changed')
rows = list(csv.reader(open(FA, encoding='utf-8')))
if rows[0] != HEADER: fail('header changed')
bad = [i for i, r in enumerate(rows, 1) if len(r) != 13]
if bad: fail(f'rows without 13 columns: {bad[:10]}')
tl = [r[1].strip().lower() for r in rows[1:]]
if len(tl) != len(set(tl)): fail('duplicate titles after append')
if any('\n' in c or '\r' in c for r in rows for c in r): fail('line break inside a cell')
if len(new.splitlines()) != len(rows): fail('physical lines != csv rows')
t2 = list(csv.DictReader(open(TR, encoding='utf-8')))
if len(t2) != len(tr): fail('tracker row count changed')
print(f"OK {b['batch']}: +{len(rows) - nrows} findings rows (now {len(rows)} lines), {len(b['records'])} tracker records updated; backup {bk}")
