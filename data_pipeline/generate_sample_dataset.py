"""Generates realistic, labeled synthetic datasets so NetWokie AI can be
trained and evaluated end-to-end without requiring you to source a private
CICIDS-style capture first.

This is NOT a replacement for real packet captures -- it exists so that:
  1. `git clone` + `pip install` + this script + the training scripts produces
     a genuinely working, reproducible demo out of the box.
  2. The reported accuracy/precision/recall numbers reflect real learned
     signal (class-conditional Gaussians with deliberate overlap/noise),
     instead of being trivially perfect because the data is degenerate.

Swap this out for a real capture (e.g. CIC-IDS2017/2018) by dropping the CSV
into datasets/raw/ and running data_pipeline/load_datasets.py -- the schemas
below match what data_pipeline/preprocess.py and
ml_models/ensemble_pipeline.py already expect.

Usage:
    python data_pipeline/generate_sample_dataset.py
"""
import argparse
import os

import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASETS_DIR = os.path.join(BASE_DIR, "datasets")

RNG_SEED = 42


# ---------------------------------------------------------------------------
# 1. Device-classification dataset (consumed by ml_models/train_model.py)
# ---------------------------------------------------------------------------
DEVICE_PROFILES = {
    # name: (packet_size mean/std, bandwidth_usage mean/std, transmission_time mean/std, protocol weights [TCP, UDP, OTHER])
    "smartphone":        ((450, 120), (800, 250), (0.6, 0.3), (0.55, 0.35, 0.10)),
    "laptop":            ((900, 220), (2200, 600), (1.2, 0.5), (0.70, 0.20, 0.10)),
    "smart_tv":          ((1200, 150), (4500, 900), (2.5, 0.8), (0.40, 0.55, 0.05)),
    "iot_sensor":        ((90, 30), (40, 15), (0.2, 0.1), (0.15, 0.80, 0.05)),
    "tablet":            ((600, 150), (1100, 300), (0.9, 0.4), (0.60, 0.30, 0.10)),
    "gaming_console":    ((1100, 200), (3800, 700), (1.8, 0.6), (0.35, 0.60, 0.05)),
    "security_camera":   ((700, 100), (2600, 400), (3.5, 1.0), (0.25, 0.70, 0.05)),
    "smart_speaker":     ((200, 60), (150, 60), (0.4, 0.2), (0.30, 0.65, 0.05)),
}


def generate_device_dataset(rows_per_class: int, rng: np.random.Generator) -> pd.DataFrame:
    records = []
    for device_type, (pkt, bw, dur, proto_w) in DEVICE_PROFILES.items():
        n = rows_per_class
        packet_size = rng.normal(pkt[0], pkt[1], n).clip(20, None)
        bandwidth_usage = rng.normal(bw[0], bw[1], n).clip(1, None)
        transmission_time = rng.normal(dur[0], dur[1], n).clip(0.01, None)
        protocol_type = rng.choice(["TCP", "UDP", "OTHER"], size=n, p=proto_w)

        for i in range(n):
            records.append({
                "device_type": device_type,
                "packet_size": round(float(packet_size[i]), 2),
                "protocol_type": protocol_type[i],
                "bandwidth_usage": round(float(bandwidth_usage[i]), 2),
                "transmission_time": round(float(transmission_time[i]), 4),
            })

    df = pd.DataFrame(records)
    return df.sample(frac=1.0, random_state=RNG_SEED).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 2. CICIDS-style flow dataset (consumed by ml_models/ensemble_pipeline.py)
# ---------------------------------------------------------------------------
# (label, share of rows, packets/s mean&std, bytes/s mean&std, mean pkt len mean&std,
#  dst port choices, flow duration(ms) mean&std, syn/ack/rst flag bias)
ATTACK_PROFILES = [
    ("Normal",     0.55, (25, 15),   (18_000, 9_000),   (450, 150), [80, 443, 53, 22, 3389, 8080], (450_000, 220_000), (0.10, 0.55, 0.02)),
    ("DDoS",       0.10, (2200, 700),(1_600_000, 500_000),(90, 40),  [80, 443],                    (8_000, 6_000),     (0.05, 0.05, 0.05)),
    ("DoS",        0.08, (900, 300), (600_000, 200_000),(120, 50),  [80, 443, 8080],               (15_000, 9_000),    (0.10, 0.10, 0.05)),
    ("PortScan",   0.10, (60, 25),   (3_000, 1_500),    (60, 20),   list(range(1, 1024, 7)),        (2_000, 1_500),     (0.85, 0.02, 0.60)),
    ("Bot",        0.06, (15, 8),    (5_000, 2_500),    (300, 90),  [443, 6667, 8080],              (600_000, 300_000), (0.05, 0.60, 0.02)),
    ("BruteForce", 0.06, (35, 15),   (9_000, 4_000),    (150, 60),  [22, 21, 3389],                 (30_000, 20_000),   (0.10, 0.70, 0.05)),
    ("WebAttack",  0.05, (45, 20),   (25_000, 12_000),  (700, 250), [80, 443],                      (60_000, 40_000),   (0.10, 0.60, 0.03)),
]


def generate_flow_dataset(total_rows: int, rng: np.random.Generator) -> pd.DataFrame:
    records = []
    for label, share, (pr_m, pr_s), (br_m, br_s), (pl_m, pl_s), ports, (dur_m, dur_s), (syn_b, ack_b, rst_b) in ATTACK_PROFILES:
        n = max(1, int(total_rows * share))

        packets_s = rng.normal(pr_m, pr_s, n).clip(0.1, None)
        bytes_s = rng.normal(br_m, br_s, n).clip(1, None)
        pkt_len = rng.normal(pl_m, pl_s, n).clip(20, 1500)
        duration = rng.normal(dur_m, dur_s, n).clip(1, None)
        dst_port = rng.choice(ports, size=n)
        protocol = rng.choice(["TCP", "UDP"], size=n, p=[0.75, 0.25])

        syn = (rng.random(n) < syn_b).astype(int)
        ack = (rng.random(n) < ack_b).astype(int)
        rst = (rng.random(n) < rst_b).astype(int)
        fin = (rng.random(n) < 0.15).astype(int)

        fwd_pkts = rng.integers(1, 50, n)
        bwd_pkts = rng.integers(0, 50, n)

        for i in range(n):
            records.append({
                "Flow.Duration": round(float(duration[i]), 2),
                "Total.Fwd.Packets": int(fwd_pkts[i]),
                "Total.Backward.Packets": int(bwd_pkts[i]),
                "Flow.Bytes.s": round(float(bytes_s[i]), 2),
                "Flow.Packets.s": round(float(packets_s[i]), 2),
                "Packet.Length.Mean": round(float(pkt_len[i]), 2),
                "Destination.Port": int(dst_port[i]),
                "Protocol": protocol[i],
                "SYN.Flag.Count": int(syn[i]),
                "ACK.Flag.Count": int(ack[i]),
                "RST.Flag.Count": int(rst[i]),
                "FIN.Flag.Count": int(fin[i]),
                "Label": label,
            })

    df = pd.DataFrame(records)
    return df.sample(frac=1.0, random_state=RNG_SEED).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device-rows-per-class", type=int, default=800)
    parser.add_argument("--flow-rows", type=int, default=20000)
    parser.add_argument("--output-dir", default=DATASETS_DIR)
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    rng = np.random.default_rng(RNG_SEED)

    device_df = generate_device_dataset(args.device_rows_per_class, rng)
    device_path = os.path.join(args.output_dir, "dataset_2.csv")
    device_df.to_csv(device_path, index=False)
    print(f"Wrote {len(device_df)} rows to {device_path} (device classification)")

    flow_df = generate_flow_dataset(args.flow_rows, rng)
    flow_path = os.path.join(args.output_dir, "dataset_1.csv")
    flow_df.to_csv(flow_path, index=False)
    print(f"Wrote {len(flow_df)} rows to {flow_path} (network flow / intrusion labels)")
    print("\nClass balance (dataset_1.csv):")
    print(flow_df["Label"].value_counts())

    print("\nDone. You can now run:")
    print("  python ml_models/train_model.py       # device classifier")
    print("  python ml_models/train_ensemble.py     # intrusion/anomaly ensemble")


if __name__ == "__main__":
    main()
