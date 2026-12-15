# Curriculum TOC pipeline — how one batch is done (resumable)

Working dir: `/workspace/curriculum-toc/` on the bot's box. Mirror on GitHub: `cmstreh/poker-solves`, folder `curriculum/`.

## Files
| File | Role | Edit? |
|---|---|---|
| `UNRESOLVED_RECORDS.md` | The source list (10,981 records, 2,526 program headings). | Never |
| `master_unresolved_toc_findings.csv` | The user's master findings (header + 239 rows; 33 rows have 12 or 14–20 columns). | Never |
| `new_toc_rows.csv` | The 165 rows researched before the list arrived. | Never |
| `findings_all.csv` | **All findings going forward.** Seeded with the 165 rows of `new_toc_rows.csv`; batches only append. 13 columns. | Append only, via `apply_batch.py` |
| `tracker.csv` | One row per record: `subject, program_slug, record_slug, status_in_list, question, source_hint, our_status, findings_row_ref, date, notes`. Source of truth for progress. | Only via `apply_batch.py` |
| `queue.csv` | Programs still holding `todo` records, in research order. Rebuilt after every batch. | Regenerate |
| `batches/bNNN/` | One folder per batch: `make_batch.py` (builds `batch.json`), `batch.json` (rows and record updates), `src/` (saved pages and lists used as evidence). | Write once |
| `backups/bNNN-<time>/` | Copies of `findings_all.csv` and `tracker.csv` taken right before each batch was applied. | Automatic |
| `pipeline/*.py` | `parse_records.py` → `records.json`; `match_coverage.py` → coverage lists; `build_tracker.py` (run once); `build_queue.py`; `apply_batch.py`. | Code |

`our_status` values: `todo`, `resolved` (every part of the record's question is answered from a public source), `partial` (some parts answered, the rest marked as having no public source), `no_public_source` (nothing found; notes say what was tried), `already_covered` (an existing master or new row already answers the question).

Records are keyed by **(subject, program_slug, record_slug)**. 23 program slugs appear under more than one subject heading, which accounts for 35 extra headings (2,526 headings, 2,491 distinct slugs). Examples are `build-your-library` and `sonlight`. 3 record slugs appear twice (`evan-moor-read-understand-science-1-2`, `-2-3` and `-4-6`), once under `la` and once under `science`, so a slug alone is not unique.

## Doing one batch
1. **Pick the programs.** `python3 pipeline/build_queue.py`, then take programs from the top of `queue.csv` in rank order. Stop once the batch reaches **8 or more research units** or **80 or more records** (minimum 1 program). A *research unit* is one distinct book: a record slug with the instrument or part words removed. Instrument parts of a unison band or strings method (Essential Elements, Measures of Success, Accent on Achievement, Tradition of Excellence and so on) share one answer. **Check that before you copy an answer across parts.** Some series have different content for each instrument, such as Rubank, which the queue undercounts. Treat those as one unit per instrument.
2. **Read the questions.** For each record, read its `question` and `source_hint` in `tracker.csv`. Read the full line in `UNRESOLVED_RECORDS.md` too: 532 records say "(+N more questions)", and 256 cut the text off with "…". Write down the exact things asked, such as exercise count, pace, chapters, sittings per unit or pages per unit.
3. **Research with public sources only.** Order of preference:
   - the publisher's product page, sample PDF, scope and sequence or pacing guide;
   - the publisher's own audio or video track lists (FJH's MP3 player pages, for example);
   - the MakeMusic / SmartMusic catalog (`search.makemusic.com/p/<slug>/interactive`), which lists every exercise of most band and strings methods;
   - retailer pages with tables of contents (Hal Leonard, Sheet Music Plus, Christianbook, Rainbow Resource, Stanton's, Forsyths);
   - Internet Archive catalog records and full-text search;
   - library catalog contents notes (WorldCat / LOC);
   - Cathy Duffy reviews and district pacing guides.

   Use WebSearch/WebFetch first. If a fetch fails, try `curl -A "Mozilla/5.0"`. Save every page you rely on under `batches/bNNN/src/`. If a site returns 403 or 429 or shows a bot check, don't keep retrying it. Record it in Notes as tried.
4. **Write `batches/bNNN/make_batch.py`.** It must produce `batch.json` with:
   - `rows`: one 13-column findings row per research unit, with a unique `Title`. Put every source URL in `Notes`. Mark anything you computed as **derived** (for example, "derived: sum of Opus maxima"). Record conflicts between sources, with both values. Never invent a number: write "Not stated by publisher" or "Not confirmed" instead.
   - `records`: one entry per tracker record, with `our_status`, the `row_title` it points to, and short notes. Use `no_public_source` with "Tried: …" when nothing was found. In that case `row_title` may be empty.
5. **Apply it.** `python3 pipeline/apply_batch.py batches/bNNN/batch.json`. The script:
   - backs up both files;
   - appends the rows (minimal quoting, cells collapsed to one line);
   - updates the tracker (it refuses records that aren't `todo` or `partial`, or that are unknown);
   - validates the result: header unchanged, every row exactly 13 columns, no duplicate titles (case-insensitive), no line breaks inside cells, physical lines equal CSV rows, the earlier part of `findings_all.csv` unchanged byte for byte (sha256), and the tracker row count unchanged.

   If any check fails, it **rolls back** both files from the backup.
6. **Rebuild the queue.** `python3 pipeline/build_queue.py`.
7. **Commit to GitHub.** Commit `tracker.csv`, `queue.csv`, `findings_all.csv` and `BATCH_PROCESS.md` (plus `pipeline/` if it changed) to `curriculum/` on `main`, using the box's `gh` login. For each file, `gh api repos/cmstreh/poker-solves/contents/curriculum/<file>` gets the `sha` if the file exists. Then `gh api -X PUT ... -f message=... -f content=<base64> -f branch=main [-f sha=...]`. Use a commit message like `curriculum: batch bNNN — <programs> (<n> records: x resolved, y partial, z no_public_source)`. Never touch paths outside `curriculum/`.

## Resuming from a fresh session
`tracker.csv` and `queue.csv` hold all the state. Look at the highest `batches/bNNN` folder, then run `build_queue.py` and start the next batch at step 1. If the box was replaced, download `curriculum/tracker.csv`, `findings_all.csv` and `BATCH_PROCESS.md` from GitHub, put `UNRESOLVED_RECORDS.md` back, and rerun `pipeline/parse_records.py`. **Do not** rerun `build_tracker.py --force`, because that would erase progress.

## Second pass (later)
`partial` records stay out of the queue. Once the `todo` queue is empty, go back to the `partial` and `no_public_source` records, such as paces that only appear in teacher's manuals, using any new sources. Also check `pipeline/coverage_uncertain.csv` and `uncertain_extra.csv` by hand: 79 records might match existing master or new rows but were **not** marked automatically.

## Batch log
| Batch | Date (MST) | Programs | Records | Result | Rows added | Effort |
|---|---|---|---|---|---|---|
| b001 | 2026-12-09 | essential-elements-for-band (49), measures-of-success (42) | 91 | 91 partial: exercise counts and full exercise lists found for 7 books; publisher pace not public | 7 | about 4 min of research and about 12 tool calls, after about 20 tool calls of pipeline setup |
| b002 | 2026-12-09 | rubank (33; one research unit per instrument book) | 33 | 5 partial (lesson lists/counts for Elementary Clarinet 38 lessons, Elementary Flute 39 + 2 exam lessons, Intermediate Clarinet 42 lessons, Advanced Clarinet Vol. 1 and 2 contents counts, from the Conservatorio de Avila library catalog and a public 1934 IA scan); 28 no_public_source (page count/ISBN/editor recorded; IA scans lending-only, Hal Leonard sample viewer not readable, groove3 403); no publisher pace for any book | 33 | about 35 min of research and about 45 tool calls |
| b003 | 2026-12-09 | accent-on-achievement (57; one research unit per book, 3 units) | 57 | 38 partial (Books 1 and 2: numbered-line lists from the MakeMusic catalog, highest line 134 and 111; pace not public); 19 no_public_source (Book 3: not in MakeMusic, no exercise count; clarinet page count/ISBN recorded) | 3 | about 25 tool calls |
| b004 | 2026-12-10 | tradition-of-excellence (48; 3 units, Books 1-3), all-for-strings (20; 5 units, Books 1-3 and Theory Workbooks 1-2) | 68 | 56 partial (TOE Books 1-3: full numbered-line lists 1-140, 1-155, 1-122 from Kjos per-instrument track lists, confirmed by the MakeMusic catalog; Book 3 per-part lettered sub-lines in tracker notes; AFS Theory Workbooks 1-2: numbered exercises keyed to method-book pages, 32 pp.); 12 no_public_source (AFS Books 1-3: no public exercise total, only lower bounds 116/108/96 from Kjos one-page samples; IA scans lending-only); no publisher pace for any book | 8 | about 30 min of research and about 45 tool calls |
| b005 | 2026-12-14 | strictly-strings (12; 3 units, Books 1-3), standard-of-excellence (52; 3 units, Books 1-3) | 64 | 12 resolved (Strictly Strings Books 1-3: contents pages from Alfred sample PDFs; Books 1-2 are organized by page with no numbered lessons, Book 3 by nine four-page key-signature units; 40 pp. per part); 52 partial (Standard of Excellence Books 1-3: numbered exercise lists from the MakeMusic catalog and Kjos track lists, highest numbers 155/118/134; per-part page counts and ISBN-10 from Kjos and Brook Mays; Book 1 oboe/horn/tuba/percussion parts have extra part-only lines; no publisher pace) | 6 | sources gathered in an earlier interrupted run; this run about 20 tool calls |
| b006 | 2026-12-14 | jump-right-in (27; 9 units: General Music K-4 Teacher's Editions, Instrumental Book 1 3rd ed., Recorder, Strings Books 1-2) | 27 | 19 partial (General Music K-4: song counts derived from GIA CD track lists, 128/166/141/144/137 tracks, TE pages 320/392/320/328/324, lesson-plan count not public; Instrumental Book 1 3rd ed.: 42 songs + 30 enrichment songs, 64 pp. (percussion 68), TG 726 pp.; Recorder: 42 songs, 64 pp., TE 436 pp.); 8 no_public_source (Strings Books 1-2: 48 pp. per part, TG 528 vs "522-page" conflict, no song/exercise count); no publisher pace | 9 | about 18 tool calls |
| b007 | 2026-12-14 | modern-band-method (5; 5 units, one per instrument book, since topics, pages and song lists differ), sound-artistry-intermediate-method (13; 2 units: 12 wind books sharing one numbered skeleton, plus Sound Percussion), essential-string-method (12; 12 units, one per instrument book, since piece lists differ) | 30 | 3 resolved (Essential String Method Violin Books 1-3: stage contents from The Soundpost, 6/6/8 stages, plus Boosey piece lists 26/31/30; no pace public); 27 partial (Modern Band Method Book 1 guitar/bass/drums/keyboard/ukulele: contents pages from Hal Leonard Closer Look, 12 sections, 56-72 pp., full-band songs derived, numbered-exercise count and pace not public; Sound Artistry winds: 171 numbered exercises from the MakeMusic catalog, 48 pp., lessons at least 17 but total not public; Sound Percussion: full Teacher's Book contents with 7 sections and levels from the Alfred sample, exercise counts per section not public; Essential String Method viola 1/2/4, cello 1-4, double bass 1-2: Boosey piece lists and page counts, stage structure not public; page-count conflicts recorded for violin 1 and cello 1) | 19 | about 25 min of research and about 50 tool calls |
| b008 | 2026-12-14 | play-today (8; 8 units, one per instrument/level book, since lessons and songs differ), essential-elements-for-strings (19; 5 units: Books 1-2, Essential Technique Book 3, Advanced Technique Book 4, Original Series Book 1; parts share one numbered list) | 27 | 8 resolved (Play Today bass/dobro/drums/guitar 1-2/piano 1-2/ukulele: contents pages from Hal Leonard Closer Look, 10/11/14/12/9/11/10/10 lessons, 32-48 pp., self-paced "learn at your own pace", no schedule); 12 partial (EE for Strings Books 1-2 and Essential Technique Book 3: MakeMusic numbered lists, highest numbers 193/210/230, 48 pp. per part, TM 272/304/336 pp.; Book 1 SCM 195 vs 193 conflict recorded; no publisher pace or unit plan); 7 no_public_source (Advanced Technique Book 4: 4 sections, 48 pp., exercise total not public, lower bound 195; Original Series Book 1: 48 pp., lower bound 186) | 13 | about 20 min of research and about 40 tool calls |
