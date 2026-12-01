# Wyrdmate documentation

> Thai version: [th/README.md](th/README.md)

This is the index of the `docs/` directory. Pick a document by what you want to do.

| I want to | Read |
|---|---|
| Understand what a net is (hidden layer, weights, file format) | [NET.md](NET.md) |
| Get the overall design and its contracts | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Understand how the engine chooses a move | [SEARCH.md](SEARCH.md) |
| Build a new net | [TRAINING.md](TRAINING.md) |
| Test and decide whether a new version is stronger | [EVALUATION.md](EVALUATION.md) |
| Know what each file does | [STRUCTURE.md](STRUCTURE.md) |
| See the current status and remaining work | [ROADMAP.md](ROADMAP.md) |
| Look up a term | [GLOSSARY.md](GLOSSARY.md) |
| Know why a design decision was made | [decisions.md](decisions.md) |
| Check where each net came from | [`../nets/RECORDS.md`](../nets/RECORDS.md) |
| Contribute | [`../CONTRIBUTING.md`](../CONTRIBUTING.md) |

`progress/` holds the progress data and charts (`data.json` and the SVG charts generated from it by
`scripts/make-progress-svg.ps1`).

**New here?** Read in this order: [NET.md](NET.md), [SEARCH.md](SEARCH.md), [TRAINING.md](TRAINING.md),
[EVALUATION.md](EVALUATION.md).

## Documents outside this directory

- [`../README.md`](../README.md): the repository front page.
- [`../CLAUDE.md`](../CLAUDE.md): the project guide and hard rules (also read automatically by AI coding assistants).
  It is the reference for the rules; if any document disagrees with it, `CLAUDE.md` wins.
- [`../CONTRIBUTING.md`](../CONTRIBUTING.md), [`../CHANGELOG.md`](../CHANGELOG.md), [`../SECURITY.md`](../SECURITY.md),
  [`../CODE_OF_CONDUCT.md`](../CODE_OF_CONDUCT.md): community and project-process files.

## Languages

The English documents in this directory are the primary version. A Thai version of each document is kept in
[`th/`](th/README.md); it was the original text. When the two differ, the English text is authoritative.

## Writing guidelines

- Keep technical terms in English and use them consistently; the list is in [GLOSSARY.md](GLOSSARY.md).
- Every experimental result states the number of games and the error bar, and must agree with `nets/RECORDS.md`.
- Numbers that were not measured (estimates, hand calculations, anything not yet measured on a board) must say so.
- When a decision changes, add a new `D-xxx` entry to `decisions.md`; never rewrite an old one.
- When a file is added to the project, update `STRUCTURE.md` and the table in this file.
- Each fact should live in one place and be linked from elsewhere (measurements in EVALUATION.md, the shape of the
  net in NET.md).
