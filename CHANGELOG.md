# Changelog

All notable changes to Wyrdmate are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). There are no tagged releases yet, so everything is listed under
"Unreleased" by date. Strength figures are Elo against the previous version of the project itself, with error margins;
the details and caveats are in [`docs/EVALUATION.md`](docs/EVALUATION.md).

## [Unreleased]

### 2026-12-01

#### Changed

- The engine is about 1.55x faster per node (3.3M to 5.1M nodes/s on the development machine) with **identical play**:
  fat LTO and one codegen unit in the release profile, fixed-size NNUE accumulators (no allocation per node), stack move
  lists with the end-of-game check merged into move generation, and one fused accumulator update per move. Moves, scores
  and node counts were identical at 50k, 300k and 1M nodes (`docs/EVALUATION.md`, section 7.11).
- The engine rejects nets with a hidden size above 128 with an error (`MAX_HIDDEN`).
- Documentation rewritten in English; the Thai originals moved to `docs/th/`.

#### Added

- `engine/examples/bench.rs`: fixed-node speed benchmark and result fingerprint.
- `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md` and this changelog.

#### Tried, not accepted

- Razoring (depth 2 to 3, margins 250 to 400): +1.7 to +3.5 Elo at 10k nodes, all within the error bar
  (`docs/EVALUATION.md`, section 7.10).
- Accumulator stack indexed by ply, `panic = "abort"`, and `target-cpu=native`: gains within noise, not kept.

### 2026-11-21

#### Added

- Nets `wyrd-viii`, `wyrd-ix`, `wyrd-1`, `wyrd-1-i` and `wyrd-1-ii` (numbering restarted at `wyrd-1`, D-013). The current net
  is `wyrd-1-ii`: about +40 / +51 Elo against `wyrd-1-i` at 10k / 50k nodes (average of two training runs about +29 / +45).
- Search s10 (static exchange evaluation, +97 / +65 Elo at equal nodes) and s11 (reverse futility pruning, +62 / +60 Elo at
  equal time).
- Decision D-012: `wdl 0.1` in the training target (0.0 gave -9 / -12, 0.1 gave +57 / +80).
- `scripts/dedup.py`, `scripts/loop.ps1`, `scripts/sf_monitor.py`, and a `--host` option on the monitor pages.
- Ladder and Stockfish ruler re-measured with s11: the 51,200-node level is about Stockfish `UCI_Elo` 2290 (rough).

#### Tried, not accepted

- PVS (third attempt), aspiration windows, logarithmic LMR and late move pruning (`docs/EVALUATION.md`, sections 7.3, 7.7,
  7.8, 7.9).
- `wdl` 0.05 and 0.15 (no better than 0.1); training the same recipe twice varies by roughly 10 to 25 Elo.

### 2026-11-19 to 2026-11-20

#### Added

- Cargo workspace: `engine` (negamax, alpha-beta, quiescence, iterative deepening, UCI front end, NNUE inference with an
  incremental accumulator), `datagen` (self-play in the bullet text format) and `trainer` (bullet driver, `(768 -> 32) x 2 ->
  1`, int16 quantisation).
- Search versions s2 to s9: repetition detection, killer and history ordering, null-move pruning, late move reductions, a
  64 KB transposition table, futility pruning, delta pruning and check extension.
- Nets `wyrd-i` to `wyrd-vii`, each accepted only after an A/B match (hard rule 2) with a provenance record in
  `nets/RECORDS.md` (hard rule 1).
- The A/B match script `scripts/ab.ps1`, the ladder, the progress charts, the browser play page and a WebAssembly demo
  deployed to GitHub Pages.
