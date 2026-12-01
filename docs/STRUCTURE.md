# Project structure

> Thai version: [th/STRUCTURE.md](th/STRUCTURE.md)

What each file and directory does. This is written for human readers; [`CLAUDE.md`](../CLAUDE.md) is written for AI
coding assistants. The design overview and data flow are in [ARCHITECTURE.md](ARCHITECTURE.md); the list of
documents is in this directory's [README.md](README.md).

**Contents:** [1. Top level](#1-top-level) · [2. engine](#2-engine) · [3. datagen](#3-datagen) · [4. trainer](#4-trainer) ·
[5. firmware](#5-firmware) · [6. web](#6-web) · [7. scripts](#7-scripts) · [8. nets](#8-nets) ·
[9. Local files not in git](#9-local-files-not-in-git) · [10. Common commands](#10-common-commands)

---

## 1. Top level

| File | Purpose |
|---|---|
| `Cargo.toml` | Cargo workspace. Members: `engine`, `datagen`, `trainer`. `firmware` (built for an ESP32 target) and `web` (the engine as WebAssembly) are excluded. Also holds the release profile (fat LTO, one codegen unit) |
| `Cargo.lock` | Locks every dependency version, including the bullet commit, so builds are reproducible. Not edited by hand |
| `.gitignore` | Files that stay out of git (section 9) |
| `.github/workflows/pages.yml` | Builds `web/` and deploys it to GitHub Pages on a push that changes `web/`, `engine/`, `nets/` or `scripts/play.html` |
| `README.md` | Repository front page: overview, training results, how to try it over UCI |
| `LICENSE` | MIT licence |
| `CLAUDE.md` | Project guide and hard rules; loaded automatically by AI coding assistants |
| `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md` | Community and project-process files |
| `docs/` | All documentation; see [README.md](README.md). Thai versions are in `docs/th/` |

---

## 2. `engine/`

The `wyrdmate-engine` crate is the chess engine.

| File | Purpose |
|---|---|
| `Cargo.toml` | Declares the crate and its dependency on `cozy-chess` (legal move generation) |
| `src/lib.rs` | The core: `evaluate` (material eval), `Searcher` (the whole search, see [SEARCH.md](SEARCH.md)), `legal_moves`, `node_limit`, the transposition table, and the unit tests at the end of the file |
| `src/nnue.rs` | Reads the net file (`quantised.bin`) and computes scores with the same structure as the trainer ([NET.md](NET.md)). The accumulator is incremental (`accumulator_after`), with a test against a full recomputation |
| `src/main.rs` | UCI front end. Options: `Nodes` (strength), `EvalFile` (net file), `Hash` (TT size in KiB) |
| `examples/validate.rs` | Compares scores from a net with the scores stored in a data file; checks that the net is read correctly |
| `examples/book.rs` | Generates balanced random opening positions for A/B matches |
| `examples/bench.rs` | Fixed-node speed benchmark. It prints each position's best move, score and node count, so a speed-only change can be checked to leave results identical |

## 3. `datagen/`

The `wyrdmate-datagen` crate generates training data by self-play.

| File | Purpose |
|---|---|
| `Cargo.toml` | A crate that uses `wyrdmate-engine` |
| `src/main.rs` | Lets the engine play itself and writes lines `FEN \| score \| result`. Game rules and commands: [TRAINING.md](TRAINING.md), section 2 |

## 4. `trainer/`

The `wyrdmate-trainer` crate drives bullet.

| File | Purpose |
|---|---|
| `Cargo.toml` | Pulls `bullet_lib` from git, pinned to one commit (its API changes often). Feature `cuda` enables the NVIDIA GPU backend |
| `src/main.rs` | Defines the net shape `(768 -> H) x 2 -> 1` (H = hidden size, an argument, default 32) and the training schedule, then runs bullet. The output is a quantised net in `checkpoints/` |

## 5. `firmware/`

Code for the ESP32. **Skeleton only.** `Cargo.toml` is a crate separate from the workspace and `src/lib.rs` is an
empty `#![no_std]` library. The plan is in [ROADMAP.md](ROADMAP.md).

## 6. `web/`

The engine compiled to WebAssembly (`cdylib`, plain C ABI) for the browser page. The engine code is not changed for it.

| File | Purpose |
|---|---|
| `src/lib.rs`, `Cargo.toml` | The WebAssembly wrapper around the engine |
| `backend.js` | The JavaScript side that calls the wasm module |
| `build.ps1`, `build.sh` | Build `web/dist` (wasm, nets and the play page). `build.sh` is used by GitHub Actions |
| `README.md` | Details and limits of the web demo |

`web/dist/` is not in git; run `build.ps1` again whenever there is a new net or engine.

## 7. `scripts/`

| File | Purpose |
|---|---|
| `ab.ps1` | Runs the complete A/B match procedure ([EVALUATION.md](EVALUATION.md), section 3) |
| `sf_monitor.py` | Local web page (`python scripts/sf_monitor.py`, then open http://localhost:8766) that shows the progress of the Stockfish gauntlet from `logs/sf-gauntlet-w1.txt`, read-only |
| `monitor.py` | Local web page (`python scripts/monitor.py`, then open http://localhost:8765) that shows the progress of datagen, training and A/B matches from log files, read-only. Pages: `/datagen`, `/train`, `/match` |
| `make-progress-svg.ps1` | Builds the charts in `docs/progress/` from `data.json` |
| `dedup.py` | Removes repeated positions from datagen output (used to make the data for `wyrd-1`) |
| `loop.ps1` | Repeats self-play, training and a match against the current net; stops after two failed rounds in a row. It never writes to `nets/` or git; accepting a net is the owner's decision |
| `play.py`, `play.html` | Local page for playing against the engine (engine vs engine too). `play.html` is the same page `web/` uses |
| `pgn-viewer.html` | Opens a PGN from fastchess to replay games |

## 8. `nets/`

| File | Purpose |
|---|---|
| `wyrd-i.bin` | The round 1 net, kept only as the data player for round 2 (it did not pass the strength rule) |
| `wyrd-ii.bin` to `wyrd-v.bin` | Rounds 2 to 5, accepted (older, kept for comparison) |
| `wyrd-vi.bin` | Round 6 (previous, kept for comparison) |
| `wyrd-vii.bin` | Round 7 (previous, kept for comparison) |
| `wyrd-viii.bin` | Round 8 (previous, kept for comparison) |
| `wyrd-ix.bin` | Round 9 (previous, kept for comparison) |
| `wyrd-1.bin` | Round 9 data with repeated positions removed; numbering restarted (D-013) |
| `wyrd-1-i.bin` | Round 10: more data per round (42,000 games), repeated positions removed |
| `wyrd-1-ii.bin` | Round 11: 11.75M deduplicated positions. **Current** (default of the web demo and `play.py`) |
| `RECORDS.md` | Provenance of every net and of the experiments that failed (hard rule 1) |
| `.gitkeep` | An empty file from when the directory was empty |

Match results for each net are in [EVALUATION.md](EVALUATION.md), section 8.

## 9. Local files not in git

| Directory / file | What it is |
|---|---|
| `data/` | Training data (`.txt` from datagen and converted `.data`) and opening books. Regenerable from the seeds recorded in `nets/RECORDS.md` |
| `target/`, `web/target/`, `web/dist/` | Build output; safe to delete at any time |
| `checkpoints/` | Nets during training. Only nets that pass the rule are copied to `nets/` |
| `logs/` | Logs, PGNs and `.meta.json` files from A/B matches and ladders |
| `tools/` | fastchess, Stockfish, and the engine binaries that `ab.ps1` built |
| `config.json` | A file fastchess creates in the directory it runs from |
| `__pycache__/`, `*.pyc` | Python caches |

## 10. Common commands

```bash
cargo test -p wyrdmate-engine                                           # test the engine
cargo run --release -p wyrdmate-engine --example bench                  # speed benchmark and result fingerprint
cargo run --release -p wyrdmate-datagen -- 1000 5000 1 data/a.txt       # generate 1,000 games of data
cargo run --release -p wyrdmate-trainer --features cuda -- data/a.data  # train (needs CUDA)
powershell -File scripts/ab.ps1 -Net nets/wyrd-1.bin -OldNet nets/wyrd-ix.bin   # A/B match
python scripts/monitor.py                                               # progress page
```

The current status of the project is in [ROADMAP.md](ROADMAP.md).
