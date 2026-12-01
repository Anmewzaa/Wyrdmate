# Status and roadmap

> Thai version: [th/ROADMAP.md](th/ROADMAP.md)

Project status as of the latest measurements (2026-11-21), plus the speed work of 2026-12-01. When the status changes,
update both this file and [`CLAUDE.md`](../CLAUDE.md).

## 1. Done

| Item | Status |
|---|---|
| Engine | Search s1 to s11, UCI, node limit ([SEARCH.md](SEARCH.md)). About 1.55x faster per node since 2026-12-01 with identical results (fat LTO, fixed-size accumulators, stack move lists, fused accumulator update) |
| Net inference | NNUE with an incremental accumulator ([NET.md](NET.md)) |
| Datagen and trainer | Self-play, and training with bullet on a GPU ([TRAINING.md](TRAINING.md)) |
| Twelve nets | `wyrd-i` (data player only) to `wyrd-ix`, then numbering restarts at `wyrd-1`, `wyrd-1-i` and `wyrd-1-ii`. **The current net is `wyrd-1-ii`**: about +40 / +51 Elo against `wyrd-1-i` at 10k / 50k nodes from round 11 data; gains are shrinking and the average of two training runs is about +29 / +45 ([EVALUATION.md](EVALUATION.md), section 8.6). `wyrd-1-i`: about +74 / +71 Elo against `wyrd-1` at 10k / 50k (section 8.5). `wyrd-1`: about +62 / +53 Elo against `wyrd-ix` (the same data with repeated positions removed, D-013) |
| Measurement tools | `ab.ps1` (A/B, equal time), the ladder, the Stockfish ruler, the `monitor.py` pages ([EVALUATION.md](EVALUATION.md)) |
| Web demo | `web/` and GitHub Pages, defaulting to `wyrd-1-ii` |
| Current ladder | Re-measured with `wyrd-1-i` and s11 (2026-11-21): 51,200 nodes = +516 Elo over 1,600 nodes (`wyrd-1`: +564). Against Stockfish: 51,200 nodes is about `UCI_Elo` 2290, a rough figure near the top of the tested range of 2300 ([EVALUATION.md](EVALUATION.md), section 6.1) |

Gain per round: +115, +81, +31, +64, +47, +34 Elo. Round 8 with `wdl` 0.0 gave -9 / -12 and was not accepted, while
`wdl` 0.1 gave +57 / +80 and was accepted as `wyrd-viii` ([EVALUATION.md](EVALUATION.md), section 8.3). Round 9 gave
`wyrd-ix` at about +25. (Round 7 was tried three times: `r7a` and `r7b` were not accepted; `r7c`, which used data from
s10, was accepted as `wyrd-vii`; see [TRAINING.md](TRAINING.md), section 5.)

## 2. Remaining work

| # | Task | Status | Notes |
|---:|---|---|---|
| 1 | Hidden size (16, 64, 128 against 32) | **Done** | A bigger net is not worth it at equal time, so 32 stays ([EVALUATION.md](EVALUATION.md), section 8.1). Multiple hidden layers and finer features are untested |
| 2 | Further search work | Open | Tuning the futility and delta margins did not help (section 7.4). Reverse futility pruning is done (s11: +62 / +60 Elo at equal time, section 7.6). SEE is done (s10: +97 / +65 Elo at equal nodes, +45 / +30 at equal time, section 7.5). A third PVS attempt and aspiration windows were not accepted (7.3, 7.7). A logarithmic LMR (7.8), late move pruning (7.9) and razoring (7.10) were not accepted. Remaining: TT across games, SEE thresholds, tuning LMR ([SEARCH.md](SEARCH.md), section 10) |
| 3 | Higher-quality datagen | **Done** | 20,000 nodes per move (`r7b`) gave +22 / +14 Elo at 10k / 50k and failed the rule (section 8.2). More data per round helps (round 10: 42,000 games gave `wyrd-1-i`, about +74 / +71 Elo, section 8.5) |
| 4 | Distillation | Not started | Train a bigger net of our own as a teacher for the small net (still self-play based; provenance must be recorded under hard rule 1) |
| 5 | Smarter input features (for example king buckets) | Not started | Trades off against RAM |
| 6 | Re-measure against Stockfish | **Done** | `wyrd-1` and s11 ([EVALUATION.md](EVALUATION.md), section 6.1). To measure further, raise `UCI_Elo` above 2300, since 51,200 nodes is close to the ceiling |
| 7 | **`no_std` firmware** | **Deferred: no ESP32 board yet** | See section 3 |

On task 3: higher-quality data (more nodes per move) did not help enough to pass the rule, but more data did (round 10),
so the self-play loop is not exhausted. The suggested order from here: more search work (task 2), or the firmware.

## 3. Firmware (deferred)

There is no ESP32 board yet and the target chip has not been chosen. Speed, RAM and time per move on the board can only
be measured with a real board; until then every such figure is an estimate.

**What can be done first without a board:**

- Change the search to avoid `Vec` and board clones per node (game history hashes, `tried_quiet`, move lists) in favour
  of fixed-size buffers. The results must stay the same (existing tests pass and the A/B match does not lose). Move
  lists and accumulators are already fixed-size; the history and the per-move board copy remain.
- Check that the search and eval parts of the engine build as `no_std` for an ESP32 target (`cargo check`).

**Firmware requirements (hard rule 5):**

- `#![no_std]`, outside the workspace (built separately for the ESP32 target).
- `i16` / `i8` weights and an incremental accumulator.
- No memory allocation in the search hot path.
- Results must match the PC engine for every position before going on a board (use `examples/validate.rs` as a guide).
- Embed the net with `include_bytes!` and flash a version tag with it (D-007, D-008).
- The RAM budget has to be counted: net 49 KB, TT 64 KB, history 16 KB, accumulator under 1 KB, out of about 520 KB.
- When a board exists: choose the chip (ESP32-C3/C6 are RISC-V and easier to set up; the original ESP32 is Xtensa and
  needs `espup`), then measure real nodes per second to set the `node_limit` that gives the right time per move. The
  engine also needs time management (today it can only limit nodes).

## 4. Risks and notes

- Nothing has run on a real board.
- `wdl` was reconsidered (D-012): 0.1 is much better than 0.0, but 0.05 and 0.15 were also tried (section 8.4: no better
  than 0.1), and retraining the same recipe varies by roughly +13 to +27 Elo against `wyrd-1`, so nets that differ by
  less than about 25 Elo cannot be compared from a single training run.
- Every measurement is against earlier versions of the project itself; the Stockfish comparison is a rough estimate.
- The gain per training round is shrinking. Net size is not the bottleneck (section 8.1); what remains is data quality
  (task 3 addresses this), which is still a hypothesis.
