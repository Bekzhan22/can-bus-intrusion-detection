"""
Preprocess CAN bus logs (HCRL Car-Hacking Dataset format) into fixed-size
windows that a neural network can learn from.

Pipeline
--------
1. Read every attack file (DoS / Fuzzy / gear / RPM). Each line is one CAN frame:
       Timestamp, CAN_ID, DLC, DATA[0..DLC-1], Flag      (Flag: R = normal, T = injected)
2. Turn every frame into a feature vector (22 numbers):
       - 11 bits of the CAN ID                       (which ECU / message)
       - 8 data bytes scaled to [0, 1]               (the payload)
       - DLC / 8                                     (payload length)
       - time since the previous frame (log-scaled)  (bus load -> catches DoS / fuzzy)
       - time since the previous frame with the SAME ID (log-scaled)
                                                     (message frequency -> catches spoofing)
3. Cut the stream into windows of W consecutive frames (default 32).
   A window is labelled with the attack type if it contains at least one
   injected frame, otherwise it is "Normal".
4. Balance the classes (sub-sample) and save everything to one .npz file.

Usage:
    python src/preprocess.py --data-dir data/car-hacking --out data/processed.npz
    python src/preprocess.py --data-dir data/synthetic   --out data/processed.npz
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd

# class index -> name. 0 is always "Normal".
CLASSES = ["Normal", "DoS", "Fuzzy", "Gear", "RPM"]
# file name prefix -> class index
FILE_TO_CLASS = {"dos": 1, "fuzzy": 2, "gear": 3, "rpm": 4}
N_FEATURES = 22
# fast lookup "1f" -> 31 (much faster than calling int(x, 16) millions of times)
HEX_TO_INT = {f"{i:02x}": i for i in range(256)} | {f"{i:x}": i for i in range(16)}


def load_can_csv(path):
    """Read one HCRL-style CSV. Rows have a different number of columns
    (DLC can be < 8), so we read raw columns and pick the Flag by DLC."""
    cols = ["ts", "id", "dlc"] + [f"d{i}" for i in range(8)] + ["extra"]
    df = pd.read_csv(path, header=None, names=cols, dtype=str,
                     on_bad_lines="skip", engine="c")
    df = df.dropna(subset=["ts", "id", "dlc"])
    df["dlc"] = pd.to_numeric(df["dlc"], errors="coerce").fillna(0).astype(int).clip(0, 8)

    raw = df[[f"d{i}" for i in range(8)] + ["extra"]].to_numpy()
    dlc = df["dlc"].to_numpy()
    rows = np.arange(len(df))

    # The flag sits right after the last data byte, i.e. in column index `dlc`.
    flag = raw[rows, dlc]
    # Data bytes: only the first `dlc` columns are real data, the rest are 0.
    data = np.zeros((len(df), 8), dtype=np.float32)
    for i in range(8):
        valid = dlc > i
        col = pd.Series(raw[valid, i]).astype(str).str.strip().str.lower().map(HEX_TO_INT)
        data[valid, i] = col.fillna(0).to_numpy(dtype=np.float32)

    out = pd.DataFrame({
        "ts": df["ts"].astype(float).to_numpy(),
        "id": df["id"].map(lambda s: int(s, 16)).to_numpy(),
        "dlc": dlc,
        "attack": (pd.Series(flag).astype(str).str.strip() == "T").to_numpy(),
    })
    data_df = pd.DataFrame(data, columns=[f"b{i}" for i in range(8)])
    return pd.concat([out, data_df], axis=1).sort_values("ts").reset_index(drop=True)


def frame_features(df):
    """Convert a frame table into an (N, 22) float32 feature matrix."""
    ids = df["id"].to_numpy().astype(np.int64)
    id_bits = ((ids[:, None] >> np.arange(10, -1, -1)) & 1).astype(np.float32)   # 11 bits

    payload = df[[f"b{i}" for i in range(8)]].to_numpy(np.float32) / 255.0
    dlc = (df["dlc"].to_numpy(np.float32) / 8.0)[:, None]

    ts = df["ts"].to_numpy()
    dt = np.diff(ts, prepend=ts[0])
    dt_same = df.groupby("id")["ts"].diff().fillna(1.0).to_numpy()

    def log_scale(x):  # seconds -> roughly [0, 1]
        return (np.log10(np.clip(x, 1e-6, 10.0)) + 6.0) / 7.0

    timing = np.stack([log_scale(dt), log_scale(dt_same)], axis=1).astype(np.float32)
    return np.concatenate([id_bits, payload, dlc, timing], axis=1)


def make_windows(features, is_attack, attack_class, window, stride,
                 max_attack, max_normal, rng):
    """Cut into windows, label them and sub-sample to keep classes balanced."""
    starts = np.arange(0, len(features) - window + 1, stride)
    csum = np.concatenate([[0], np.cumsum(is_attack)])
    n_attack_frames = csum[starts + window] - csum[starts]
    labels = np.where(n_attack_frames > 0, attack_class, 0)

    keep = []
    for cls, cap in ((attack_class, max_attack), (0, max_normal)):
        idx = np.flatnonzero(labels == cls)
        if len(idx) > cap:
            idx = rng.choice(idx, cap, replace=False)
        keep.append(idx)
    keep = np.sort(np.concatenate(keep))

    X = np.stack([features[s:s + window] for s in starts[keep]]).astype(np.float32)
    return X, labels[keep]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data/car-hacking",
                    help="folder with DoS_dataset.csv, Fuzzy_dataset.csv, gear_dataset.csv, RPM_dataset.csv")
    ap.add_argument("--out", default="data/processed.npz")
    ap.add_argument("--window", type=int, default=32, help="frames per window")
    ap.add_argument("--stride", type=int, default=16, help="step between windows")
    ap.add_argument("--max-per-class", type=int, default=20000,
                    help="max windows per attack class (keeps memory small)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    files = sorted(glob.glob(os.path.join(args.data_dir, "*.csv")))
    if not files:
        raise SystemExit(f"No .csv files found in {args.data_dir}. See data/README.md")

    Xs, ys = [], []
    for path in files:
        name = os.path.basename(path).lower()
        cls = next((c for k, c in FILE_TO_CLASS.items() if name.startswith(k)), None)
        if cls is None:
            print(f"skip {name} (unknown attack type)")
            continue
        print(f"Loading {name} ...")
        df = load_can_csv(path)
        feats = frame_features(df)
        # Normal windows come from all 4 files -> take 1/4 of the cap from each.
        X, y = make_windows(feats, df["attack"].to_numpy(), cls, args.window, args.stride,
                            args.max_per_class, args.max_per_class // 4, rng)
        print(f"  frames={len(df):,}  injected={int(df['attack'].sum()):,}  "
              f"windows: {CLASSES[cls]}={int((y == cls).sum()):,} Normal={int((y == 0).sum()):,}")
        Xs.append(X)
        ys.append(y)

    X = np.concatenate(Xs)
    y = np.concatenate(ys)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    np.savez_compressed(args.out, X=X, y=y, classes=np.array(CLASSES))
    print(f"\nSaved {args.out}: X={X.shape} (windows, frames, features), y={y.shape}")
    for i, c in enumerate(CLASSES):
        print(f"  {c:<7} {int((y == i).sum()):,}")


if __name__ == "__main__":
    main()
