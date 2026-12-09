import json, csv, re
S = 'src/'
def lst(f): return [l for l in open(S + f).read().split('\n') if l.strip()]
def first_by_num(f):
    d = {}
    for l in lst(f):
        m = re.match(r'(\d+)[A-Za-z]?\.\s+(.*)', l)
        if m: d.setdefault(int(m.group(1)), re.sub(r'\s+-\s+(Timpani|Percussion.*|Solo|Part \d)$', '', m.group(2)))
    return d
def opus_list(f, pat):
    d = {}
    for l in lst(f):
        m = re.search(pat, l)
        if m: d.setdefault((int(m.group(1)), int(m.group(2))), re.sub(r'\s+-\s+(Timpani|Percussion.*|Duet|For Percussion Only.*)$', '', m.group(3)).strip())
    return d
ee1, ee2, et3 = first_by_num('essential-elements-for-band-book-1-26988.html.list.txt'), first_by_num('essential-elements-for-band-book-2-775.html.list.txt'), first_by_num('et3.list.txt')
mos1 = opus_list('mos-27505.list.txt', r'^(\d+)\.(\d+)\s+(.*)')
mos2 = opus_list('measures-of-success-book-2-6046.html.list.txt', r'Opus (\d+) - \d+\.(\d+)\s+(.*)')
moss2 = opus_list('measures-of-success-for-string-orchestra-book-2-14118.html.list.txt', r'Opus (\d+) - \d+\.?(\d+)\.?\s+(.*)')
def toc_num(d): return '; '.join(f'{n} {t}' for n, t in sorted(d.items()))
def toc_opus(d):
    out = []
    for o in sorted({k[0] for k in d}):
        ks = sorted(k for k in d if k[0] == o and k[1] > 0)
        out.append(f'Opus {o} ({len(ks)}): ' + '; '.join(f'{o}.{k[1]} {d[k]}' for k in ks))
    return ' | '.join(out)
def opus_counts(d): return {o: max(k[1] for k in d if k[0] == o) for o in sorted({k[0] for k in d})}
c1, c2, cs2 = opus_counts(mos1), opus_counts(mos2), opus_counts(moss2)
MM = 'https://search.makemusic.com/p/'
BRO = 'https://www.halleonard.com/bin/MiscBandOrchestraEebandbrch2025.pdf'
NOPACE_EE = 'Pace: no public source. Tried: halleonard.com product pages and /ee/band/ pages, the 2025 EE Band brochure (' + BRO + '), retailer listings; a pace would only be in the Teacher Resource Kit / conductor score, not readable online.'
NOPACE_MOS = 'Pace: no public source. Tried: fjhmusic.com book pages and MP3 player pages, MakeMusic catalog, retailer listings (Sweetwater, Musician\'s Friend, Chesbro); the Teacher\'s Manual (364 pp for Book 1) is not readable online.'
E = lambda **k: {h: k.get(h, '') for h in ['ISBN_or_edition','Title','Table_of_contents','Number_of_lessons','Lessons_per_week','Number_of_weeks','Minutes_per_lesson','Days_per_lesson','Page_count','Problems_or_exercises','Components','Grade_level','Notes']}
rows = [
 E(ISBN_or_edition='Hal Leonard Essential Elements for Band (EE2000 line and 2025 "REVISED" printing; Hal Leonard says the new edition keeps the same page and song numbers). Flute part: HL 00870243, ISBN 9798350120561',
   Title='Essential Elements for Band Book 1 (all instrument parts)', Table_of_contents=toc_num(ee1),
   Number_of_lessons='187 numbered exercises (1-187), plus unnumbered Rubank studies in 4 keys, rhythm studies and online bonus tracks',
   Lessons_per_week='Not stated by publisher', Number_of_weeks='Not stated by publisher', Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
   Page_count='60 (Hal Leonard listing, Flute Book 1, current printing)',
   Problems_or_exercises=f'187 numbered exercises; {sum("Quiz" in t for t in ee1.values())} Essential Elements Quizzes (#{", #".join(str(n) for n,t in sorted(ee1.items()) if "Quiz" in t)}); {sum("Creativity" in t for t in ee1.values())} Essential Creativity items',
   Components='17 student instrument books (flute, oboe, bassoon, Bb clarinet, Eb alto clarinet, Bb bass clarinet, Eb alto sax, Bb tenor sax, Eb bari sax, Bb trumpet, F horn, trombone, baritone B.C., baritone T.C., tuba, electric bass, percussion/keyboard percussion) + conductor score + EEi online audio',
   Grade_level='Beginning band (year 1)',
   Notes=f'Exercise numbering is shared by all instrument books (unison band method); list from the MakeMusic catalog of the book ({MM}essential-elements-for-band-book-1-26988/interactive), highest number 187 with no gaps. Same numbering in new edition per {BRO}. The brochure lists 12 full band arrangements for Book 1. ' + NOPACE_EE),
 E(ISBN_or_edition='Hal Leonard Essential Elements for Band Book 2 with EEi. Flute part: HL 00870317, ISBN 9798350136708',
   Title='Essential Elements for Band Book 2 (all instrument parts)', Table_of_contents=toc_num(ee2),
   Number_of_lessons='186 numbered exercises (1-186), incl. key studies grouped by concert key (#159-186)',
   Lessons_per_week='Not stated by publisher', Number_of_weeks='Not stated by publisher', Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
   Page_count='48 (Hal Leonard listing, Flute Book 2)',
   Problems_or_exercises=f'186 numbered exercises; {sum("Quiz" in t for t in ee2.values())} Essential Elements Quizzes',
   Components='Student instrument books (same parts as Book 1 incl. alto clarinet per HL catalog) + conductor score + EEi online audio',
   Grade_level='Second-year band',
   Notes=f'List from MakeMusic catalog ({MM}essential-elements-for-band-book-2-775/interactive); numbers 38 and 96 have no MakeMusic track, so 184 of the 186 numbers are named here (titles for 38 and 96 not seen). Highest number 186. ' + NOPACE_EE),
 E(ISBN_or_edition='Hal Leonard Essential Technique for Band Book 3 (Book 3 of the Essential Elements band system). Conductor score HL 00870334, ISBN 9798350136630',
   Title='Essential Technique for Band Book 3 (Essential Elements Band Book 3, all instrument parts)', Table_of_contents=toc_num(et3),
   Number_of_lessons='195 numbered exercises (1-195), key-centred units with scales, etudes and chorales; scale studies #182-195',
   Lessons_per_week='Not stated by publisher', Number_of_weeks='Not stated by publisher', Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
   Page_count='48 (student book, retailer listing for electric bass part HL00870350); conductor score 304 (Hal Leonard)',
   Problems_or_exercises='195 numbered exercises', Components='Student instrument books + conductor score + EEi online audio', Grade_level='Intermediate to advanced band (year 3)',
   Notes=f'List from MakeMusic catalog ({MM}essential-technique-book-3-for-band-6009/interactive), no gaps 1-195. Hal Leonard calls it "Book 3 of the Essential Elements beginning band system" (https://www.halleonard.com/ee/band/book3.jsp). ' + NOPACE_EE),
 E(ISBN_or_edition='FJH Music Measures of Success Band Book 1 (BB208 series; Teacher\'s Manual BB208TM, ISBN 9781569398029)',
   Title='Measures of Success Band Book 1 (all instrument parts)', Table_of_contents=toc_opus(mos1),
   Number_of_lessons='6 chapters (Opus 1-6) with ' + ' / '.join(str(v) for v in c1.values()) + f' numbered exercises = {sum(c1.values())}',
   Lessons_per_week='Not stated by publisher', Number_of_weeks='Not stated by publisher', Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
   Page_count='Teacher\'s Manual 364 pp (retailer); student book page count not confirmed',
   Problems_or_exercises=f'{sum(c1.values())} numbered exercises (n.1 to n.max per Opus) plus 4.0 and lettered percussion extras; 6 full-page assessments; 15 full-band pieces (publisher)',
   Components='Student books per instrument, Teacher\'s Manual, piano accompaniment book, play-along audio',
   Grade_level='Beginning band (year 1)',
   Notes=f'Counts from MakeMusic catalog ({MM}measures-of-success-27505/interactive): Opus maxima ' + ', '.join(f'{k}:{v}' for k,v in c1.items()) + ', no gaps. Six Opus chapters each followed by a full-page assessment (Musician\'s Friend / FJH descriptions). ' + NOPACE_MOS),
 E(ISBN_or_edition='FJH Music Measures of Success Band Book 2 (BB210 series; Teacher\'s Manual BB210TM)',
   Title='Measures of Success Band Book 2 (all instrument parts)', Table_of_contents='Prelude (5): 1-5 | ' + toc_opus(mos2),
   Number_of_lessons='Prelude (5 items) + 6 chapters (Opus 1-6) with ' + ' / '.join(str(v) for v in c2.values()) + f' numbered exercises = {sum(c2.values())} (+5 prelude = {sum(c2.values())+5})',
   Lessons_per_week='Not stated by publisher', Number_of_weeks='Not stated by publisher', Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
   Page_count='Not confirmed', Problems_or_exercises=f'{sum(c2.values())} numbered Opus exercises + 5 Prelude exercises; percussion-only extras',
   Components='Student books per instrument, Teacher\'s Manual, play-along audio', Grade_level='Second-year band',
   Notes=f'Counts from MakeMusic catalog ({MM}measures-of-success-book-2-6046/interactive), no gaps. Publisher text mentions a Recapitulation review chapter; MakeMusic labels the opening section "Prelude". ' + NOPACE_MOS),
 E(ISBN_or_edition='FJH Music Measures of Success for String Orchestra Book 1 (SB307 series, e.g. violin SB307VN)',
   Title='Measures of Success for String Orchestra Book 1 (violin, viola, cello, bass)', Table_of_contents=toc_opus(opus_list('fjh_sb307.list.txt', r'^(\d+)\.(\d+)\s+(.*)')),
   Number_of_lessons='4 chapters (Opus 1-4) with 31 / 44 / 48 / 50 numbered exercises = 173',
   Lessons_per_week='Not stated by publisher', Number_of_weeks='Not stated by publisher', Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
   Page_count='Not confirmed', Problems_or_exercises='173 numbered exercises + per-Opus Interpretation Station / Simon Sez items', Components='Violin, viola, cello, bass books; Teacher\'s Manual; online audio and videos', Grade_level='Beginning strings (year 1)',
   Notes='Counts from the publisher\'s own audio track list (FJH Measures of Success Mobile Player, String Orchestra Book 1), no gaps. ' + NOPACE_MOS),
 E(ISBN_or_edition='FJH Music Measures of Success for String Orchestra Book 2',
   Title='Measures of Success for String Orchestra Book 2 (violin, viola, cello, bass)', Table_of_contents='Prelude: Harmonics (5) | ' + toc_opus(moss2),
   Number_of_lessons='Prelude (5) + 4 chapters (Opus 1-4) with ' + ' / '.join(str(v) for v in cs2.values()) + f' numbered exercises = {sum(cs2.values())}',
   Lessons_per_week='Not stated by publisher', Number_of_weeks='Not stated by publisher', Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
   Page_count='Not confirmed', Problems_or_exercises=f'{sum(cs2.values())} numbered Opus exercises + 5 Prelude (harmonics) exercises', Components='Violin, viola, cello, bass books; Teacher\'s Manual; online audio', Grade_level='Second-year strings',
   Notes=f'Counts from MakeMusic catalog ({MM}measures-of-success-for-string-orchestra-book-2-14118/interactive), no gaps. ' + NOPACE_MOS),
]
tr = list(csv.DictReader(open('../../tracker.csv', encoding='utf-8')))
recs = []
def pick(prog, rowmap):
    for t in tr:
        if t['program_slug'] != prog: continue
        s = t['record_slug']
        for key, title in rowmap:
            if s.startswith(key):
                recs.append(dict(subject=t['subject'], program_slug=prog, record_slug=s, our_status='partial', row_title=title,
                                 notes='exercise count found (shared by all instrument parts); publisher pace not public'))
                break
        else: raise SystemExit('unmapped ' + s)
pick('essential-elements-for-band', [('essential-elements-band-1-', rows[0]['Title']), ('essential-elements-band-2-', rows[1]['Title']), ('essential-elements-band-3-', rows[2]['Title'])])
pick('measures-of-success', [('measures-of-success-strings-1-', rows[5]['Title']), ('measures-of-success-strings-2-', rows[6]['Title']), ('measures-of-success-1-', rows[3]['Title']), ('measures-of-success-2-', rows[4]['Title'])])
json.dump(dict(batch='b001', date='2026-12-09', rows=rows, records=recs), open('batch.json', 'w'), ensure_ascii=False, indent=1)
print(len(rows), 'rows', len(recs), 'records'); print(c1, c2, cs2)
for r in rows: print(r['Title'], '|', r['Number_of_lessons'], '| toc chars', len(r['Table_of_contents']))
