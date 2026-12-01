# Contributing to Wyrdmate

Thank you for your interest. Wyrdmate is a small chess engine with a tiny NNUE evaluation, aimed at ESP32-class boards.
Contributions of code, measurements, documentation and bug reports are welcome.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). To report a security problem, see
[SECURITY.md](SECURITY.md) instead of opening a public issue.

## Before you start

- Read [`CLAUDE.md`](CLAUDE.md). It holds the project's **hard rules** and compatibility surfaces, and it is the
  authoritative guide. The rules below summarise the ones that affect contributors most.
- Read [`docs/README.md`](docs/README.md) for the documentation index and [`docs/STRUCTURE.md`](docs/STRUCTURE.md) for what
  every file does. Design decisions are recorded in [`docs/decisions.md`](docs/decisions.md); please do not reopen one
  without new evidence.
- For anything larger than a small fix, open an issue first so the approach can be agreed.

## Hard rules in brief

1. **Reproducible nets.** A net committed to `nets/` needs a record in `nets/RECORDS.md`: the git commit, the trainer
   arguments and bullet revision, and the data (seeds, nodes, number of games).
2. **No merge without a match.** A new net or a search change replaces the old one only after hundreds of games show a
   gain beyond the error bar (the lower bound of the Elo must be above 0). A lower training loss proves nothing. The
   procedure is in [`docs/EVALUATION.md`](docs/EVALUATION.md); `scripts/ab.ps1` runs it.
3. **No data or checkpoints in git.** `data/`, `checkpoints/`, `target/` and `*.binpack` are ignored. Only small quantised
   nets are committed.
4. **bullet is pinned to a git revision**, never crates.io. Bumping it is a deliberate change.
5. **Firmware stays `no_std` and within the RAM budget.**
6. **Strength is a feature.** Strength is limited by an explicit, documented node limit, never by hidden handicaps.
7. **Honest results.** Report failing tests, unverified steps and skipped checks as they are, including experiments that
   did not work. Failed experiments are recorded in `docs/EVALUATION.md` and `nets/RECORDS.md`.

## Development setup

You need Rust (stable). Training additionally needs an NVIDIA GPU and the CUDA Toolkit; playing, data generation and the
tests do not.

```bash
cargo test -p wyrdmate-engine                 # fast loop while iterating
cargo check                                   # the whole workspace (firmware and web are excluded)
cargo fmt --check && cargo clippy --workspace # when touching Rust
```

A change that only makes the engine faster must leave its play unchanged. Check it with the fixed-node benchmark, which
prints each position's move, score and node count:

```bash
cargo run --release -p wyrdmate-engine --example bench -- nets/wyrd-1-ii.bin 1000000
```

The output (everything except the time line) must be identical before and after the change.

## Search and net changes

A change that alters play needs an A/B match against the current version:

```powershell
powershell -File scripts/ab.ps1 -New HEAD -Old <ref> -Net nets/wyrd-1-ii.bin
```

- Use at least 600 games per node level (10,000 and 50,000 are the usual levels).
- Search techniques that run faster or slower per node also need a match at equal time (see
  [`docs/EVALUATION.md`](docs/EVALUATION.md), sections 7.2 and 7.6).
- Do not play more games than the opening book has positions; use another book and pool the independent sets.
- Record the result, **including a failure**, in `docs/EVALUATION.md`, and add a row to `docs/progress/data.json` followed
  by `powershell -File scripts/make-progress-svg.ps1`.

## Pull requests

- Keep each change focused. No unrelated refactors, renames or reformatting.
- Add or update tests for behaviour changes. The engine's tests are the highest-value tests in the project; never weaken
  them.
- Update the matching documentation: `docs/STRUCTURE.md` when files are added, and a **new** `D-xxx` entry in
  `docs/decisions.md` when a decision changes (never rewrite an old entry).
- Documentation is written in English. If you change a document that has a Thai copy in `docs/th/`, say so in the pull
  request; the English text is authoritative.
- Commit messages are short and imperative ("Add razoring result to EVALUATION"). Do not add `Co-Authored-By` or other
  attribution trailers.
- Never commit secrets, tokens, large data files or training checkpoints.
- Do not push generated build output (`target/`, `web/dist/`).

## Reporting bugs

Please include the engine commit, the net file, the UCI options you set (`Nodes`, `EvalFile`, `Hash`), the position (FEN or
move list) and what you expected. For strength questions, include the number of games and the error bar.
