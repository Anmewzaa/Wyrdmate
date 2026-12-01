# Training: how a net is made

> Thai version: [th/TRAINING.md](th/TRAINING.md)

This document explains the process of making a net, from raw data to the output file. No AI background is required. If
you do not yet know what a net is, read [NET.md](NET.md) first. For deciding whether a new net is better, see
[EVALUATION.md](EVALUATION.md).

**Contents:** [1. Overview](#1-overview) · [2. Steps](#2-steps) · [3. What training is](#3-what-training-is) ·
[4. The recipe (D-010)](#4-the-recipe-d-010-wdl-revised-by-d-012) · [5. Round history](#5-round-history) ·
[6. Limits of the loop](#6-limits-of-the-loop) · [7. FAQ](#7-faq) · [8. What to record](#8-what-to-record-for-every-new-net)

---

## 1. Overview

Wyrdmate has three parts (the rules, search and evaluation). **Training improves only the evaluation (the net)**
([ARCHITECTURE.md](ARCHITECTURE.md), section 2).

The method is **supervised learning** (learning from labelled examples) with [bullet](https://github.com/jw1912/bullet),
not AlphaZero-style reinforcement learning (D-002). The labels come from the engine's own self-play. **Stockfish is not
used as a teacher**; it is used only to measure strength.

## 2. Steps

```text
 [1] self-play        [2] convert/shuffle   [3] training       [4] put the net in the engine
 generate data  --->  the data         --->  bullet       --->  + A/B match
 (datagen)            (bullet-utils)         (trainer)            |
   ^                                                              | clearly stronger (lower bound of Elo > 0)
   +------------- [5] use the new net to generate the next round <+
                                                                  |
                                                         [6] embed in an ESP32 (not done yet)
```

### Step 1: self-play generates data (`datagen`)

The engine plays thousands of games against itself and writes every qualifying position to a file, one line each:

```text
rnb1kbnr/ppqppp2/6p1/1Bp4p/4P3/5P2/PPPP2PP/RNBQK1NR w KQkq h6 0 5 | 0 | 0.5
+--------------------- FEN: the board ----------------------------+   |    + final game result: 1.0 White wins / 0.5 draw / 0.0 Black wins
                                                                      + the engine's score (cp, White's point of view)
```

- One game is about 120 lines. Every line of one game carries the same "final result" (written backwards after the game
  ends). A `0.5` does not mean that position is drawn; it means the game *ended* in a draw.
- **Per game:** play 8 to 9 random opening plies so games differ (discard and re-roll if one side is more than 3 pawns
  down), then the engine plays on with the given node limit (usually 5,000), recording only **quiet** positions (not in
  check, the move played is not a capture or promotion, the score is not a mate score). The game ends on checkmate, a
  draw by the rules, a score beyond ±1,500 for four plies in a row (adjudicated as a win), or after 300 plies
  (counted as a draw).

```bash
wyrdmate-datagen [games] [nodes] [seed] [output file] [net.bin (optional)]
wyrdmate-datagen 2500 5000 81 data/r7part81.txt nets/wyrd-vi.bin   # example from round 7 (r7a)
```

Give a `net.bin` to make the engine evaluate with that net while playing (from round 2). Several processes can run at
once with different seeds (4 jobs of 2,500 games per round took about 10 minutes on the development machine).

### Step 2: convert and shuffle (`bullet-utils`)

bullet cannot read datagen's text file directly. It has to be converted to binary and then **shuffled**, because
neighbouring positions in one game are very similar and feeding them in order would bias what the net learns.

```bash
cat data/r6all.txt data/r7part*.txt > data/r7all.txt        # the data from all rounds together
bullet-utils convert --from text --input data/r7all.txt --output data/r7all.data --threads 4
bullet-utils shuffle --input data/r7all.data --output data/r7train.data --mem-used-mb 1024
```

`bullet-utils` is not part of this project; build it from the bullet repository (`crates/utils`).

### Step 3: train with bullet (`trainer`)

```bash
wyrdmate-trainer <data.data> [superbatches=20] [batches_per_sb=1000] [batch_size=16384] [wdl=0.5] [net_id=wyrd] [hidden=32]
wyrdmate-trainer data/r7train.data 200 402 16384 0.1 r7a      # current recipe (wdl 0.1 since round 8)
```

- Set `batches_per_sb x batch_size` close to the number of positions in the data (one superbatch is about one pass over
  the data). For example 6,579,953 positions / 16,384 is about 402.
- For the GPU, build with `--features cuda`. On Windows add `%CUDA_PATH%\bin\x64` to `PATH` (otherwise
  `cublas64_13.dll` is not found) and run from PowerShell. 200 superbatches took about 36 seconds on an RTX 4060 (about
  6.6 million positions).

The output goes to `checkpoints/<net_id>-<superbatch>/` (not in git):

| File | What it is |
|---|---|
| `quantised.bin` | **The net that is actually used** (about 48 KB) |
| `raw.bin` | Full floating-point weights, used to continue training |
| `optimiser_state/` | Optimiser state, used when continuing training |
| `log.txt` | The loss log (`superbatch,batch,loss`), written when a checkpoint is saved |

### Step 4: put the net in the engine and play

```text
setoption name EvalFile value checkpoints/r7a-200/quantised.bin
setoption name Nodes value 10000
```

Then run an A/B match against the old net with `scripts/ab.ps1` ([EVALUATION.md](EVALUATION.md), section 3).

> **Project rule:** a new net is accepted only if it wins **by more than the error bar**. A lower loss alone is not
> evidence.

### Step 5: repeat

If the net passes, use an engine with that net to generate the next round of data (give `net.bin` at the end of the
datagen command), then train and play again.

### Step 6: embed in an ESP32 (not done yet)

Split out the net reading and computation as `no_std` code using `i16`, test on a PC that it matches the engine on every
position, then embed the net with `include_bytes!`. See [ROADMAP.md](ROADMAP.md).

---

## 3. What training is

bullet repeats the following on every position, many times:

1. Make the net **predict the score** of a position.
2. Compare with the **target** and compute the **loss** (the larger the error, the higher the loss).
3. **Adjust the weights** a little in the direction that reduces the loss (the optimiser is AdamW).
4. Repeat millions of times.

The **target** is a mix of two things:

```text
target = wdl x game result  +  (1 - wdl) x sigmoid(engine score / 400)
```

- `wdl` is the weight given to the real loss/draw/win result. The trainer's default is 0.5, but **0.1 has been used since
  round 8** under D-012 (0.0 before that, under D-010).
  - High: the net learns from real results, but results are noisy, especially when most games are drawn.
  - Low: the net learns mostly the engine's scores. Steadier, but it is unlikely to be much better than the engine that
    taught it.
- `sigmoid` converts cp to a 0 to 1 range, on the same scale as the game result.

| Term seen in logs | Meaning |
|---|---|
| **batch** | A chunk of data (16,384 positions) used for one weight update |
| **superbatch** | A group of batches; a checkpoint is saved after each one |
| **loss** | Error from the target; lower means closer. **It cannot be compared across datasets** |
| **learning rate** | The step size of weight updates (dropped in stages near the end) |

---

## 4. The recipe (D-010, `wdl` revised by D-012)

From the project's experiments (600-game matches against the previous version):

- **`wdl = 0.1`** (D-012, since round 8): mix 10% real result with 90% engine score. Tested on the same round 8 data:
  0.0 gave -9 / -12 Elo, **0.1 gave +57 / +80**, 0.2 gave +20 / +38, 0.3 gave -60 / -22, 0.4 gave -114 / -113 (at 10k /
  50k nodes against wyrd-vii; EVALUATION.md, section 8.3). A little mixing helps and a lot breaks it.
- Before round 8 the recipe used `wdl = 0.0` (D-010): at that time wdl 0.5 gave -148 ± 24 Elo and 0.3 gave -35 ± 19
  against the material eval, while 0.0 gave +115 ± 23 (round 1 data was about 80% draws).
- Train for 200 superbatches.
- From round 3, train on **the data of all rounds together** (round 3 data alone gave +63 against wyrd-ii, while rounds 2
  and 3 combined gave +81).

The explanation (results are noisy when most games are draws, and more varied data helps) is a **hypothesis and has not
been tested separately**. It should be revisited if the data is no longer mostly draws (round 1 was about 80% draws).

---

## 5. Round history

| Round | Data player | New positions | Cumulative positions trained on | Resulting net | Result against previous (10k nodes) |
|---:|---|---:|---:|---|---|
| 1 | material eval | ~1.25 million | ~1.25 million | wyrd-i (used to generate data only) | +14 ± 20 against material eval, not accepted |
| 2 | wyrd-i | 1,274,079 | 1,274,079 | wyrd-ii | +117 ± 22 |
| 3 | wyrd-ii | 1,139,979 | 2,414,058 | wyrd-iii | +81 ± 22 |
| 4 | wyrd-iii | 1,063,137 | 3,477,195 | wyrd-iv | +31 ± 22 |
| 5 | wyrd-iv (search s9) | 1,058,916 | 4,536,111 | wyrd-v | +64 ± 25 |
| 6 | wyrd-v (search s9) | 1,024,739 | 5,560,850 | wyrd-vi | +47 ± 25 |
| 7 | wyrd-vi (search s9) | 1,023,103 | 6,579,953 | r7a (not accepted) | +39 ± 26 at 10k but about +18 ± 18 at 50k, clearly failing |
| 7 | wyrd-vi (search s9), 20,000 nodes per move | 1,033,756 | 6,594,606 | r7b (not accepted) | +22 ± 25 at 10k, +14 ± 24 at 50k |
| 7 | wyrd-vi (**search s10**) | 1,037,064 | 6,597,914 | **wyrd-vii** | +34 ± 25 at 10k, about +29 ± 18 at 50k (two sets pooled) |
| 8 | wyrd-vii (search s11) | 1,049,269 | 7,647,183 | r8a (wdl 0.0, not accepted) | -9 ± 25 at 10k, -12 ± 24 at 50k |
| 8 | wyrd-vii (search s11) | 1,049,269 | 7,647,183 | **wyrd-viii** (wdl 0.1) | **+57 ± 26 at 10k, +80 ± 25 at 50k** (independent set +79, +63) |
| 9 | wyrd-viii (search s11) | 1,046,337 | 8,693,520 | **wyrd-ix** (wdl 0.1) | about +25 ± 15 at 10k, about +24 ± 14 at 50k (three independent sets of 1,800 games pooled; single sets +8 to +41) |
| 9 (deduplicated) | wyrd-viii (search s11) | 1,046,337 | 5,803,975 (from 8,693,520 with `scripts/dedup.py`) | **wyrd-1** (wdl 0.1) | **about +62 ± 14 at 10k, about +53 ± 15 at 50k** against wyrd-ix (three 600-game sets, every single set passes: +44 to +70) |
| 10 (deduplicated, 42,000 games) | wyrd-1 (search s11) | 4,391,576 | 8,795,946 (from 13,085,096 with `scripts/dedup.py`) | **wyrd-1-i** (wdl 0.1) | **about +74 ± 14 at 10k, about +71 ± 14 at 50k** against wyrd-1 (three 600-game sets, every single set passes: +63 to +85) |
| 11 (deduplicated, 42,000 games) | wyrd-1-i (search s11) | about 4.34M (before deduplication) | 11,746,246 (from 13,132,841 with `scripts/dedup.py`) | **wyrd-1-ii** (wdl 0.1) | **about +40 ± 14 at 10k, about +51 ± 14 at 50k** against wyrd-1-i (three 600-game sets, every single set passes: +30 to +58; average of two training runs about +29 / +45) |

Rounds 2 to 4 were played with an old search (s1); from round 5 it is s9. The round 5 result therefore mixes better
labels with more data, and the two are not separated. The details of each net (commands, seeds, commit) are in
[`../nets/RECORDS.md`](../nets/RECORDS.md).

---

## 6. Limits of the loop

Gain per round: +115, +81, +31, +64, +47, and then round 7 failed the rule. The trend is downward. Possible causes (not
yet separated):

1. **The net is too small** (hidden size 32). Tested, and probably not the cause: bigger nets add little Elo at equal
   nodes and are not worth it at equal time ([EVALUATION.md](EVALUATION.md), section 8.1).
2. **The data the engine makes itself has nothing new to teach** (label quality is limited by datagen's node limit).
3. **Re-training on the same data** until the net memorises instead of learning patterns.

Routes that need no extra RAM: more search work, datagen at higher node counts, more data per round, or teaching a small
net from a big one (distillation); see [ROADMAP.md](ROADMAP.md). For the goal "weak but clever", reaching the limit is
not a problem: stop at the level you want and control strength with the node limit at play time.

---

## 7. FAQ

**Does bullet play chess itself?** No. bullet only reads data and adjusts weights. The player is the project's engine.

**Does the net know the rules of chess?** No. The rules are in `cozy-chess`. The net only knows which kinds of positions
tend to be good or bad.

**Does the net choose moves directly?** No. The net only scores positions. Search tries many lines and chooses the one
whose end position the net scores best ([NET.md](NET.md), section 1).

**Why random openings?** To make games differ (the engine is deterministic, so without randomness every game would be
identical). Randomly reached positions may not look like real games. The effect on strength has not been tested
(comparing against an opening book is possible because training is quick).

**Why were round 1's draws about 80%?** Presumably because the round 1 engine used the material eval and could not
checkmate well, and games that reach 300 plies are counted as draws. The share of each cause has not been separated.

**How many rounds should one train?** There is no fixed number. Look at the A/B result of each round (section 6).

---

## 8. What to record for every new net

For reproducibility (hard rule 1 in [`CLAUDE.md`](../CLAUDE.md)), the following must be recorded in `nets/RECORDS.md`:

- The git commit hash of the code at training time, and the bullet revision.
- The values given to the trainer (superbatches, batches_per_sb, batch_size, wdl, net_id).
- The data used (seed, nodes, number of games, the net and search version that generated it, number of positions).
- The match result against the previous version (number of games, Elo ± error bar).
