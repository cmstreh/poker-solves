#!/usr/bin/env python3
"""Parse UNRESOLVED_RECORDS.md into records.json (one dict per record). Read-only on the .md."""
import re, json, sys, collections
import os as _os; _os.chdir(_os.path.dirname(_os.path.abspath(__file__)))  # run from anywhere
SRC = sys.argv[1] if len(sys.argv) > 1 else '/workspace/curriculum-toc/UNRESOLVED_RECORDS.md'
subj = prog = None; prog_n = {}; recs = []; problems = []
rec_re = re.compile(r'^- `([^`]+)` · (.*)$')
for ln, line in enumerate(open(SRC, encoding='utf-8'), 1):
    line = line.rstrip('\n')
    if line.startswith('## '):
        subj = re.match(r'## (\S+)', line).group(1); continue
    if line.startswith('### '):
        m = re.match(r'### (\S+) — (\d+)\s*$', line)
        if not m: problems.append((ln, 'bad program heading', line[:120])); continue
        prog = m.group(1); key = f'{subj}/{prog}'
        if key in prog_n: problems.append((ln, 'duplicate program heading within subject', key))
        prog_n[key] = int(m.group(2)); continue
    m = rec_re.match(line)
    if m:
        slug, rest = m.groups()
        parts = rest.split(' · ', 1)
        status = parts[0].strip(); body = parts[1].strip() if len(parts) > 1 else ''
        more = re.search(r'\(\+(\d+) more questions?\)\s*$', body)
        q, hint = body, ''
        i = body.find('?')
        if i != -1: q, hint = body[:i+1].strip(), body[i+1:].strip()
        recs.append(dict(subject=subj, program_slug=prog, record_slug=slug, status_in_list=status,
                         question=q, source_hint=hint, extra_questions=int(more.group(1)) if more else 0,
                         line=ln, truncated='…' in body))
        continue
    if line.startswith('  ') and recs and line.strip():
        recs[-1]['source_hint'] = (recs[-1]['source_hint'] + ' ' + line.strip()).strip()
        recs[-1].setdefault('cont_lines', 0); recs[-1]['cont_lines'] += 1
        if '"], "not' in line or '", "' in line: recs[-1]['json_leak'] = True
        continue
    if line.strip() and ln > 10:
        problems.append((ln, 'unparsed line', line[:120]))
# checks
cnt = collections.Counter(f"{r['subject']}/{r['program_slug']}" for r in recs)
for p, n in prog_n.items():
    if cnt[p] != n: problems.append((0, 'program count mismatch', f'{p}: heading {n}, bullets {cnt[p]}'))
dup = [s for s, c in collections.Counter(r['record_slug'] for r in recs).items() if c > 1]
for d in dup: problems.append((0, 'duplicate record slug', d))
json.dump(recs, open('records.json', 'w'), ensure_ascii=False)
json.dump(prog_n, open('programs.json', 'w'))
print('records', len(recs), 'program headings (subject/program)', len(prog_n), 'distinct program slugs', len({k.split('/')[1] for k in prog_n}), 'programs_with_records', len(cnt))
print('status counts:'); [print(' ', c, s[:110]) for s, c in collections.Counter(r['status_in_list'] for r in recs).most_common()]
print('subjects', collections.Counter(r['subject'] for r in recs))
print('continuation-line records', sum(1 for r in recs if r.get('cont_lines')), 'json-leak', sum(1 for r in recs if r.get('json_leak')))
print('truncated (…)', sum(r['truncated'] for r in recs), 'with +more questions', sum(1 for r in recs if r['extra_questions']))
print('problems', len(problems)); [print(' ', p) for p in problems[:30]]
json.dump(problems, open('parse_problems.json', 'w'), ensure_ascii=False, indent=1)
