use std::env;

fn main() {
    let args: Vec<String> = env::args().collect();
    let overlay_id = args.get(1).map(|s| s.as_str()).unwrap_or("ov-wg-gpu-001");
    let replay_win: u64 = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(8192);
    let min_win: u64 = args.get(3).and_then(|s| s.parse().ok()).unwrap_or(1024);
    println!(
        "rust_replay_guard id={} replay_window={} min_window={} within_sla={}",
        overlay_id,
        replay_win,
        min_win,
        replay_win >= min_win
    );
}
