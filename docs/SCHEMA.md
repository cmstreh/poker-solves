# Flop file schema (`<board>.json.gz`)

One gzipped JSON object per flop. **Units: chips, 1 bb = 10 chips.** Player 0 = out of position
(first to act), player 1 = in position. For `btn_bb_srp`, 0 = Big Blind and 1 = Button.

| key | meaning |
|---|---|
| `board` | the flop as solved, e.g. `"Td9d6h"` (GTOpen card text, suits c d h s) |
| `spot` | the GTOpen `/api/spot` request without the ranges: pot, stack, rake, sizes per street |
| `meta` | `spot_name`, `ranges_hash` (first 16 hex chars of sha256 of the two range strings), `gtopen_sha`, `units`, `positions`, `off_map_share` |
| `solve` | `iterations`, `exploit_pct` (% of pot), `solver_secs`, `wall_secs`, `why_secs`, `why_skipped`, `peak_rss_mb`, `tree` (GTOpen's build info) |
| `combos[p]` | player p's combos in GTOpen's order, e.g. `"AhKd"`. Every per-hand array below is aligned to it |
| `weight[p]` | each combo's starting range weight |
| `groups[p]` | each combo's hand class on the flop (see below) |
| `nodes` | every flop decision node, in breadth-first order |
| `turn_starts` | every flop line that reaches the turn card |

## `nodes[i]`

| key | meaning |
|---|---|
| `line` | action indices from the root, e.g. `[0, 3]` = first action at the root, then the 4th action at the next node |
| `player` | who acts (0/1) |
| `pot`, `put` | pot before acting and what each player has put in this hand, chips (GTOpen's own fields) |
| `actions` | `[{label, kind, amount}]`, kind is `check`, `bet`, `call`, `raise`, `fold`, `allin`... amount in chips |
| `share` | how often the acting range takes each action (reach-weighted) |
| `reach[h]` | the hand's reach at this node (range weight x the player's own strategy on the way here); 0 = never here |
| `strategy[h]` | solver frequency per action, `null` when reach is 0 |
| `ev[h]` | GTOpen's node EV per action (pot-share convention). **Not for grading**: for an action a hand never takes, the play after it was never trained for that hand, so this is biased low |
| `br[h]` | **the grading number**: each action's EV when the hand plays its best reply afterwards against the opponent's solved strategy (GTOpen `/api/exploit`). Same convention as `ev`, so only differences between actions mean anything: `br[h][a] - br[h][b]` is what a over b is worth for that hand. `null` for an action whose `share` < `off_map_share` (1%): the opponent never learned to play against it, so no per-hand value is trustworthy ("off the map") |
| `why` | `{ "<target action index>": {base, aside, base_solved, target_solved, base_ev[h], target_ev[h], gain[h], parts[h], who[h]} }`: GTOpen's WHY split of a bet/raise against the check/call at this node. `gain[h]` = target minus base with best replies after both (matches `br` differences up to solve noise). `base_ev[h]` / `target_ev[h]` = each of the two actions' best-reply EV on its own (from the patch in `patches/`), `gain = target_ev - base_ev`; they leave out the `put` offset that `ev`/`br` include, so expect `br[h][a] - put[player] ≈ base_ev[h]` (the collector reports the largest gap). `parts[h]` = 8 numbers in the order `value, denial, bluff, draw, lost, pays, bloat, raised`, summing to `gain`. `who[h][part]` = `[[group, chips], ...]` the opponent hand classes behind each part (entries under 0.05 chips dropped). Missing for off-the-map actions, and when the per-flop WHY time budget ran out (`solve.why_skipped` counts those) |

WHY only exists for a bet or raise compared with a check or a call (GTOpen's rule). It is run for every bet/raise the
range plays >= 1% against the check/call at that node (so facing a bet: base = call, target = each such raise).
When it can't run, `why_note` on the node says why. For fold vs call use `br` (it has every action, fold
included) or the fold entry of `ev`: a fold has no later play, so its `ev` is exact.

## `turn_starts[i]`

`line` (as above, ending where the turn card comes), `pot`, `put`, `reach[p][h]`: each player's reach
into the turn by combo (includes the starting range weight). To solve the turn on its own, use
`reach` as the range weights, the pot as `pot`, and the stack as `effective_stack - (max(put) - starting_pot / 2)`: `put` includes each
player's half of the starting pot (check-check: `put` = [27.5, 27.5], `pot` = 55).

## Hand classes (`groups`)

0 sets, two pair, straights and flushes; 1 top pair or overpair; 2 second pair; 3 weaker pairs;
4 straight draws (open-ended or gutshot, 4 to a straight); 5 flush draws (4 to a flush); 6 nothing.

## Off-grid result (`offgrid.yml`, artifact `offgrid-<id>`, file `result.json`)

`{job, ok, error?, solve: {iterations, exploit_pct, solver_secs, wall_secs, tree}, spot, node}`, where `node`
has the fields of a flop-file node (`line`, `player`, `pot`, `put`, `actions`, `share`, `reach`, `strategy`,
`ev`, `br`, `why`) plus `combos` (the acting player's combos, aligned to every per-hand array),
`hero_action` (index of the action matched to the job's last step) and `hero_amount_asked`. `line` here
is the action indices in the re-solved tree. WHY is run only for the hero's action (vs check/call) and
uses no hand groups. An off-the-map hero action (< 1% of the range) has `br` null and a `why_note`.

## Library folder (`collect.py` output)

`<dest>/<board>.json.gz` per flop and `<dest>/index.json`: `{spot, grid, ranges_hash: [..], gtopen_sha: [..],
units, schema, flops: [{board, file, weight, iso_weight, weight_184, exploit_pct, iterations, wall_secs,
why_secs, why_skipped, peak_rss_mb, ok}]}`. `weight` = `iso_weight` = how many of the 22,100 raw flops the
board stands for (use it to deal flops in proportion); `weight_184` = its multiplicity in GTOpen's 184-flop
subset. `ok` = passed collect.py's checks.
