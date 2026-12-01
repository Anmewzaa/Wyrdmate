# Net: the position evaluator

> Thai version: [th/NET.md](th/NET.md)

This document explains what a **net** is, how it works and what its file format is. It is written for readers with no
background in neural networks. For how a net is built, see [TRAINING.md](TRAINING.md); for how to decide whether a new
net is better, see [EVALUATION.md](EVALUATION.md).

**Contents:** [1. What a net does](#1-what-a-net-does) · [2. Structure](#2-structure) ·
[3. Neurons and weights](#3-neurons-and-weights) · [4. Why a hidden layer](#4-why-a-hidden-layer) ·
[5. NNUE](#5-nnue-why-it-is-fast-enough-for-an-esp32) · [6. Hidden size](#6-hidden-size) ·
[7. Input features](#7-input-features) · [8. Quantisation](#8-quantisation) · [9. File format](#9-the-quantisedbin-file-format) ·
[10. Current state](#10-current-state)

---

## 1. What a net does

A chess engine has to answer one question over and over: **"in this position, who is better, and by how much?"** The
answer is called the evaluation. It is a number in centipawns (cp), where 100 cp is roughly one pawn of advantage, from
the point of view of the side to move.

There are two ways to produce the score:

| Method | Description |
|---|---|
| **Material eval** | Hand-written rules, for example queen = 900 and pawn = 100, summed up. Crude: it cannot see where the pieces stand |
| **Net** | A small program that **learns** how to score from millions of example positions instead of following hand-written rules |

The net **does not choose moves**. The work is divided like this:

| Part | Job |
|---|---|
| **Search** | Tries every possible move, looks several plies ahead and picks the move that leads to the best outcome ([SEARCH.md](SEARCH.md)) |
| **Net** | Scores the "end position" that the search reaches |

For example, the search tries a queen capturing a piece and then explores how the opponent can answer several levels
deep. At the end it calls the net to score the position, and picks the move whose end position scores best for our side
(assuming the opponent plays best). Choosing a move from the immediate score alone, with no lookahead, is easy to fool:
a queen capturing a pawn looks good but is lost on the next ply.

The rules of chess (which moves are legal) are in the `cozy-chess` library. The net does not know the rules; it only
knows which kinds of positions tend to be good or bad.

---

## 2. Structure

The structure used by every net today is `(768 -> 32) x 2 -> 1`.

```text
board -> input layer, 768 values (0/1) -> hidden layer, 32 neurons --+
(side to move's view)                                                +-> output layer -> 1 score
board -> input layer, 768 values (0/1) -> hidden layer, 32 neurons --+
(other side's view)
```

| Part | Size | Job |
|---|---|---|
| **Input layer** | 768 | The board as numbers: 6 piece types x 2 colours x 64 squares. Each value says "is there a piece of this type and colour on this square" (1 = yes, 0 = no) |
| **Hidden layer** | 32 | The middle layer. Each neuron detects one "pattern" on the board |
| **Output layer** | 1 | Combines the hidden layer results from both views into one score |
| **Perspective** | 2 | The board seen from the side to move (STM) and from the other side (NTM), using one shared set of hidden-layer weights |

A "layer" is one level of the network. "Net size" in this document means the **hidden size**: the number of neurons in
the hidden layer (currently 32).

---

## 3. Neurons and weights

One **neuron** in the hidden layer does three things:

1. Looks at all 768 values from the input layer.
2. Multiplies each by its **weight**, sums them, and adds a **bias** (a constant belonging to that neuron).
3. Passes the result through an **activation function** and sends it on.

Because the inputs are 0/1, the multiplication amounts to "add only the weights of the squares that have a piece on
them".

As an illustration, a neuron with high weights on "white king on g1" and "white pawns on f2, g2, h2" would have a high
value when it sees **a king that is safe behind a pawn wall**. (This is only to give an intuition; we have not checked
what any real neuron of ours detects.)

| Term | Meaning |
|---|---|
| **Weights** | **Learnable** numbers; all the net's "knowledge". Stored in the `.bin` file and **fixed** during play |
| **Bias** | A constant added in each neuron (and in the output); also learned |
| **Activation function** | Lets the net capture non-linear relationships. Here it is **SCReLU** = `clamp(x, 0, QA)^2` (limit the value to 0..QA, then square it) |

Weights are not written by a person. They start random and are adjusted a little at a time during **training** so that
the score the net predicts gets closer to the true value in the data. See [TRAINING.md](TRAINING.md).

---

## 4. Why a hidden layer

The hidden layer is where the net **builds its own concepts**. Each neuron is a "pattern detector" (a safe king, an
isolated pawn, pieces massed in the centre, and so on), and the output layer combines all the patterns into one score.
It is called "hidden" because it sits between input and output, and we cannot see directly what each neuron has learned.

Without a hidden layer, a net could only sum a weight per square, "this piece on this square is worth this much", which
is close to a material eval with piece-square tables. It cannot capture relationships between several pieces.

---

## 5. NNUE: why it is fast enough for an ESP32

**NNUE** (Efficiently Updatable Neural Network) is a special kind of net for chess engines. The input is 0/1 and each
move changes only one or two pieces, so the engine does not recompute the hidden layer for every position. It keeps the
pre-activation sums in an **accumulator** and **updates only the part that changed** (incremental update: subtract the
weights of the square a piece left, add the weights of the square it arrived on). This made the search about 30% faster
as measured. The incremental result equals a full recomputation of the board; there is a test in
`engine/src/nnue.rs`.

What is general and what is specific: the choice of size and activation function is basic to all neural networks;
"update only what changed" is the trick specific to NNUE.

---

## 6. Hidden size

Hidden size does not make training "compute better weights". It sets **how many weights the net has to store
knowledge in** (its capacity). Think of a notebook: training is the writing, and hidden size is the thickness of the
notebook.

The number of stored values is `768 x H + H + 2 x H + 1` (H = hidden size). File size follows from this formula, not
counting padding at the end of the file:

| H | Values | Approx. size | Note |
|---:|---:|---:|---|
| 16 | 12,337 | 24.7 KB | |
| **32** | 24,673 | **49.3 KB** | **In use** (the real file is 49,408 bytes with padding) |
| 64 | 49,345 | 98.7 KB | |
| 128 | 98,689 | 197.4 KB | Almost 40% of the ESP32's total SRAM (about 520 KB) |

**Bigger is not always better:**

| | Small hidden size | Large hidden size |
|---|---|---|
| Detail it can capture | Coarse; may miss patterns | Finer |
| File / RAM | Small | Grows in proportion |
| Speed | Fast | Slower (more computation per position) |
| Data needed | Less | More; with too little, it may overfit (memorise examples instead of learning patterns) |

Another route is to add **more hidden layers** (go deeper), which captures more complex patterns but is slower. Chess
NNUEs usually use a single large hidden layer for speed, and so does this project.

**Test result (2026-11-21):** nets with H = 16, 64 and 128 were trained against 32 on the same data
([EVALUATION.md](EVALUATION.md), section 8.1). Loss falls with size, but the Elo gain at equal nodes is small (about
+30 for H = 128), and at equal time nets larger than 32 are not worth it (H = 64 ties, H = 128 is worse). So **H = 32**
stays. Other sizes are trained with `wyrdmate-trainer ... <net_id> <hidden>` (argument 7). The engine accepts hidden
sizes up to 128 (`MAX_HIDDEN` in `engine/src/nnue.rs`; accumulators are fixed-size so they need no allocation) and
rejects larger nets with an error.
The shrinking gain per training round ([TRAINING.md](TRAINING.md), section 6) is therefore probably not because 32 is
too small; more likely it is the quality or variety of the data (still a hypothesis).

---

## 7. Input features

The conversion of a position into inputs must match bullet's `Chess768` exactly:

- The side to move's pieces count as "ours" (features 0 to 383); the other side's pieces are features 384 to 767.
- When Black is to move, the board is flipped vertically (`square ^ 56`).
- The second perspective (NTM) is the vertical flip with colours swapped.
- Feature index = `colour offset + 64 x piece type + square`.

---

## 8. Quantisation

Training uses floating-point weights, but the file that is actually used is rounded to `i16` integers so the file is
small and the net runs fast on a microcontroller. This is called **quantisation**.

| Constant | Value | Used for |
|---|---|---|
| `QA` | 255 | Hidden-layer weights and bias (`l0w`, `l0b`) |
| `QB` | 64 | Output-layer weights (`l1w`) |
| `QA x QB` | 16,320 | Output-layer bias (`l1b`) |
| `SCALE` | 400 | Converts the output to cp |

The formula in `engine/src/nnue.rs`:

```text
out = sum screlu(us[i]) * w[i] + sum screlu(them[i]) * w[H+i]
out = out / QA + l1b
score_cp = out * SCALE / (QA * QB)
```

---

## 9. The `quantised.bin` file format

A little-endian binary file of consecutive `i16` values:

| Order | Name | Size (number of i16) | Multiplier |
|---|---|---|---|
| 1 | `l0w`: hidden-layer weights (ordered by feature) | 768 x H | QA |
| 2 | `l0b`: hidden-layer bias | H | QA |
| 3 | `l1w`: output-layer weights | 2 x H | QB |
| 4 | `l1b`: output-layer bias | 1 | QA x QB |

bullet pads the file with zeros to a multiple of 64 bytes. The engine checks that the excess is under 32 values and
infers H from the file size. (Only H = 32 is used by accepted nets; the other sizes were used for the experiment in
section 6.) For H = 32 the real content is 49,346 bytes and the file is **49,408 bytes**.

**Memory budget on the board** (estimated from file size; not measured on a real board):

| Item | Approx. size |
|---|---|
| Net weights (can be read from flash) | 49 KB |
| Accumulator, 2 perspectives x 32 | under 1 KB |
| Total ESP32 SRAM | about 520 KB |

---

## 10. Current state

The accepted nets in `nets/` (`wyrd-i` to `wyrd-ix`, `wyrd-1`, `wyrd-1-i` and `wyrd-1-ii`) all share one structure
(H = 32). The provenance and match results of each are in [`../nets/RECORDS.md`](../nets/RECORDS.md).

Changing the structure (hidden size, layer count, features, `QA`/`QB`/`SCALE`) requires changing every side at once and
retraining: `trainer/src/main.rs`, `engine/src/nnue.rs` and `firmware/` (see [ARCHITECTURE.md](ARCHITECTURE.md),
section 5).
