//! Speed benchmark and result fingerprint: fixed-node searches on a few positions.
//!
//! `cargo run --release -p wyrdmate-engine --example bench -- [net.bin] [nodes]`
//!
//! Prints one line per position (best move, score, nodes) and the total time. A speed-only change must
//! leave every printed move/score/node count identical; only the time may change.

use std::sync::Arc;
use std::time::Instant;
use wyrdmate_engine::{nnue::Network, Board, Searcher};

const FENS: [&str; 8] = [
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
    "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
    "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1",
    "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8",
    "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",
    "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1",
    "2r3k1/pp3ppp/2n1b3/3p4/3P4/2N1B3/PP3PPP/2R3K1 b - - 0 1",
];

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let net_path = args.get(1).map_or("nets/wyrd-1-ii.bin", String::as_str);
    let nodes: u64 = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(300_000);
    let net = Arc::new(Network::load(net_path).expect("net"));
    let start = Instant::now();
    let mut total = 0u64;
    for fen in FENS {
        let board: Board = fen.parse().expect("fen");
        let mut s = Searcher::new(nodes).with_net(net.clone());
        let r = s.search(&board, 64);
        total += s.nodes;
        match r {
            Some((mv, cp)) => println!("{mv} {cp} {}", s.nodes),
            None => println!("none 0 {}", s.nodes),
        }
    }
    let secs = start.elapsed().as_secs_f64();
    println!("total nodes {total}, {secs:.3} s, {:.0} nodes/s", total as f64 / secs);
}
