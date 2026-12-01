# Evaluation: measuring strength and the acceptance rule for nets and search

> Thai version: [th/EVALUATION.md](th/EVALUATION.md)

This document defines how to decide whether a new net or search version is **stronger** than the old one, which is a
mandatory condition for accepting it into the project (hard rule 2 in [`CLAUDE.md`](../CLAUDE.md)). It also collects all
measurements in one place. The provenance of each net is in [`../nets/RECORDS.md`](../nets/RECORDS.md).

**Contents:** [1. Principles](#1-principles) · [2. Tools](#2-tools) · [3. The A/B match procedure](#3-the-ab-match-procedure) ·
[4. Acceptance rule and what to record](#4-acceptance-rule-and-what-to-record) · [5. Ladder](#5-ladder-strength-by-node-limit) ·
[6. Comparison with Stockfish](#6-comparison-with-stockfish-an-external-ruler) · [7. Search A/B results](#7-search-ab-results) ·
[8. Net A/B results](#8-net-ab-results) · [9. Limits to state when reporting](#9-limits-to-state-when-reporting-results)

---

## 1. Principles

- **A lower loss is not evidence of stronger play** (the net may have memorised the data, or the data changed so loss
  cannot be compared across datasets).
- The judge is the **real match result (A/B match)** between the new and the old engine at the same node limit.
- The result must exceed the error bar: **the lower bound of Elo +- must be greater than 0**.
- Report results honestly, including experiments that fail (hard rule 7).

## 2. Tools

| Tool | Note |
|---|---|
| `fastchess` v1.8.3-alpha | Not in the repository. Download `fastchess-windows-x86-64.zip` from [releases](https://github.com/Disservin/fastchess/releases) and put it in `tools/fastchess/` |
| Opening book | Made with `engine/examples/book.rs` (section 3.1) |
| `scripts/ab.ps1` | Runs the whole A/B procedure (section 3.2) |
| `scripts/monitor.py` | Progress page for datagen, training and A/B matches (`python scripts/monitor.py`, then open http://localhost:8765) |
| `engine/examples/bench.rs` | Fixed-node speed benchmark and result fingerprint. A change that only makes the engine faster must print the same moves, scores and node counts as before; only the time may differ |

## 3. The A/B match procedure

### 3.1 Opening book

```bash
cargo run --release -p wyrdmate-engine --example book -- 300 99 data/book.epd
```

This gives 300 balanced random opening positions (seed 99). The same set is used for every match so results can be
compared.

> **Caution: repeated openings.** A node-limited engine replays identically, so if `-rounds` is larger than the number of
> positions in the set (300), games repeat themselves. The Elo stays the same but the error bar becomes narrower than it
> should be. To add games, use a **different** opening set (another seed, with `-Book data\book2.epd`) and pool the
> independent sets. `ab.ps1` warns when `-Rounds` exceeds the set size.

### 3.2 The `scripts/ab.ps1` script

It builds the new and old engines from git refs (binaries are kept in `tools/engines/`), plays them with fastchess, and
prints the result with a `VERDICT` line according to the rule.

```powershell
powershell -File scripts/ab.ps1                                    # uncommitted code against HEAD
powershell -File scripts/ab.ps1 -New HEAD -Old c81e99b             # a new search against an old one
powershell -File scripts/ab.ps1 -Net nets/wyrd-vi.bin -OldNet nets/wyrd-v.bin   # net against net (same engine)
```

| Parameter | Meaning |
|---|---|
| `-Nodes` | Node limit per move for both sides (default 10,000) |
| `-NewNodes` | Node limit for the new side only; used to compare at "equal time" (section 7.2) |
| `-Rounds` | 300 = 600 games (300 openings x 2 games with colours swapped) |
| `-Book` | Opening book (default `data\book.epd`) |
| `-Concurrency`, `-Tag` | Number of simultaneous games, and the name of the result files |
| `-NewHash` | TT size (KiB) for the new side only |

Results are written to `logs/ab-<name>.txt`, `.pgn` and `.meta.json` (the names of the nets that played, read by
`monitor.py`). All are in `.gitignore`.

The fastchess command the script runs (if you want to run it yourself):

```text
fastchess -engine name=new cmd=<engine.exe> option.EvalFile=<net> option.Nodes=10000 nodes=10000
          -engine name=old cmd=<engine.exe> option.EvalFile=<net> option.Nodes=10000 nodes=10000
  -each proto=uci tc=inf -openings file=data/book.epd format=epd order=random
  -rounds 300 -games 2 -repeat -concurrency 4 -maxmoves 120
  -draw movenumber=30 movecount=8 score=10 -resign movecount=4 score=800
```

`-maxmoves 120` adjudicates a draw after 120 moves, `-draw` adjudicates a draw when the score stays near 0 for long
enough, and `-resign` adjudicates a loss when one side is down more than 800 cp for 4 moves in a row. To compare against
the material eval, leave `option.EvalFile` off the `old` side (`-OldNet material`).

### 3.3 Check that the net is read correctly before playing

```bash
cargo run --release -p wyrdmate-engine --example validate -- <net.bin> <data.txt>
```

A correlation of about 0.83 means the engine reads the net the same way as the trainer. If it is unusually low, the
structure or the feature mapping does not match; fix this before playing.

---

## 4. Acceptance rule and what to record

A new net or search version is accepted only if all of the following hold:

1. It has played at least several hundred games against the current version (600 games per node level so far).
2. The lower bound of the Elo is greater than 0.
3. Its provenance is fully recorded: a net in `nets/RECORDS.md`, a search in section 7 of this document.
4. A match row is added to `docs/progress/data.json` and the charts are regenerated
   (`powershell -File scripts/make-progress-svg.ps1`).

**Net:** record in `nets/RECORDS.md` (hard rule 1): the git commit of the tools and the bullet revision, every argument of
`wyrdmate-trainer`, the training data (seed, nodes, number of games, the net that played, number of positions) and the
match result (opponent, number of games, Elo ± error bar).

**data.json:** add a row to `matches` after every match (`net, vs, elo, err, games, accepted, finished, commit`) and add a
series to `loss` when the training run is worth keeping.

When a result passes at one node level but not at another (for example `r7a`: passes at 10k, fails at 50k), add games
with a different opening book before deciding, and the project maintainer decides whether to accept. A result that is not
accepted is still recorded.

---

## 5. Ladder: strength by node limit

A round-robin of 10 node levels of the same engine, 300 games per pair, 13,500 games in total (about 4 minutes), with
1,600 nodes set as 0. Command: `fastchess -tournament roundrobin -rounds 150 -games 2 -repeat -concurrency 12`, with each
level as one engine (`option.Nodes=N nodes=N`). The raw results are `logs/ladder-*.txt` (git-ignored). Chart:
`docs/progress/ladder.svg`.

| `Nodes` | **s11 + wyrd-1-i** (2026-11-21) | +- | s11 + wyrd-1 | +- | s10 + wyrd-vi | +- | Total score (s10) | s9 + wyrd-vi | s6 + wyrd-iv | s1 + wyrd-iv |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 51,200 | **+516** | 23 | +564 | 27 | +547 | 25 | 94.4% | +549 | +515 | +371 |
| 25,600 | **+358** | 22 | +358 | 21 | +380 | 23 | 86.7% | +373 | +325 | +270 |
| 12,800 | **+221** | 17 | +293 | 19 | +283 | 19 | 78.9% | +237 | +241 | +170 |
| 6,400 | **+147** | 17 | +179 | 18 | +175 | 18 | 66.7% | +204 | +159 | +89 |
| 3,200 | **+91** | 17 | +97 | 17 | +105 | 17 | 57.2% | +123 | +58 | +21 |
| 1,600 | **0** | 16 | 0 | 16 | 0 | 17 | 42.2% | 0 | 0 | 0 |
| 800 | **-81** | 18 | -77 | 18 | -70 | 17 | 32.8% | -47 | -89 | -88 |
| 400 | **-171** | 19 | -144 | 20 | -114 | 19 | 27.5% | -161 | -189 | -179 |
| 200 | **-296** | 25 | -273 | 23 | -338 | 29 | 9.4% | -234 | -282 | -269 |
| 100 | **-512** | 32 | -532 | 41 | -490 | 41 | 4.2% | (-845) | -878 | -642 |

The s11 + wyrd-1-i column was measured on 2026-11-21 (engine commit `64ba14a`, the same as the next column; only the net
changed; `logs/ladder-w1i.txt`, 13,500 games, 4 minutes 40 seconds; script `logs/run-ladder-w1i.ps1`). fastchess reports
1,600 nodes = -32.9, so 32.9 is added to every row. **The differences from the wyrd-1 column at the high levels (for
example 12,800 nodes +221 against +293) do not mean wyrd-1-i got worse**, because every column is relative to that net's
own 1,600 nodes, and the 1,600 nodes of a stronger net are stronger too; columns cannot be compared directly (see the
cautions below).
The s11 + wyrd-1 column was measured on 2026-11-21 (commit `64ba14a`, `logs/ladder-w1.txt`, 13,500 games, 4 minutes 31
seconds, script `logs/run-ladder-w1.ps1`). fastchess reports 1,600 nodes = -52.5, so 52.5 is added to every row. The
differences from s10 + wyrd-vi are within the ± in almost every row (except 400 and 200 nodes, which differ by about 30
to 65; those levels have wide +- and were already unusual), so no change in the ladder can be concluded.
The s10 column re-measured the whole table after SEE was added (`logs/ladder-s10.txt`, 13,500 games, 5.2 minutes).
fastchess reported 1,600 nodes = -54.5, so 54.5 is added to every row so that 1,600 = 0.
The s9 column is the original measurement, kept for comparison (s9 and s10 are different searches, so numbers cannot be
compared directly across columns).

**Cautions when reading:**

- Elo is **relative within one group** (that version's 1,600 nodes = 0), not an absolute Elo. **Columns cannot be compared
  for strength directly** (for example, a higher number per node does not mean the 1,600 nodes of s9 are stronger than
  those of s6).
- At low levels (100 to 200 nodes) the score is very low (4 to 9%) and the +- is unreliable. In s9, 100 nodes hit the
  floor at -845.
- The gap between 6,400 and 12,800 nodes, which was only about 33 Elo in s9, disappeared in s10 (a gap of 108), while the
  gap between 200 and 400 nodes is as large as 224, which is unusual and not understood. Low node levels are possibly
  hurt by SEE pruning captures while the search is still very shallow (a hypothesis; not tested).
- Measured at a fixed number of nodes per move, not time. Nodes per second on a board will differ from a PC.

---

## 6. Comparison with Stockfish (an external ruler)

Stockfish is used **only to measure**, not to train or to label data (the net learns from our own self-play).

> **Status:** re-measured on 2026-11-21 with `wyrd-1` and **search s11** (section 6.1 below). The table and text from
> "How it was measured" onward (section 6.2) are the earlier results for `wyrd-iv` and s6, kept for comparison.

### 6.1 Latest result: wyrd-1 + s11 (2026-11-21)

The same method as below, differing in the engine (commit `64ba14a`, `EvalFile=nets/wyrd-1.bin`), and **not the original
command**: the script `logs/run-sf-w1.ps1` was rewritten from the description below. Guessed values: `-concurrency 12`,
opening `data/book.epd`, `-rounds 40 -games 2`. Raw results `logs/sf-gauntlet-w1.txt` (5,040 games), with the same
Stockfish as before (sf_19 `universal`).

| Player | Elo in the group | +- | Score | Games |
|---|---:|---:|---:|---:|
| sf2300 | +245 | 28 | 80.3% | 1,040 |
| w51200 | +237 | 39 | 79.7% | 480 |
| w25600 | +172 | 36 | 72.9% | 480 |
| sf2100 | +132 | 24 | 68.1% | 1,040 |
| w12800 | +121 | 37 | 66.8% | 480 |
| w6400 | +63 | 36 | 59.0% | 480 |
| sf1900 | +61 | 23 | 58.8% | 1,040 |
| w3200 | +6 | 34 | 50.8% | 480 |
| sf1700 | -51 | 24 | 42.6% | 1,040 |
| w1600 | -59 | 37 | 41.6% | 480 |
| w800 | -115 | 36 | 34.1% | 480 |
| w400 | -171 | 38 | 27.2% | 480 |
| sf1500 | -186 | 26 | 25.5% | 1,040 |
| sf1320 | -384 | 37 | 9.9% | 1,040 |

Equivalent `UCI_Elo` (the original method: a straight-line estimate between the scores of the two nearest sf levels):
51,200 about 2290, 25,600 about 2180, 12,800 about 2070, 6,400 about 1900, 3,200 about 1800, 1,600 about 1690, 800 about
1600, 400 about 1520 (the old s6 figure was 1530 at 51,200).

**Limits (state these when citing the figures):**

- A big jump from s6 (51,200 nodes from about 1530 to about 2290), but **it cannot be compared directly**: the net
  (wyrd-iv to wyrd-1), the search (s6 to s11) and possibly the run method guessed above all changed. The figure therefore
  cannot say how much the strength increased or why.
- The sf scale is also wider than before (sf1320 to sf2300 is about 630 apart here, about 550 before), although the same
  Stockfish and time control were used. This may come from a different concurrency or machine load.
- The 51,200-node level, at a score of 79.7%, is close to the ceiling of `sf2300` (the highest level set), so about 2290
  is a rough lower bound. To measure further, `UCI_Elo` above 2300 must be added (not done yet).
- The error of the converted `UCI_Elo` is about ±80 to 100 as before, and it is an estimate, not a standard Elo
  (CCRL/FIDE). The 80 games per pair were not repeated.

### 6.2 Earlier result: wyrd-iv + s6

**How it was measured:** a gauntlet in fastchess: six Stockfish sf_19 players (`UCI_LimitStrength=true`, `UCI_Elo` = 1320,
1500, 1700, 1900, 2100, 2300, `Threads=1`, `Hash=16`, time control `5+0.05`) against 8 Wyrdmate levels (400 to 51,200 nodes
limited by `nodes`), 80 games per pair, 5,040 games in total, taking 56 minutes (raw results `logs/sf-gauntlet-s6.txt`).
Stockfish: `stockfish-windows-x86-64-universal.zip`, SHA256 `3c8bf1f9ea66a09350a40df4f632288285ac206d99f33ab5842c408fc30b48a7`.

| Player | Elo in the group | +- | Score | Games |
|---|---:|---:|---:|---:|
| sf2300 | +358 | 33 | 88.7% | 1,040 |
| sf2100 | +260 | 29 | 81.7% | 1,040 |
| sf1900 | +180 | 26 | 73.8% | 1,040 |
| sf1700 | +118 | 25 | 66.3% | 1,040 |
| w51200 | -14 | 34 | 47.9% | 480 |
| w25600 | -26 | 36 | 46.2% | 480 |
| sf1500 | -39 | 24 | 44.4% | 1,040 |
| w12800 | -52 | 35 | 42.6% | 480 |
| w6400 | -154 | 39 | 29.2% | 480 |
| sf1320 | -188 | 28 | 25.3% | 1,040 |
| w3200 | -198 | 41 | 24.3% | 480 |
| w1600 | -289 | 44 | 15.9% | 480 |
| w800 | -316 | 49 | 14.0% | 480 |
| w400 | -483 | 75 | 5.8% | 480 |

**Converted to the Stockfish scale** (a straight-line estimate between the two nearest `UCI_Elo` values; not computed by
fastchess; compared with s1 from the first measurement):

| `Nodes` | Score s1 | Score s6 | Equivalent `UCI_Elo` s1 | Equivalent `UCI_Elo` s6 |
|---:|---:|---:|---|---|
| 51,200 | 39.3% | 47.9% | ~1415 | ~1530 |
| 25,600 | 36.5% | 46.2% | ~1395 | ~1515 |
| 12,800 | 26.2% | 42.6% | slightly below 1320 | ~1485 |
| 6,400 | 25.5% | 29.2% | below 1320 | ~1360 |
| 3,200 | 19.5% | 24.3% | below 1320 | ~1310 |
| 1,600 and below | <= 19.5% | <= 15.9% | below 1320 | below 1320 |

**Limits of this figure (state these when citing it):**

- The combined error of the converted `UCI_Elo` is about ±80 to 100, and it is an estimate, not a standard Elo
  (CCRL/FIDE).
- `UCI_Elo` was calibrated at a much longer time control than this, and it "deliberately weakens" a strong engine; it is
  not a truly weak engine. The scale is therefore compressed (set 200 apart but measured about 62 to 157 apart). The
  1320 to 1500 range used for the conversion is close to the set values; the further from this range, the less accurate.
- The minimum `UCI_Elo` is 1320, so our levels below that cannot be read.
- Summary (at s6): 51,200 nodes plays at an amateur level on this scale, about Stockfish 1500 to 1550, and raising nodes
  beyond 12,800 still increases strength steadily. The true ceiling is above 51,200 (not measured at higher nodes).

---

## 7. Search A/B results

Search uses the same rule as nets: matches at equal nodes, 600 games per level, against the previous version (`wyrd-iv`
on both sides, except section 7.2, which uses `wyrd-vi`). The lower bound of the Elo must be greater than 0. After a
search change the ladder table has to be re-measured (done for s10); the Stockfish measurement was redone with s11.

### 7.1 Results by version

| Version | What changed | 1,000 nodes | 10,000 nodes | 50,000 nodes | commit |
|---|---|---:|---:|---:|---|
| s2 | repetition detection | not measured | +44 ± 11 | not measured | `01614c8` |
| s3 | killers + history + best move at the root | +16 ± 24 (fails) | +79 ± 25 | +92 ± 24 | `90bbf94` |
| s4 | null-move pruning | 0 ± 2 | +20 ± 19 (lower bound +0.5) | +44 ± 23 | `90bbf94` |
| s5 | late move reductions | +2 ± 3 | +28 ± 13 | +23 ± 14 | `c6b7b3c` |
| s6 | 64 KB transposition table | -1 ± 11 | +52 ± 14 | +125 ± 15 | `cb5e326` |
| s7 | futility pruning | not measured | +25 ± 24 (lower bound +1.2) | +37 ± 21 | `494ac2c` |
| s8 | delta pruning | not measured | +33 ± 24 | +31 ± 23 | `fcc7693` |
| s9 | check extension | not measured | +53 ± 24 | +31 ± 25 | `ae72468` |
| s10 | SEE (uses `wyrd-vi`, see section 7.5) | not measured | +97 ± 24 | +65 ± 24 | `587bb98` |
| s11 | reverse futility pruning (uses `wyrd-vii`, see section 7.6; fails at 50k at equal nodes, passes at equal time) | not measured | +40 ± 23 | +19 ± 23 | `2a02863` |

Games per level: 600, except s5 and s6 (at 10k/50k), which used 2,000 games because the first 600-game set for s5
swung and was close to the threshold (+15 ± 24 at 10k, which fails). At 1,000 nodes the result is near zero from s4
onward (a low node count barely reaches the depth the new technique works at).

**Notes by version:**

- **s2:** before the fix the engine did not recognise repeated moves at all (`cozy-chess` does not check this), so it
  shuffled back and forth when ahead and fastchess adjudicated a threefold-repetition draw. The difference comes mainly
  from avoiding unnecessary draws. It only checks "has occurred once"; it does not detect draws by insufficient
  material. `datagen` does not pass the game history and the web demo passes only a FEN, so repetition is seen only
  inside the search.
- **s3:** ordering the best move at the root alone gave +15 ± 20 (fails on its own), so it was accepted together with
  killers/history as one package. After switching to `sort_by_cached_key` the speed equals s2 (it was about 23% slower
  before). Memory grew by 16 KB (history) plus killers.
- **s4:** R=3 at depth >= 6 was tried and gave the same result as R=2, so R=2 stays. The result at 10k is weak evidence;
  at 50k it is stronger.
- **s5:** two parameter settings were tried (v0: index >= 3 gave +13 ± 13 at 10k; v1, the one used, did better).
  Choosing the value from the same data that decides acceptance makes the result look slightly better than it is.
- **s6:** table size (against 64 KB at 50k, 600 games per size): 16 KB -22 ± 21, 256 KB +8 ± 14, 4 MB +6 ± 14, so
  64 KB gets nearly the full effect. Limits: the table is rebuilt at every `go` (not kept across moves); draw scores from
  repetition depend on the path but are stored in the table (effect not measured); the 16-bit key check allows an
  occasional collision.
- **s7, s8:** the margins (150 per ply, 200) were tried once and not tuned.
- **s9:** not extended at root moves, and the ply cap has not been tuned.

**Speed per node** (`go` at 3,000,000 nodes on 4 positions: start, opening, middlegame, endgame; timed for the whole
process on Windows, so there is noise): s5 about 13% slower than s4; s6 no different from s5; s7 about 12% slower than
s6; s8 about 12% slower than s7 (the difference comes mostly from one middlegame position, probably an effect of node
counting: cheap quiescence nodes are pruned, so the remaining nodes are more expensive on average); s9 no different from
s8.

### 7.2 s9 against s6 at equal time (`wyrd-vi` on both sides)

The engine has no time management, so "equal time" is approximated: measure the real time per move from the games
(1 ms resolution, read from comments in the `.pgn`, 6 games running at once so there is noise), then give s9 fewer nodes
in proportion. Command: `scripts/ab.ps1 -New HEAD -Old f1c9b7c -Net nets/wyrd-vi.bin -OldNet nets/wyrd-vi.bin -Nodes N
-NewNodes M -Concurrency 6` (s6 = commit `f1c9b7c`, s9 = `6418d6c`).

| Setting | Games | Elo of s9 | Time per move s9 / s6 | Result under the rule |
|---|---:|---:|---:|---|
| Equal nodes, 50,000 | 600 | +151 ± 27 | 1.29 (14.3 / 11.1 ms) | pass |
| Equal time: s9 38,850 nodes, s6 50,000 | 600 | **+92 ± 24** | 0.96 (10.7 / 11.2 ms) | pass (lower bound +68) |
| Equal time: s9 7,770 nodes, s6 10,000 | 600 | **+74 ± 26** | 0.90 (1.7 / 1.9 ms) | pass (lower bound +50) |

- At equal nodes s9 is about 29% slower per move than s6, but at equal time s9 still wins clearly, which means the gain of
  s7 to s9 together exceeds their speed cost. This covers the three techniques together; it does not separate which one
  is worth it.
- Limits: the node multiplier was measured at 50,000 and reused at 10,000 (1 ms timing is coarse at that level), and the
  time is on a PC, not on an ESP32.

### 7.3 PVS: tried, not accepted

Tried twice, failing both times: before the TT (against s3) at 1,000 nodes -27 ± 23, at 10,000 -3 ± 22, at 50,000
+34 ± 22; after the TT (against s6) -36 ± 23, -10 ± 22, -1 ± 25. The hypothesis "the TT makes the first move right more
often, so PVS pays off" was not confirmed. A rough measurement on 3 positions (temporary counters, not kept in the code):
the share of nodes that cut off on the first move is 53 to 74% at 1,000 to 10,000 nodes and 57 to 98% at 50,000 nodes,
whereas PVS usually pays off when it is about 85 to 95%. This is a hint from a very small sample, not proof. It will be
reconsidered if move ordering improves further (for example a TT kept across moves, or SEE).

**Third attempt (after s11, `wyrd-vii` on both sides, equal nodes, 600 games):** -28 ± 21 at 10,000 nodes (lower bound
-50) and +3 ± 23 at 50,000 nodes. Fails, and the time per move is no different from s11 (0.999 to 1.014). Even with much
better move ordering after SEE the result is the same as before: PVS makes it worse at low nodes and makes no difference
at 50k, so PVS is not a route that helps this engine at the node levels it uses. (Plain PVS was tried: the first move
with the full window, the other moves with a zero-width window first and a re-search with the full window if the score
falls inside (alpha, beta), applied at PV nodes only.)

### 7.4 Tuning the futility and delta margins: no value is better

Each value was changed one at a time from s9 (`FUT_MARGIN` 150, `DELTA_MARGIN` 200) and played against the original s9
(commit `69d4dcb`) with `wyrd-vi` on both sides at 10,000 equal nodes, 600 games per value. (Comparing at equal nodes is a
screen; it does not account for the slightly different time per node.)

| Value changed | Elo against s9 | Lower bound |
|---|---|---:|
| `FUT_MARGIN` 100 | +5 ± 16 | -10 |
| `FUT_MARGIN` 220 | +1 ± 17 | -17 |
| `FUT_MARGIN` 300 | 0 ± 19 | -20 |
| `DELTA_MARGIN` 100 | +12 ± 22 | -9 |
| `DELTA_MARGIN` 350 | +4 ± 19 | -15 |

No value passes the rule. All lie within the error margin, so the original values stay. This means the search is not
sensitive to the margin in this range. Not measured at 50,000 nodes.

### 7.5 s10: SEE (static exchange evaluation)

Against s9 (commit `69d4dcb`) with `wyrd-vi` on both sides, 600 games per row, in two steps:

| Version | What changed | Against | 10,000 nodes | 50,000 nodes |
|---|---|---|---:|---:|
| s10a | SEE in move ordering only | s9 | +15 ± 24 (fails) | +35 ± 22 (lower bound +13) |
| **s10** | s10a + skip captures with SEE < 0 in quiescence | s9 | **+97 ± 24** (lower bound +73) | **+65 ± 24** (lower bound +41) |
| s10 | | s10a | +70 ± 25 | +69 ± 24 |

**At equal time** (s10 is 1.24x slower than s9 per move at equal nodes at 10k and 1.20x at 50k, measured from the `.pgn`,
so s10 was given 8,090 and 41,800 nodes against s9's 10,000 and 50,000):

| Nodes s10 vs s9 | Elo | Lower bound | Time new/old, re-measured (50k) |
|---|---:|---:|---:|
| 8,090 vs 10,000 | +45 ± 25 | +20 | |
| 41,800 vs 50,000 | +30 ± 25 | +7 | 0.97 |

s10 is accepted under rule 2 both at equal nodes and at equal time. Most of the gain comes from cutting losing captures
out of quiescence (fewer nodes spent on captures that cannot be good). The unit test `see_values_exchanges` checks four
SEE cases.

**Limits:** measured only with `wyrd-vi`; tried once (thresholds such as SEE < 0 against SEE at -50 were not tuned); time
per move was measured on a PC while running 12 games at once; en passant does not go through SEE.
**Consequences:** the ladder (section 5) has been re-measured with s10; Stockfish (section 6) was still s6 at that time and
had to be re-measured before being cited; and the next net should be trained on data made with this search.

### 7.6 s11: reverse futility pruning

Against s10 (commit `401f29a`) with `wyrd-vii` on both sides, 600 games per row; several margins per ply and maximum depths
were tried (at 10,000 equal nodes):

| Margin / maximum depth | Elo | Lower bound | Time per move new/old |
|---|---:|---:|---:|
| 80 / 3 | +40 ± 23 | +17 | 0.87 |
| 120 / 3 | +27 ± 21 | +6 | |
| 200 / 3 | +42 ± 20 | +23 | 0.92 |
| 120 / 5 | +23 ± 21 | +2 | |

At 50,000 equal nodes: margin 80 +19 ± 23 (lower bound -4, time 0.86), margin 200 +13 ± 22 (lower bound -9, time 0.93);
these fail at equal nodes. But RFP is **faster per move**, so it was measured at equal time (the new side gets more nodes
in proportion to the time ratio measured from the `.pgn`):

| Value | Nodes new vs old | Elo | Lower bound | Time new/old, re-measured |
|---|---|---:|---:|---:|
| **80 / 3** | 11,550 vs 10,000 | **+62 ± 24** | +37 | 1.01 |
| **80 / 3** | 58,500 vs 50,000 | **+60 ± 24** | +36 | 1.01 |
| 200 / 3 | 53,800 vs 50,000 | +23 ± 22 | -1 | 0.98 |

s11 is accepted with margin 80 and depth <= 3 under rule 2 at equal time.

**Limits:** margin 80 was chosen from the 10k results of the same set (4 values), so it may look slightly better than it
is; but the equal-time measurement is a new set of games. The time per move was measured on a PC while 12 games ran at
once. The ladder is still for s10 with `wyrd-vi`, and the next net should be trained on data made with this search.

### 7.7 Aspiration window: not accepted

At the root, from depth 4, search with a narrow window around the score of the previous depth (+- delta); on a fail low or
fail high, widen that side by 3x (full width when delta >= 400) and search again. Against s11 (commit `61f2095`) with
`wyrd-vii` on both sides at equal nodes, 600 games per row (time per move close to unchanged, 1.00 to 1.02):

| delta | 10,000 nodes | 50,000 nodes |
|---:|---:|---:|
| 25 | +14 ± 18 (lower bound -4) | +23 ± 21 (lower bound +2) |
| 50 | +12 ± 16 (lower bound -4) | +10 ± 20 (lower bound -10) |
| 100 | +14 ± 16 (lower bound -2) | +27 ± 17 (lower bound +10) |
| 50 + PVS | -17 ± 21 | +6 ± 23 |

Delta 100 was best, so a second independent set (`book2`) was played: 10k -2 ± 14, 50k +16 ± 18 (lower bound -2). Pooling
the two sets (1,200 games, computed by hand): 10k about +6 ± 18 (lower bound -12), 50k about +21 ± 17 (lower bound +4).
**Not accepted** because it fails at 10,000 nodes. The direction is always positive and it seems to help more as nodes
grow (it passes at 50k when pooled), but not enough; and the lowest node level is the level an ESP32 is likely to use.
The code was not kept in the engine (reverted to s11). To revisit, start from delta 100 and measure at 100,000 nodes and
above as well.

### 7.8 Logarithmic LMR: not accepted

The LMR reduction was changed from the fixed table (1 ply, or 2 plies when index >= 5 and depth >= 5) to
`ilog2(depth) * ilog2(index) / 2`, at least 1 and at most depth - 2. Which moves are reduced did not change. Against s11
(commit `acbf482`) with `wyrd-ix` on both sides at equal nodes, 600 games per level, one opening set (`book`):

| Level | Elo | Lower bound |
|---:|---:|---:|
| 10,000 nodes | +12 ± 22 | -9.8 |
| 50,000 nodes | -9 ± 23 | -31.3 |

**Not accepted**: both levels are within the error bar and 50k is negative. The code was not kept (reverted to s11).
Other formulas and constants of the formula were not tried.

### 7.9 Late move pruning: not accepted

At depth <= 3, skip quiet moves with index >= 3 + depth^2 (depth 1: 4, depth 2: 7, depth 3: 12) when not in check, not a
killer, not giving check, and a move at least as good as a draw has already been found. Against s11 (commit `4a5dd29`)
with `wyrd-ix` on both sides at equal nodes, 600 games per level, one opening set (`book`):

| Level | Elo | Lower bound |
|---:|---:|---:|
| 10,000 nodes | -122 ± 27 | -150 |
| 50,000 nodes | -3 ± 24 | -27 |

**Not accepted**: much worse at 10k (a shallow search means depth <= 3 is most of the tree, so skipping throws away good
moves), and unchanged at 50k. The code was not kept. If revisited, use a much looser threshold. (The first run gave an
exact 0.00 because the edit did not take effect, so the same code played itself; that result was discarded.)

### 7.10 Razoring: not accepted

At a zero-window node (`beta == alpha + 1`) that is not the root, not in check, with depth <= the maximum, if static eval
plus margin x depth <= alpha, run quiescence first and return its value if it is still <= alpha, without a full search.
Against the engine at commit `9c434c4` (search s11, including the speed work of section 7.11) with `wyrd-1-ii` on both
sides at 10,000 equal nodes, 600 games per row, one opening set (`book`):

| Maximum depth / margin per ply | Elo | Lower bound |
|---|---:|---:|
| 2 / 250 | +3.5 ± 5.1 | -1.6 |
| 2 / 400 | +1.7 ± 4.4 | -2.7 |
| 3 / 300 | +3.5 ± 4.8 | -1.3 |

**Not accepted**: all three values are within the error bar. The error bar is narrow (±5) because almost every pair of
games had the same result (286 of 300 pairs), which means razoring barely changes how the engine plays. The presumption is
that futility pruning at depth <= 2 and reverse futility pruning cut the same nodes first (the number of times razoring
fired was not counted). Not measured at 50k. The code was not kept (reverted to s11).

### 7.11 Implementation speed: same results, faster (2026-12-01)

Changes that must not alter play, checked with `engine/examples/bench.rs` (8 positions at a fixed node count, printing the
best move, score and node count of each):

| Change | nodes/s (1M nodes x 8 positions) |
|---|---:|
| Before | 3.27M |
| Fat LTO and one codegen unit (`[profile.release]`), fixed-size accumulators (no `Vec` per node), stack move lists with the end-of-game check merged into move generation | 4.93M |
| Both accumulator views updated in one pass per move | 5.12M |

Moves, scores and node counts were identical to the original code at 50k, 300k and 1M nodes. Tried and not kept because
the gain was within noise: `panic = "abort"` (no gain), a smaller accumulator (about 2%), an accumulator stack indexed by
ply (about 0.7%), and `-C target-cpu=native` (about 2%, and the binary would only run on CPUs with the same features).
Because play at a given node limit is unchanged, no A/B match was needed; but at equal time the engine now reaches about
1.55x more nodes, so every "equal time" figure in this document predates this speed-up.

---

## 8. Net A/B results

| Net | Opponent | Elo | +- | Games | Result |
|---|---|---:|---:|---:|---|
| wyrd-i (wdl 0.5, trial of 20 superbatches) | material eval | -148 | 24 | 600 | not accepted |
| wyrd-i (wdl 0.0, 200 superbatches) | material eval | +14 | 20 | 600 | not accepted (not significant; used only as the round 2 data player) |
| r2b (wdl 0.3, round 2 data) | material eval | -35 | 19 | 600 | not accepted |
| wyrd-ii | material eval / wyrd-i | +115 / +117 | 23 / 22 | 600 | accepted |
| r3a (round 3 data only) | wyrd-ii | +63 | 22 | 600 | not accepted (single-round data) |
| wyrd-iii (round 2+3 data) | wyrd-ii / material eval | +81 / +166 | 22 / 25 | 600 | accepted |
| wyrd-iv (round 2 to 4 data) | wyrd-iii / material eval | +31 / +212 | 22 / 27 | 600 | accepted |
| wyrd-v (round 2 to 5 data, search s9) | wyrd-iv | +64 (10k), +83 (50k) | 25, 26 | 600 per level | accepted |
| wyrd-vi (round 2 to 6 data) | wyrd-v | +47 (10k), +42 (50k) | 25, 25 | 600 per level | accepted |
| r7b (round 2 to 7 data made at 20,000 nodes per move) | wyrd-vi | +22 (10k), +14 (50k) | 25, 24 | 600 per level | **not accepted** (section 8.2) |
| r8a (round 2 to 8 data made with wyrd-vii + s11, wdl 0.0) | wyrd-vii | -9 (10k), -12 (50k) | 25, 24 | 600 per level | **not accepted** (slightly negative at both levels) |
| **wyrd-1** = r9d (the same data as wyrd-ix with repeated positions removed, leaving 5,803,975, wdl 0.1) | wyrd-ix | +65, +52, +70 (10k), +61, +44, +54 (50k); averages about +62 ± 14 and +53 ± 15 | 24 to 26 per set | 3 sets x 600 games per level | **accepted** (every single set passes rule 2, lower bounds +18 to +46) |
| **wyrd-ix** = r9a (round 2 to 9 data made with wyrd-viii + s11, wdl 0.1) | wyrd-viii | about +25 ± 15 (10k), about +24 ± 14 (50k) | 15, 14 | 1,800 games (3 sets x 600 per level) | **accepted** (single sets: 10k +30, +8, +38; 50k +41, +12, +20, so 3 of 6 sets pass and all six are positive; pooling the three sets by hand gives lower bounds of about +10.5 and about +10) |
| **wyrd-viii** = r8w1 (the same data as r8a, **wdl 0.1**) | wyrd-vii | +57 and +79 (10k), +80 and +63 (50k) | 26, 26, 25, 25 | 600 per set, 2 books | **accepted** (all 4 sets pass, lower bounds +31 to +55) |
| **wyrd-vii** = r7c (round 2 to 7 data made with search s10, 5,000 nodes) | wyrd-vi | +34 (10k), +23 and +35 (50k) | 25, 24, 24 | 600 per set | **accepted** (maintainer's decision: at 10k the lower bound is +8; at 50k the first set has lower bound -2 and the independent set `book2` has +11; pooling 1,200 games gives about +29 ± 18, lower bound about +11.5, computed by hand) |
| r7a (round 2 to 7 data) | wyrd-vi | +39 (10k), +17 and +20 (50k) | 26, 25, 24 | 600 per set | **not accepted** (fails at 50k; pooling 1,200 independent games gives about +18 ± 18, lower bound about +0.7, computed by hand) |

All results are at 10,000 nodes per move unless stated. Details (commands, data, commit) of each net are in
[`../nets/RECORDS.md`](../nets/RECORDS.md). (A lesson from `r7a`: running 1,200 games from a 300-position opening set makes
games repeat themselves, so that result is unusable; see section 3.1.)

### 8.1 Hidden size test

Nets with different hidden sizes (everything else the same) were trained and played against `wyrd-vi` (H = 32) with the
same engine (search s9, commit `53bbbb8`). Every size was trained from the same data that produced `wyrd-vi` (rounds 2 to
6, 5,560,850 positions) with the same recipe (`wdl 0.0`, 200 superbatches x 339 batches), once per size. Command:
`wyrdmate-trainer data/r6train.data 200 339 16384 0.0 r6h<H> <H>` (hidden size is the trainer's 7th argument). Raw results
are `logs/ab-size-*.txt` (git-ignored); the trial nets are in `checkpoints/r6h*-200/` and did not go into `nets/`.

**Loss is comparable in this table** because the data is the same (unlike across rounds, where it is not).

| Hidden size | File | Final loss | Elo against wyrd-vi at equal nodes (10k / 50k) | Time per move against wyrd-vi |
|---:|---:|---:|---|---:|
| 16 | 24,704 B | 0.001599 | -24 ± 26 / -27 ± 24 | about 1.0 (1.02 to 1.05) |
| **32 (wyrd-vi)** | 49,408 B | 0.001436 | (base) | 1.0 |
| 64 | 98,752 B | 0.001269 | +25 ± 25 / +21 ± 25 | 1.22 / 1.19 |
| 128 | 197,440 B | 0.001090 | +30 ± 25 / +34 ± 25 | 1.45 / 1.42 |

**At equal time** (the bigger net gets fewer nodes in proportion to the time ratios above; re-measuring the real time per
move from the `.pgn` gave 0.93 to 0.98 times that of wyrd-vi, so the bigger net got slightly less time):

| Hidden size | Nodes of the trial net vs wyrd-vi | Elo | Time new/old |
|---:|---|---:|---:|
| 64 | 8,220 vs 10,000 | -19 ± 26 | 0.94 |
| 64 | 42,160 vs 50,000 | +1 ± 25 | 0.98 |
| 128 | 6,890 vs 10,000 | -53 ± 26 | 0.93 |
| 128 | 35,200 vs 50,000 | -18 ± 26 | 0.97 |

**Summary (as measured):**

- Loss falls clearly with size (0.0016 to 0.0011) but the Elo gain at equal nodes is small (H = 128 gives about +30, which
  is close to the threshold: lower bounds +5 at 10k and +8 at 50k; H = 64 fails). This confirms again that a lower loss
  does not translate proportionally into stronger play.
- **At equal time a bigger net is not worth it**: H = 64 ties H = 32 and H = 128 is worse (search depth is lost to a slower
  net).
- H = 16 is slightly worse than H = 32 (fails at the edge of the ±) and is not measurably faster; on a PC most of the time
  per move is therefore not in the net at small sizes (an observation from the numbers, not tested separately). So there is
  no reason to shrink the net for speed, but H = 16 halves the RAM (about 25 KB) if the RAM budget is very tight.
- Recommendation: **keep H = 32**. Sizes other than 32 were not tested on the firmware.

**Limits:** one training run per size (the variation between repeated runs was not known then); time is on a PC while 12
games ran at once; on an ESP32 the cost ratio of the net to the search may differ (which could penalise a bigger net more
or less). The result applies to about 5.6 million positions only; a bigger net may benefit from more data, and multiple
hidden layers and finer features have not been tested.

### 8.2 Datagen quality test (`r7b`)

Question: does data from a deeper search per move help? `r7b` used round 7 data made with **20,000 nodes per move** (4 x
2,500 games, seeds 91 to 94, the player being `wyrd-vi` + s9), together with all the round 2 to 6 data, for 6,594,606
positions (datagen took 32 minutes). Same recipe: `wyrdmate-trainer data/r7btrain.data 200 403 16384 0.0 r7b`; final loss
0.001635 (not comparable across datasets).

| Node limit | Elo against wyrd-vi (600 games) | Lower bound | Result under rule 2 |
|---:|---|---:|---|
| 10,000 | +22 ± 25 | -2 | fails |
| 50,000 | +14 ± 24 | -10 | fails |

The direction is positive but does not clear the error bar, so it is not accepted. Higher-quality data may help a little
but is not a big bottleneck (compare `r7a`, which used 5,000 nodes: +39 / +17 at 10k / 50k, which is not lower). Playing
`r7b` directly against `r7a` (600 games): 10,000 nodes **+34 ± 25** (lower bound +8), 50,000 nodes **-3 ± 24** (lower
bound -28). Equal at 50k, so the conclusion is that more nodes per move do not make the net clearly better. One training
run; the variation between repeated runs was not known.

### 8.3 `wdl` test (the share of the real game result in the target)

One round 8 dataset (7,647,183 positions), the same recipe (200 superbatches x 467 batches), changing only `wdl` (the
trainer's 5th argument), one training run per value. Played against `wyrd-vii` (engine s11 commit `0558764` on both sides),
600 games per row. What `wdl` is, is explained in [TRAINING.md](TRAINING.md), section 3.

| wdl | Net | Final loss | 10,000 nodes | 50,000 nodes |
|---:|---|---:|---|---|
| 0.0 | r8a | 0.001656 | -9 ± 25 | -12 ± 24 |
| **0.1** | **r8w1 = wyrd-viii** | 0.002605 | **+57 ± 26** (lower bound +31) | **+80 ± 25** (lower bound +55) |
| 0.2 | r8w2 | 0.005226 | +20 ± 25 (lower bound -5) | +38 ± 26 (lower bound +12) |
| 0.3 | r8w3 | 0.009397 | -60 ± 26 | -22 ± 26 |
| 0.4 | r8w4 | 0.015218 | -114 ± 26 | -113 ± 27 |

`r8w1` was played again with an independent opening book (`book2.epd`): +79 ± 26 at 10k (lower bound +52) and +63 ± 25 at
50k (lower bound +38); it passed all 4 sets and was accepted as `wyrd-viii`. Losses at different wdl values cannot be
compared (the targets differ: a game result takes only 3 values, which is harder to predict); the match result decides.

**What can be read from it:** mixing in a little real game result (0.1) helps a lot, mixing a lot (0.3 to 0.4) breaks it,
and 0.0 went negative once the accumulated data grew. The explanation (still a hypothesis, not tested separately): the
search's scores come from the previous net, while the real game result is data that does not come from a net and so
corrects its bias; but game results are noisy, so too much hurts. See D-012 in `decisions.md`.

**Limits:** one training run per value, so the variation between repeated runs was not known (the gap from +57 to +80
against -10 is much larger than ordinary match variation, but repeated training was not tested). Values between 0.0 and 0.1
(such as 0.05) were not tried, and wdl was not tried on earlier rounds' data. The result applies to round 8 data only. The
ladder and Stockfish were not measured with this net.

### 8.4 `wdl` retested on the wyrd-1 data (`r10a`, `r10b`, `r10c`): not accepted

The same data as `wyrd-1` (`data/r9dedup.data`), the same recipe, changing only `wdl`, one training run per row, played
against `wyrd-1` (engine s11, 600 games per set, one book `data/book.epd`). Provenance and commands are in
`nets/RECORDS.md`.

| wdl | Net | 10,000 nodes | 50,000 nodes |
|---:|---|---|---|
| 0.05 | r10a | -4 ± 24 (lower bound -28) | -26 ± 23 (-49) |
| 0.15 | r10b | +12 ± 25 (-13) | +23 ± 25 (-1.5) |
| 0.1 (retrained) | r10c | +13 ± 25 (-13) | +27 ± 23 (+4) |

**What can be read from it:** no net passes rule 2 at both node levels (`r10c` passes at 50k only; games with another
opening book were not added). The important point is that `r10c` uses exactly the same recipe as `wyrd-1` yet scores +13 /
+27 against `wyrd-1`, so **the variation from retraining is about 10 to 25 Elo**, close to the differences measured here.
`r10b` (0.15) cannot be told apart from a retraining, and `r10a` (0.05) is no better. The value 0.1 remains in use (D-012).

**Limits:** one training run per value, one opening book, no other values tried (such as 0.075 or 0.125), and nets that
differ by no more than about 25 Elo cannot be compared from a single training run.

### 8.5 `wyrd-1-i`: more round 10 data per round (`r11a`, `r11b`): `r11a` accepted

All the `wyrd-1` data plus round 10 data from 42,000 games played by wyrd-1 (4,391,576 positions, about 4x a normal round),
deduplicated to 8,795,946 positions; the same recipe (wdl 0.1), trained twice. Played against `wyrd-1` (engine s11, 600
games per set). Provenance and commands are in `nets/RECORDS.md`.

| Net | Nodes | book.epd | book2.epd | book3.epd |
|---|---:|---|---|---|
| r11a (= wyrd-1-i) | 10,000 | +85 ± 25 (+63) | +73 ± 26 (+49) | +63 ± 26 (+37) |
| r11a | 50,000 | +66 ± 24 (+42) | +81 ± 23 (+58) | +67 ± 24 (+43) |
| r11b | 10,000 | +47 ± 24 (+23) | +70 ± 25 (+45) | +66 ± 23 (+42) |
| r11b | 50,000 | +61 ± 24 (+38) | +81 ± 24 (+56) | +72 ± 24 (+49) |

(The lower bound is in brackets.) Averaging the three sets by hand: r11a is about +74 ± 14 (10k) and about +71 ± 14 (50k);
r11b is about +61 / +72.

**What can be read from it:** all 12 sets pass rule 2 on their own, unlike the wdl round (8.4) where nothing passed. More
data per round genuinely helps, by about +60 to +75 Elo, which answers the question in the ROADMAP about "more data per
round", which had not been tried. `r11a` and `r11b` use the same recipe, so the gap between them is training variation. The
project owner chose r11a because its average is higher at 10k, making it the better of the two; its figure is slightly
inflated.

**Limits:** two things changed at once (the amount of new data, and the data player being wyrd-1 instead of wyrd-viii), so
it cannot be separated which gave the gain. The result is against wyrd-1 only; the ladder and Stockfish were not measured
with this net.

### 8.6 `wyrd-1-ii`: round 11 data (`r12a`, `r12b`): `r12a` accepted

The deduplicated data of `wyrd-1-i` (8.80M) plus round 11 data from 42,000 games played by wyrd-1-i, deduplicated together
to 11,746,246 positions; the same recipe (wdl 0.1), trained twice. Played against `wyrd-1-i` (engine s11, 600 games per
set). Provenance and commands are in `nets/RECORDS.md`.

| Net | Nodes | book.epd | book2.epd | book3.epd |
|---|---:|---|---|---|
| r12a (= wyrd-1-ii) | 10,000 | +49 ± 24 (+24) | +30 ± 24 (+6) | +42 ± 25 (+17) |
| r12a | 50,000 | +53 ± 23 (+30) | +43 ± 24 (+19) | +58 ± 22 (+36) |
| r12b | 10,000 | +14 ± 24 (-10) | +16 ± 23 (-8) | +24 ± 25 (-1) |
| r12b | 50,000 | +29 ± 23 (+8) | +50 ± 25 (+25) | +40 ± 24 (+16) |

(The lower bound is in brackets.) Averaging the three sets by hand: r12a is about +40 ± 14 (10k) and about +51 ± 14 (50k);
r12b is about +18 / +40; the average of the two training runs is about **+29 / +45**.

**What can be read from it:** more data per round still helps, but less than in round 10 (about +74 / +71): the gain is
shrinking, and the variation between repeated trainings is larger (r12a and r12b differ by about 22 Elo at 10k). r12b fails
rule 2 at 10k on all three sets, while r12a passes all 6 sets. The project owner accepted r12a, the better of the two, so
its figure is inflated; the average of the two runs (+29 / +45) is a more faithful estimate.

**Limits:** the result is against wyrd-1-i only; the ladder and Stockfish were not measured with this net; and it cannot yet
be separated whether the gain comes from the amount of data or from the stronger data player.

---

## 9. Limits to state when reporting results

- Measurements are against earlier versions of the project itself. The only outside comparison is a strength-limited
  Stockfish (section 6), which is a rough estimate. **There is no standard absolute Elo yet.**
- Results are at fixed node limits (mostly 10,000 and 50,000). At other node counts results may differ, and they are **not
  time**; the time per node on a real board differs from a PC.
- The opening book is made mainly from one seed (99).
- Figures that combine several sets of games by hand calculation (for example `r7a` at 50k) are rough estimates, not values
  computed by fastchess.
- Every "equal time" figure in section 7 predates the implementation speed-up of section 7.11; the node counts used then
  correspond to different times today.
