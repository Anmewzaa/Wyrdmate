# Glossary

> Thai version: [th/GLOSSARY.md](th/GLOSSARY.md)

Technical terms used in the project, in alphabetical order.

| Term | Meaning |
|---|---|
| **A/B match** | A match between a new engine version and the old one at the same node limit, to decide whether to accept the new one ([EVALUATION.md](EVALUATION.md)) |
| **accumulator** | The hidden layer's sums of weights before the activation function, for the current position. In an NNUE only the part touched by the moved pieces is updated (incremental update) ([NET.md](NET.md), section 5) |
| **activation function** | A function applied to a neuron's result so the net can capture non-linear relationships. Here it is SCReLU |
| **alpha-beta** | A pruning technique that skips moves that cannot be chosen; same result as full minimax ([SEARCH.md](SEARCH.md), section 4) |
| **bias** | A constant added in each neuron and in the output; learned like the weights |
| **batch / superbatch** | A batch is a chunk of data (16,384 positions) used for one weight update. A superbatch is a group of batches after which a checkpoint is saved |
| **beta cutoff** | Stopping the remaining moves at a node when a move scores at least beta |
| **bullet** | The NNUE training library the project uses, pinned to a git revision (D-002) |
| **capacity** | How much knowledge a net can store; depends on its number of weights (hidden size) |
| **centipawn (cp)** | The unit of score; 100 cp is roughly one pawn of advantage |
| **check extension** | Search one ply deeper when a move gives check (s9) |
| **checkpoint** | A saved state of training, kept in `checkpoints/` (not in git) |
| **cozy-chess** | The legal-move generation library (D-004) |
| **datagen** | The program that generates training data by self-play |
| **delta pruning** | In quiescence, skip a capture that cannot reach alpha even if the piece is won (s8) |
| **depth / ply** | Depth is how deep the search goes. A ply is one move by one side |
| **Elo** | A measure of strength difference from match results; 0 means equal. In this project it is a **relative** figure, not a standard Elo |
| **error bar (±)** | The margin of error of a measured Elo; it narrows with more (independent) games |
| **evaluation** | Scoring a position. In this engine it is done by the net (or by the material eval when there is no net) |
| **fastchess** | The program that runs matches between engines in A/B matches |
| **feature** | One input value of the net; here "is there a piece of this type and colour on this square" (768 of them) |
| **FEN** | The standard text format that describes a position |
| **firmware** | The code that runs on an ESP32 (`no_std`); a skeleton only |
| **futility pruning** | Near the leaves, skip a quiet move when score plus a margin is still below alpha (s7) |
| **hidden layer** | The middle layer of a net between input and output. Each neuron detects one pattern on the board. Ours has one layer of 32 neurons ([NET.md](NET.md), section 4) |
| **hidden size** | The number of neurons in the hidden layer (currently 32); this is what "net size" means |
| **input layer / output layer** | The input layer (768 values) and the output layer (one score) |
| **iterative deepening** | Search depth 1, 2, 3, and so on, so a usable result always exists when nodes run out |
| **killer move / history heuristic** | Move ordering techniques that remember quiet moves that caused cutoffs |
| **ladder** | A table of engine strength at different node limits, measured by round-robin matches ([EVALUATION.md](EVALUATION.md), section 5) |
| **late move reductions (LMR)** | Search moves late in the order at reduced depth first, and re-search at full depth if they beat alpha (s5) |
| **loss** | How far the net's output is from the target; lower means closer. **It cannot be compared across datasets**, and a low loss does not mean it plays well |
| **material eval** | An evaluation that only counts piece values (pawn 100, queen 900, and so on); used as a baseline |
| **move ordering** | Sorting moves before trying them; the earlier the good moves, the more pruning ([SEARCH.md](SEARCH.md), section 6) |
| **MVV-LVA** | Most Valuable Victim, Least Valuable Attacker: try captures of valuable pieces by cheap pieces first |
| **negamax** | A form of minimax that uses one function for both sides |
| **net** | The trained NNUE weights file (`nets/*.bin`), and the position evaluator that uses those weights ([NET.md](NET.md)) |
| **neuron** | One unit in the hidden layer: sums its inputs with weights plus a bias, then applies the activation function |
| **NNUE** | Efficiently Updatable Neural Network: a small net that can be updated quickly when only a few pieces move |
| **node / node limit** | A node is one position the search considers (unrelated to a neuron). The node limit is the maximum per move and is used to control strength |
| **null-move pruning** | Try "passing" and search shallowly; if the score still reaches beta, cut the branch (s4) |
| **overfitting** | The net memorises training examples instead of learning patterns, so it does poorly on new positions |
| **perspective (STM / NTM)** | The net's two views: the side to move and the side not to move |
| **pruning** | Not searching some branches in order to save nodes |
| **quantisation** | Rounding floating-point weights to integers (`i16`) so the file is small and the net runs on a microcontroller |
| **quiescence search** | Continue searching only captures and promotions until the position is quiet, then evaluate ([SEARCH.md](SEARCH.md), section 5) |
| **repetition detection** | Detect repeated positions and count them as a draw (s2) |
| **reverse futility pruning (RFP)** | Near the leaves, if eval minus a margin is still above beta, cut the node as a fail-high (s11) |
| **round** | One turn of the loop: datagen, training, A/B match |
| **SCReLU** | The activation function `clamp(x, 0, QA)^2` |
| **SEE** | Static Exchange Evaluation: computes the result of a chain of captures on one square without searching; used to order moves and prune losing captures (s10) ([SEARCH.md](SEARCH.md), section 7) |
| **search** | Trying moves several plies ahead to choose the best one ([SEARCH.md](SEARCH.md)) |
| **self-play** | Letting the engine play against itself to generate data |
| **training** | Adjusting weights so the net's score gets closer to the target ([TRAINING.md](TRAINING.md)) |
| **transposition table (TT)** | A table remembering the results of positions already searched; used to cut branches and to pick the first move (s6) |
| **UCI** | Universal Chess Interface, the protocol chess programs use to talk to each other |
| **wdl** | The weight given to the real game result (loss/draw/win) in the training target; 0.0 uses the engine's score only. 0.1 has been used since round 8 under D-012 (0.0 before, under D-010) |
| **weights** | The learned numbers of the net: all of the "knowledge" stored in the `.bin` file, fixed during play |
