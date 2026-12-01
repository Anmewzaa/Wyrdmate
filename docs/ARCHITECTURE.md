# Architecture

> Thai version: [th/ARCHITECTURE.md](th/ARCHITECTURE.md)

This document gives the design overview of Wyrdmate and the contracts that `trainer`, `engine` and `firmware` must
honour together. Details of the net are in [NET.md](NET.md); details of the search are in [SEARCH.md](SEARCH.md).

## 1. Purpose

Wyrdmate is a small chess program for ESP32-class boards. The goal is to **play sensibly and have an adjustable
strength** ("weak but clever"), not to be the strongest engine. Strength is controlled openly by a node limit
(`node_limit`); there is no hidden handicapping (hard rule 6 in [`CLAUDE.md`](../CLAUDE.md)).

## 2. Components

| Component | Location | Responsibility | Learned? |
|---|---|---|---|
| Chess rules | `cozy-chess` (external crate) | Legal move generation | No |
| Search | `engine/src/lib.rs` | Choose a move by looking ahead ([SEARCH.md](SEARCH.md)) | No |
| Evaluation (net) | `engine/src/nnue.rs` | Score a position with an NNUE ([NET.md](NET.md)) | **Yes** |
| UCI front end | `engine/src/main.rs` | Talk to external programs over UCI (options `Nodes`, `EvalFile`, `Hash`) | No |
| Data generator | `datagen/` | Self-play and recording of positions | No |
| Trainer | `trainer/` | Train the net with bullet | n/a |
| Firmware | `firmware/` | Run the NNUE on an ESP32 (`no_std`); skeleton only | n/a |
| Web demo | `web/` | The engine compiled to WebAssembly for the browser page ([`../web/README.md`](../web/README.md)) | n/a |

## 3. Data flow

```text
engine --(plays games)--> datagen --> data/*.txt --[bullet-utils]--> *.data
                                                                      |
firmware <--(embedded net)-- nets/ <-- checkpoints/ <-- trainer (bullet)
```

The development loop (D-005): self-play with a node limit, training, A/B match, and if the new net wins with
statistical significance it generates the data for the next round. The step-by-step procedure is in
[TRAINING.md](TRAINING.md) and the acceptance rule is in [EVALUATION.md](EVALUATION.md).

## 4. Search and strength control

- Algorithm: negamax with alpha-beta, quiescence search, iterative deepening, plus pruning and caching techniques
  (versions s1 to s11); see [SEARCH.md](SEARCH.md).
- `Searcher::new(node_limit)`: when the node count reaches the limit the search stops and returns the result of the
  last fully completed depth.
- The UCI option `Nodes` defaults to 20,000. `go nodes N` overrides it for a single move. **The engine has no time
  management yet**; strength can be limited by nodes only.
- Scores are in centipawns from the side to move's point of view. Mate is `MATE = 30000`.

Public API:

```rust
Searcher::new(node_limit).with_net(net).search(&board, max_depth) -> Option<(Move, cp)>
Searcher::with_history(hashes)    // optional: game history, for repetition detection
Searcher::with_tt_kb(kb)          // transposition table size (default 64 KB, 0 = off)
evaluate(&board) -> i32           // material eval (the baseline a net is compared with)
legal_moves(&board) -> Vec<Move>
```

## 5. Compatibility surfaces

Changing any of the following requires changing every side at once and retraining (see "Compatibility surfaces" in
[`CLAUDE.md`](../CLAUDE.md)):

1. The net shape in `trainer/src/main.rs`, `engine/src/nnue.rs` and `firmware/` (hidden size, layer count, features).
2. The constants `QA`, `QB` and `SCALE`.
3. The order and mapping of input features.
4. The datagen text format (`FEN | score | result`), which `bullet-utils convert --from text` reads.
5. The public API of `Searcher`, used by datagen, the UCI front end and `web/`.

## 6. Current limitations

- `firmware/` contains no working code and nothing has run on a board. Every memory and speed figure for the board is
  an estimate.
- The search no longer allocates per node for move lists or accumulators (fixed-size stack buffers), but it still
  clones the board per move. Firmware needs fixed buffers for the remaining history and the board copy as well.
- The transposition table (64 KB) and the history table (16 KB) count against the firmware RAM budget.
- Every measurement is against earlier versions of the project itself. The comparison with Stockfish uses a
  strength-limited Stockfish and is a rough figure, not a standard Elo ([EVALUATION.md](EVALUATION.md)).
