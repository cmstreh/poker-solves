# poker-solves

Batch-solves heads-up no-limit hold'em postflop spots for study, using
[GTOpen](https://github.com/MatthewPDingle/GTOpen) (Apache-2.0, by Matthew Dingle) on GitHub Actions runners.

This repository holds only the batch scripts and the workflow. GTOpen is fetched at a pinned commit and
built in the workflow. `patches/` holds one small change applied before the build: GTOpen's WHY view also
reports the best-reply EV of the two actions it compares (`base_ev`, `target_ev`), not just their difference.

- `spots/`: the spot setups (pot, stacks, rake, bet sizes per street).
- `ranges/`: the two players' starting ranges for each spot.
- `scripts/flops.py`: GTOpen's strategically-distinct flops and its weighted subsets (ported to Python).
- `scripts/solve_flop.py`: solves each flop with GTOpen's HTTP server and writes one compact JSON per flop.
- `.github/workflows/solve.yml`: run it from the Actions tab; the flops are split over up to 20 parallel jobs.
- `docs/SCHEMA.md`: the output format.

Results are uploaded as workflow artifacts.

License: MIT for the scripts here. GTOpen is Apache-2.0; see its repository.
