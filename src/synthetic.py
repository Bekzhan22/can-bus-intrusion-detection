"""
Generate a small *synthetic* CAN bus dataset in the same CSV format as the
HCRL Car-Hacking Dataset.

Why? The real dataset is large (~1 GB) and needs to be downloaded by hand.
The synthetic data lets you run the whole pipeline (preprocess -> train ->
evaluate) in a couple of minutes, e.g. to check that everything works in
Google Colab before using the real data.

Output format (one CAN frame per line, same as HCRL):
    Timestamp,CAN_ID,DLC,DATA0,...,DATA{DLC-1},Flag
where Flag is 'R' (regular / normal frame) or 'T' (injected / attack frame).

Usage:
    python src/synthetic.py --out data/synthetic --seconds 60
"""
import argparse
import os

import numpy as np

# A few "ECUs" that broadcast periodically: (CAN ID, period in seconds)
NORMAL_IDS = [
    (0x018F, 0.010), (0x0260, 0.010), (0x02A0, 0.010), (0x0316, 0.010),  # 0x316 = RPM
    (0x0329, 0.010), (0x0350, 0.020), (0x0370, 0.010), (0x043F, 0.010),  # 0x43F = gear
    (0x0440, 0.010), (0x04B0, 0.010), (0x04B1, 0.010), (0x0545, 0.010),
    (0x05A0, 0.100), (0x05F0, 0.020), (0x0690, 0.100), (0x02C0, 0.020),
]

ATTACKS = ["DoS", "Fuzzy", "gear", "RPM"]


def _normal_payload(can_id, step, rng):
    """Deterministic-ish payload: a rolling counter + slowly changing signals."""
    data = np.zeros(8, dtype=int)
    data[0] = (can_id * 7) % 256
    data[1] = (step % 16) << 4                      # rolling counter
    data[2] = int(128 + 60 * np.sin(step / 200.0 + can_id)) % 256
    data[3] = int(100 + 30 * np.cos(step / 350.0)) % 256
    data[4] = (can_id >> 3) % 256
    data[5] = rng.integers(0, 3)                    # tiny noise
    data[6] = 0
    data[7] = sum(data[:7]) % 256                   # checksum
    return data


def generate_normal(seconds, rng):
    frames = []  # (timestamp, id, dlc, data(list), flag)
    for can_id, period in NORMAL_IDS:
        jitter = rng.normal(0, period * 0.02, int(seconds / period))
        times = np.arange(0, seconds, period)[: len(jitter)] + jitter
        for step, t in enumerate(times):
            frames.append((t, can_id, 8, list(_normal_payload(can_id, step, rng)), "R"))
    return frames


def inject_attack(frames, attack, seconds, rng):
    """Add attack frames during several random intervals (like HCRL: 3-5 s bursts)."""
    attack_frames = []
    n_bursts = max(2, int(seconds / 15))
    for _ in range(n_bursts):
        start = rng.uniform(0, seconds - 5)
        dur = rng.uniform(3, 5)
        if attack == "DoS":          # highest-priority ID 0x000 flooded every 0.3 ms
            for t in np.arange(start, start + dur, 0.0003):
                attack_frames.append((t, 0x000, 8, [0] * 8, "T"))
        elif attack == "Fuzzy":      # random IDs and random data every 0.5 ms
            for t in np.arange(start, start + dur, 0.0005):
                attack_frames.append((t, int(rng.integers(0, 0x7FF)), 8,
                                      list(rng.integers(0, 256, 8)), "T"))
        elif attack == "gear":       # spoof gear ID with a fixed message every 1 ms
            payload = [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x06]
            for t in np.arange(start, start + dur, 0.001):
                attack_frames.append((t, 0x043F, 8, payload, "T"))
        elif attack == "RPM":        # spoof RPM ID with a fixed (impossible) value every 1 ms
            payload = [0x45, 0x29, 0x24, 0xFF, 0x29, 0x24, 0x00, 0xFF]
            for t in np.arange(start, start + dur, 0.001):
                attack_frames.append((t, 0x0316, 8, payload, "T"))
    return frames + attack_frames


def write_csv(frames, path, t0=1478198376.0):
    frames = sorted(frames, key=lambda f: f[0])
    with open(path, "w") as f:
        for t, can_id, dlc, data, flag in frames:
            data_hex = ",".join(f"{b:02x}" for b in data[:dlc])
            f.write(f"{t0 + t:.6f},{can_id:04x},{dlc},{data_hex},{flag}\n")
    print(f"  wrote {len(frames):>8,} frames -> {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/synthetic")
    ap.add_argument("--seconds", type=float, default=60.0,
                    help="length of each recording in seconds")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    os.makedirs(args.out, exist_ok=True)
    print("Generating synthetic CAN traffic...")
    for attack in ATTACKS:
        frames = inject_attack(generate_normal(args.seconds, rng), attack, args.seconds, rng)
        name = {"DoS": "DoS", "Fuzzy": "Fuzzy", "gear": "gear", "RPM": "RPM"}[attack]
        write_csv(frames, os.path.join(args.out, f"{name}_dataset.csv"))


if __name__ == "__main__":
    main()
