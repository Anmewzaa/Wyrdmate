# Search

> Thai version: [th/SEARCH.md](th/SEARCH.md)

This document explains how the engine chooses a move. It refers to the code in `engine/src/lib.rs`. For how a position
is scored by the net, see [NET.md](NET.md).

**Contents:** [1. Overview](#1-overview) · [2. Iterative deepening](#2-iterative-deepening) · [3. Negamax](#3-negamax) ·
[4. Alpha-beta](#4-alpha-beta) · [5. Quiescence search](#5-quiescence-search) · [6. Move ordering](#6-move-ordering) ·
[7. Pruning, reductions and extensions](#7-pruning-reductions-and-extensions) · [8. Node limit](#8-node-limit-strength-control) ·
[9. Version history s1 to s11](#9-version-history-s1-to-s11) · [10. What is missing](#10-what-is-missing)

---

## 1. Overview

Search tries moves several plies ahead as a tree and picks the first move that leads to the best result, assuming the
opponent also plays best. At the leaves of the tree the search calls the net to score the position
([NET.md](NET.md), section 1).

```text
search            loops depth 1, 2, 3, ... (iterative deepening)
 +- negamax       minimax at a given depth + alpha-beta pruning of branches that can never be chosen
     +- (depth exhausted)
         quiesce  continues with captures and promotions only until the position is quiet, then evaluates with the net
```

| Technique | Purpose | Function |
|---|---|---|
| Iterative deepening | Search one depth at a time so a usable answer always exists | `Searcher::search` |
| Negamax | Search both sides' tree with one function | `negamax` / `negamax_node` |
| Alpha-beta | Pruning that does not change the result | inside `negamax_node` and `quiesce` |
| Quiescence | Avoid evaluating in the middle of an exchange | `quiesce` |

Every score is in centipawns (cp) from the side to move's point of view.

---

## 2. Iterative deepening

`Searcher::search(&board, max_depth)` searches depth 1, 2, 3, ... up to `max_depth` or until the nodes run out. In each
iteration it:

1. Orders the moves at the root (the current position) as in section 6.
2. Tries each move with `negamax` at `depth - 1` and keeps the move with the highest score.
3. If not interrupted, uses this iteration's result as the answer and moves the best move to the front for the next
   iteration.

Benefits: **there is always an answer** (if the nodes run out in the middle of an iteration, that iteration is discarded
and the last completed depth is returned), and **more pruning**, because the best move of the previous iteration is
usually still best in the deeper one. With no legal move it returns `None`.

---

## 3. Negamax

Ordinary minimax: our side picks the move with the highest score and the opponent picks the move that gives us the
lowest. Negamax relies on the fact that **one side's score is the negative of the other side's**, so one function
serves both sides:

```rust
let score = -self.negamax(&next, depth - 1, -beta, -alpha, ply + 1);
```

The steps at each node in `negamax_node`:

1. **End-of-game check:** checkmate returns `-MATE + ply` (the sooner the mate, the smaller the ply, so the better for
   the side that mates); a draw returns 0.
2. **Depth exhausted** (`depth <= 0`): hand over to `quiesce`.
3. **Count the node** (`tick`): when `node_limit` is reached, set the `stopped` flag and stop.
4. **Generate all moves**, order them, try each in turn and keep the best score (section 7 plugs into this step).

The move list is a fixed-size buffer on the stack (`MoveList`), so a node performs no heap allocation for moves.
Checkmate and stalemate are detected from the same move generation (an empty list), with the same result as
`Board::status()`.

---

## 4. Alpha-beta

During the search two values are kept:

| Value | Meaning |
|---|---|
| `alpha` | The best score the side to move is already guaranteed |
| `beta` | The highest score the opponent will allow the side to move to get |

If a move scores `>= beta` (`if alpha >= beta { break; }`), the opponent would never have allowed this position at the
previous ply, so the remaining moves at this node need not be tried (a beta cutoff).

For example: a move already tried guarantees +100. Now we try another one, and find the opponent has a single reply that
leaves us at -300. There is no need to look further, because this path is certainly worse than +100. The result is
**exactly the same as full minimax**, but far less is searched. The earlier the good moves are tried, the more is pruned
(section 6).

---

## 5. Quiescence search

**The problem:** if the search stops at a fixed depth and evaluates immediately, it may stop in the middle of an
exchange, for example just after capturing a knight that the opponent can capture back on the next ply. The score is then
badly wrong (the horizon effect). `quiesce` fixes this: when the depth is exhausted it does not evaluate right away, but:

1. Computes `stand`, the score of this position from the net (or the material eval if there is no net), standing for the
   score if the side to move "captures nothing further". It is used as a lower bound for the node.
2. If `stand >= beta`, cuts immediately.
3. Raises `alpha` to at least `stand`.
4. Tries only **captures and promotions**, calling `quiesce` recursively, with **delta pruning** (section 7) cutting
   captures that cannot bring the score up to alpha.
5. Continues until no captures are left; the position is then considered "quiet".

Evaluation by the net therefore mostly happens on quiet positions, which matches datagen, which stores only quiet
positions.

---

## 6. Move ordering

`move_score` scores moves so they can be sorted from highest to lowest before being tried (computed once per move, then a
stable sort):

| Order | Kind of move | Sort score |
|---|---|---:|
| 1 | The move stored in the transposition table (the best move found earlier in this position) | 30,000 |
| 2 | Capture | `10,000 + 10 x value of captured piece - value of capturing piece` (MVV-LVA: take expensive pieces with cheap ones first) |
| 3 | Promotion | `+9,000` |
| 4 | Killer move 1 / 2 of that ply | 8,000 / 7,000 |
| 5 | Other quiet moves | History value / 8 (may be negative) |

- **Killer moves:** two quiet moves per ply that just caused a beta cutoff at a sibling node.
- **History heuristic:** a `[side][from][to]` table of `i16` (16 KB). A move that causes a cutoff gets a bonus of depth^2
  (at most 400); quiet moves tried before it that did not cut off are penalised. A gravity formula keeps values within
  ±16,384.
- **At the root:** the best move of the previous iterative-deepening iteration goes first; the others keep their order.

Piece values used for ordering: pawn 100, knight 320, bishop 330, rook 500, queen 900, king 0.

Note: `is_capture` checks whether the destination square holds an opponent piece, so it **does not count en passant** as a
capture. As a result en passant is not tried in `quiesce` and is ordered as an ordinary quiet move in `negamax`. Its
effect on strength has not been tested, and it does not affect correctness, because `legal_moves` still generates the
move according to the rules.

---

## 7. Pruning, reductions and extensions

All of these are in `negamax_node` (except delta pruning, which is in `quiesce`). Measured results for each are in
[EVALUATION.md](EVALUATION.md), section 7.

| Technique | Version | What it does | Conditions / values |
|---|---|---|---|
| **Repetition detection** | s2 | `Searcher` stores hashes of the positions played (the game history from the UCI `position ... moves` plus the current search path). A position that has occurred once before counts as a draw (0) | Within the window allowed by the halfmove clock |
| **Move ordering** | s3 | Killers, history and the best move at the root (section 6) | |
| **Null-move pruning** | s4 | If "passing" and searching shallower (R = 2) still reaches beta, cut the branch | depth >= 3, not in check, side has a piece other than pawns/king (avoids zugzwang), beta is not a mate score, not twice in a row |
| **Late move reductions (LMR)** | s5 | A quiet move that is not a killer and does not give check is searched one ply shallower first; re-searched at full depth only if it beats alpha | Third move onward (index >= 2), depth >= 3; reduce by 2 plies when index >= 5 and depth >= 5 |
| **Transposition table (TT)** | s6 | Remembers the result of positions already searched: cuts branches when the stored depth is sufficient, and uses the stored move as the first move | 64 KB (UCI `Hash` in KiB, 0 = off), 8-byte entries, 2 entries per bucket, 16-bit key check, stores move/score/depth/bound type (exact/lower/upper); mate scores are stored relative to the node; rebuilt for each `go` |
| **Futility pruning** | s7 | Near the leaves, if the static eval plus a margin is still below alpha, skip quiet non-checking moves | depth <= 2, margin 150 per ply, not in check, alpha is not a mate score; the first move is never skipped |
| **Delta pruning** | s8 | In quiescence, if `stand` plus the value of the captured piece plus a margin is still below alpha, skip that capture | margin 200, not in check, not a promotion, en passant counts as a pawn |
| **Check extension** | s9 | A move that gives check is searched one ply deeper | ply < 32 and only for moves that did not go through LMR; not applied to root moves |
| **SEE** (static exchange evaluation) | s10 | Computes the result of a chain of captures on the captured square (the least valuable attacker captures first; either side may stop). Used in two places: (1) move ordering: captures with SEE < 0 are tried after killers and quiet moves; (2) quiescence: captures with SEE < 0 are skipped | Not in check, not a promotion (in quiescence); a capture of a piece worth at least the capturer needs no SEE (the result is never negative); en passant does not go through SEE |
| **Reverse futility pruning** | s11 | Near the leaves, if the static eval minus a margin is still above beta, treat the node as a fail-high and return that value without searching | depth <= 3, margin 80 per ply, not in check, not the root, beta is not a mate score |

Tried and **not accepted**:

- **PVS**: tried three times (before the TT, after the TT, and after SEE/s11); it failed the rule all three times.
- **Aspiration window**: at the root with delta 100 it gave about +6 at 10k and +21 at 50k over 1,200 games and failed at
  10k (EVALUATION.md, section 7.7).
- **Logarithmic LMR** (reduction `ilog2(depth) * ilog2(index) / 2`): +12 ± 22 at 10k, -9 ± 23 at 50k (section 7.8).
- **Late move pruning**: -122 ± 27 at 10k, -3 ± 24 at 50k (section 7.9).
- **Razoring** (depth 2 or 3, margins 250 to 400): +1.7 to +3.5 Elo at 10k, all within the error bar (section 7.10).

All margins and sizes above were tried once and not tuned systematically.

---

## 8. Node limit: strength control

Strength is controlled by `node_limit` (hard rule 6 in [`CLAUDE.md`](../CLAUDE.md)):

- Every entry into `negamax` (with depth remaining) or `quiesce` counts as one **node** (one position the search
  considers; unrelated to a neuron of the net).
- When the limit is reached the search stops and iterative deepening returns the result of the last completed depth.
- Fewer nodes means a shallower search and weaker play, with the same net.
- Set it over UCI with `setoption name Nodes value N` (default 20,000), or `go nodes N` for one move.

Each node level has been converted to a relative Elo (the ladder); see [EVALUATION.md](EVALUATION.md), section 5.

**Caution:** nodes per second differ between search versions (some new techniques make each node more expensive), so
comparing versions at equal nodes does not tell you the result at equal time. Equal-time comparisons are in
[EVALUATION.md](EVALUATION.md), section 7.2.

---

## 9. Version history s1 to s11

Elo is the A/B match result at equal nodes against the previous version (`wyrd-iv` on both sides). The number of games
and details are in [EVALUATION.md](EVALUATION.md), section 7. The time is the time to search 3,000,000 nodes on the
development machine (lower is faster per node); timing error is about ±5%.

| Version | What was added | Elo at 10k nodes | Elo at 50k nodes | Speed per node vs previous | Extra RAM |
|---|---|---:|---:|---|---|
| s1 | negamax + alpha-beta + quiescence + iterative deepening | (base) | (base) | ~660 to 700 ms | |
| s2 | repetition detection | +44 | not measured | no difference | small (path hashes) |
| s3 | killers + history + best move at the root | +79 | +92 | no difference | ~17 KB |
| s4 | null-move pruning | +20 | +44 | not timed separately | 0 |
| s5 | late move reductions | +28 | +23 | ~13% slower | 0 |
| s6 | 64 KB transposition table | +52 | +125 | no difference | 64 KB |
| s7 | futility pruning | +25 | +37 | ~12% slower | 0 |
| s8 | delta pruning | +33 | +31 | ~12% slower (this figure is uncertain, see EVALUATION.md) | 0 |
| s9 | check extension | +53 | +31 | no difference | 0 |
| s10 | SEE in move ordering and quiescence | +97 (`wyrd-vi`) | +65 (`wyrd-vi`) | ~20 to 24% slower (from time per move in A/B) | 0 |
| s11 | reverse futility pruning | +40 (`wyrd-vii`) | +19 (does not pass at equal nodes) | ~13 to 14% faster (section 7.6) | 0 |

- At 1,000 nodes every step from s3 onward gives a result near zero (low node counts do not benefit from the new search).
- Per-version Elo values **cannot simply be added** (each was measured against the previous version).
- **At equal nodes s9 is about 29% slower per node than s6**, but at equal time s9 still clearly beats s6 (+92 ± 24 at
  the 50k level, +74 ± 26 at 10k). So s7 to s9 together are worth their speed cost (EVALUATION.md, section 7.2).
- s10 was measured with `wyrd-vi`, not `wyrd-iv`, so it cannot be compared directly with the other rows. At equal time it
  still beats s9 (+45 ± 25 at 10k, +30 ± 25 at 50k; EVALUATION.md, section 7.5).
- s11 does not pass at 50k at equal nodes but is faster per node, so it was measured at equal time: +62 ± 24 (10k) and
  +60 ± 24 (50k) (EVALUATION.md, section 7.6).
- **Implementation speed (2026-12-01)**, with the search unchanged: fat LTO, fixed-size accumulators, stack move lists and
  one fused accumulator update made the same search about 1.55x faster per node (3.3M to 5.1M nodes/s on the development
  machine). Moves, scores and node counts were identical to before at 50k, 300k and 1M nodes. This changes how many
  nodes fit in a given time, not what a given node limit plays.
- PVS was tried and not accepted (EVALUATION.md, section 7.3).

---

## 10. What is missing

From the current code the following do not exist (this list records the state; it is not a committed plan, see
[ROADMAP.md](ROADMAP.md)):

- A transposition table that persists across moves (it is rebuilt at every `go`).
- Detection of draws by insufficient material (for example king against king).
- Time-based search (time management); only a node limit exists today.
- Allocation-free search for firmware: move lists and accumulators no longer allocate, but the board is still cloned per
  move and the game history is a `Vec`, so the search is not yet usable as it is in a `no_std` firmware.
