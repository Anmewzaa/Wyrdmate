# Security policy

## Supported versions

Wyrdmate has no tagged releases yet. Security fixes are made on the `master` branch, which is the only supported version.

## Scope

Wyrdmate is a chess engine, a data generator, a trainer driver and a WebAssembly demo. Reports of interest include:

- Memory-safety problems or panics reachable from untrusted input: a malformed net file (`EvalFile`), a malformed FEN or
  move list over UCI, or a malformed training-data line.
- Problems in the web demo (`web/`) that could affect people who open the hosted page.
- Secrets or tokens committed to the repository.

The engine reads nets and positions that the user supplies. A net file of the wrong size is rejected with an error; if you
find an input that makes the engine crash or misbehave, that is a bug worth reporting.

## Reporting a vulnerability

Please **do not open a public issue** for a security problem. Use GitHub's private vulnerability reporting for this
repository (the "Security" tab, then "Report a vulnerability"). If that is unavailable, contact the maintainer
([@Anmewzaa](https://github.com/Anmewzaa)) through their GitHub profile and ask for a private channel.

Please include the commit, how to reproduce the problem, and its impact. You can expect an acknowledgement, and we will say
what we plan to do. This is a volunteer project, so response times are best effort.

## Downloads and tools

The project documentation mentions external tools (fastchess, Stockfish, the CUDA Toolkit). Download them from their official
sources and verify signatures or checksums where they are published; `docs/EVALUATION.md` records the SHA256 of the
Stockfish build that was used.
