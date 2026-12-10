import json, re, html, csv
from collections import Counter
S = 'src/'
def items(f):
    t = open(S + f, encoding='utf-8', errors='ignore').read()
    return [html.unescape(re.sub('<[^>]+>', '', x)).strip() for x in re.findall(r'<li[^>]*>(.*?)</li>', t)]
def lines(f):
    its = [i for i in items(f) if re.match(r'^\d+', i)]
    base = [i for i in its if 'Optional' not in i]
    opt = [i for i in its if 'Optional' in i]
    return base, opt
b1, o1 = lines('aoa1.html'); b2, o2 = lines('aoa2.html')
def nums(b): return sorted({int(re.match(r'\d+', i).group()) for i in b})
n1, n2 = nums(b1), nums(b2)
gap1 = [n for n in range(1, n1[-1] + 1) if n not in n1]; gap2 = [n for n in range(1, n2[-1] + 1) if n not in n2]
toc1 = '; '.join(b1); toc2 = '; '.join(b2)
MM1 = 'https://search.makemusic.com/p/accent-on-achievement-book-1-12697/interactive'
MM2 = 'https://search.makemusic.com/p/accent-on-achievement-book-2-12698/interactive'
ALF = 'https://www.alfred.com/pages/accent-on-achievement'
NOPACE = ('Pace: no public source (Lessons per week, weeks, minutes and days per lesson not stated by Alfred). Tried: Alfred series page ' + ALF +
          ', Alfred product pages (alfred.com product pages fetched via WebFetch; curl gets a bot-check stub), retailer pages (Sweetwater, Sheet Music Plus, Music & Arts, Brook Mays), '
          'Internet Archive scans (accentonachievem00orei, accentonachievem0000orei, accentonachievem0000john, accentonachievem0001john: lending-only, full text empty). '
          'A pace would be in the Teacher\'s Resource Kit / conductor score, not readable online.')
E_ = lambda **k: {h: k.get(h, '') for h in ['ISBN_or_edition','Title','Table_of_contents','Number_of_lessons','Lessons_per_week','Number_of_weeks','Minutes_per_lesson','Days_per_lesson','Page_count','Problems_or_exercises','Components','Grade_level','Notes']}
NS = 'Not stated by publisher'
rows = [
 E_(ISBN_or_edition='Alfred Music, Accent on Achievement Book 1 (John O\'Reilly and Mark Williams). Example part ISBNs: B-flat Clarinet 00-17084 ISBN 978-0-7390-0485-2; E-flat Alto Sax 00-17087 ISBN 978-0-7390-0508-8; Horn in F ISBN 978-0-7390-0512-5 (Google Books)',
    Title='Accent on Achievement Book 1 (all instrument parts)', Table_of_contents=toc1,
    Number_of_lessons=f'Not stated as lessons. MakeMusic catalog lists numbered lines 1-{n1[-1]} ({len(n1)} distinct line numbers; {len(b1)} base entries because duets are split a/b; derived by counting). Catalog has no entries for line numbers {", ".join(map(str,gap1))}.',
    Lessons_per_week=NS, Number_of_weeks=NS, Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
    Page_count='48 (B-flat Clarinet and E-flat Alto Sax, Alfred listings); 64 (Horn in F, Google Books listing); other parts not checked',
    Problems_or_exercises=f'Highest numbered line in MakeMusic catalog: {n1[-1]}; {len(n1)} distinct numbers listed (derived). Catalog also carries {len(o1)} "Optional" alternate-part entries (not counted). Alfred text: 6 full-band arrangements in Book 1 (11 across Books 1-2); rhythm and rest exercises, chorales, scale exercises. CD audio covers lines 1-42 (Music Junction AU listing).',
    Components='Student books per instrument (19 Alfred part numbers 00-17081 to 00-17100 listed on MakeMusic), conductor score, piano accompaniment, Accent on Interactivity software / MakeMusic, Teacher\'s Resource Kit, Achievement System, Accent on Ensembles',
    Grade_level='Beginning band; Alfred: grades 5-8 national standards',
    Notes=f'Sources: {MM1} (line list, saved src/aoa1.html); {ALF}; https://www.alfred.com/products/accent-on-achievement-book-1-00-17084 ; https://www.alfred.com/accent-on-achievement-book-1/p/00-17087/ ; https://books.google.com/books/about/Accent_on_Achievement_Bk_1.html?id=KZ_z-QIkdSsC ; https://www.musicjunction.com.au/products/accent-on-achievement-book-1 . One list is used for every instrument part: MakeMusic shows a single Book 1 entry linked to all part numbers; not verified line by line against percussion/mallet books. Gaps in line numbers may be unlisted lines; the book\'s own total is not confirmed. ' + NOPACE),
 E_(ISBN_or_edition='Alfred Music, Accent on Achievement Book 2 (John O\'Reilly and Mark Williams). Example part: B-flat Clarinet 00-18258 ISBN 978-0-7390-0461-6; Internet Archive record of the 1998 clarinet book 2 gives ISBN 9780739004616',
    Title='Accent on Achievement Book 2 (all instrument parts)', Table_of_contents=toc2,
    Number_of_lessons=f'Not stated as lessons. MakeMusic catalog lists numbered lines 1-{n2[-1]} ({len(n2)} distinct line numbers; {len(b2)} base entries because duets are split a/b; derived by counting). Catalog has no entries for line numbers {", ".join(map(str,gap2))}.',
    Lessons_per_week=NS, Number_of_weeks=NS, Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
    Page_count='48 (B-flat Clarinet, Alfred listing); other parts not checked',
    Problems_or_exercises=f'Highest numbered line in MakeMusic catalog: {n2[-1]}; {len(n2)} distinct numbers listed (derived). Alfred text: 6 full-band arrangements in Book 2, 26 classical composers and 41 folk songs, duets, chorales, rhythm and theory exercises, scales, "Accent on Review" sections. CD audio covers lines 1-53 (Music Junction AU listing).',
    Components='Student books per instrument (19 Alfred part numbers 00-18255 to 00-18272 listed on MakeMusic), conductor score, piano accompaniment, MakeMusic, Teacher\'s Resource Kit, Achievement System',
    Grade_level='Beginning to early intermediate band; Alfred: grades 5-8 national standards',
    Notes=f'Sources: {MM2} (line list, saved src/aoa2.html); {ALF}; https://www.alfred.com/products/accent-on-achievement-book-2-00-18258 ; https://archive.org/metadata/accentonachievem0000orei . One list is used for every instrument part (single MakeMusic Book 2 entry linked to all part numbers); not verified line by line for percussion/mallet books. ' + NOPACE),
 E_(ISBN_or_edition='Alfred Music, Accent on Achievement Book 3, "The Keys to Success" (John O\'Reilly and Mark Williams). Example part: B-flat Clarinet 00-18056 ISBN 978-0-7390-0625-2; conductor score 00-18072',
    Title='Accent on Achievement Book 3 (all instrument parts)',
    Table_of_contents='Not confirmed as a numbered list (not in the MakeMusic catalog). Alfred describes it as organized by key signature: technical and rhythmic studies and chorales in all 12 major and 12 minor keys; major, harmonic minor, chromatic and melodic minor scales in all 12 keys; lip slur exercises for brass; asymmetrical and changing-meter rhythm studies; 12 chorales.',
    Number_of_lessons='Not confirmed (no public source states a numbered exercise count)', Lessons_per_week=NS, Number_of_weeks=NS, Minutes_per_lesson='Not stated', Days_per_lesson='Not stated',
    Page_count='40 (B-flat Clarinet, Alfred and SM Hanson listings); other parts not checked',
    Problems_or_exercises='Not confirmed. Publisher: 12 chorales; scales in all 12 keys.',
    Components='Student books per instrument, conductor score (00-18072), Teacher\'s Resource Kit',
    Grade_level='Intermediate (Alfred); grades 5-8 national standards',
    Notes=f'Sources: {ALF}; https://www.alfred.com/products/accent-on-achievement-book-3-00-18056 ; https://www.smhansonmusic.com/shop/c/p/Accent-on-Achievement---Book-3---Bb-clarinet-x68175473.htm . Book 3 is not in the MakeMusic catalog (series pages say Books 1 and 2 are in SmartMusic; guessed URL search.makemusic.com/p/accent-on-achievement-book-3-12699 returned the empty app shell). ' + NOPACE),
]
records = []
for r in csv.DictReader(open('../../tracker.csv', encoding='utf-8')):
    if r['program_slug'] != 'accent-on-achievement' or r['our_status'] != 'todo': continue
    bk = re.search(r'book-(\d)', r['record_slug']).group(1)
    title = {'1': rows[0], '2': rows[1], '3': rows[2]}[bk]['Title']
    if bk in '12':
        st = 'partial'; note = f'Numbered-line list for Book {bk} found in MakeMusic catalog (see row); pace not stated by publisher. List is shared across parts; not verified for this part.'
    else:
        st = 'no_public_source'; note = 'No numbered exercise count or pace found publicly for Book 3 (not in MakeMusic; IA scans lending-only). Page count/ISBN for clarinet part recorded in row.'
    records.append(dict(subject=r['subject'], program_slug=r['program_slug'], record_slug=r['record_slug'], our_status=st, row_title=title, notes=note))
json.dump({'batch': 'b003', 'date': '2026-12-09', 'rows': rows, 'records': records}, open('batch.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(rows), len(records), Counter(r['our_status'] for r in records), len(b1), len(b2), n1[-1], n2[-1], len(n1), len(n2))
