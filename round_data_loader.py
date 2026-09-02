# -*- coding: utf-8 -*-
"""
Shared data-loading module for replicating the MECC Powertrain Anomaly
Detection paper's round-based experiment.

Parses the inventory CSVs in Data/ into a canonical table of "rounds"
(9 consecutive files spanning the 9 operational maneuvers for one
motor+propeller combination, exactly as defined in the paper's Section 2.2),
matches each round against the actual audio files present in
Data/Healthy and Data/Faulty, and produces the paper's round-based
train/test split (Section 4.5 / Table 3) so both the Autoencoder and
Logistic Regression scripts see an IDENTICAL held-out test set.

CSV encoding note: the source spreadsheets were exported from Excel and
contain Windows-1252 bytes (non-breaking spaces, en-dashes) that are not
valid UTF-8, hence encoding='cp1252' below.
"""
import os
import re
import numpy as np
import pandas as pd

SEED = 42

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "Data")
HEALTHY_AUDIO_DIR = os.path.join(DATA_DIR, "Healthy")
FAULTY_AUDIO_DIR = os.path.join(DATA_DIR, "Faulty")

HEALTHY_FINAL_CSV = os.path.join(DATA_DIR, "Inventory_Data_Collection(Healthy Data Final).csv")
HEALTHY_ROUND2_CSV = os.path.join(DATA_DIR, "Data_Round_2.csv")
FAULTY_FINAL_CSV = os.path.join(DATA_DIR, "Inventory_Data_Collection(Faulty Data Final).csv")

CONDITIONS_PER_ROUND = 9

# Paper Table 3 / Section 4.5 targets
N_AE_TRAIN_ROUNDS = 13
N_TEST_HEALTHY_ROUNDS = 4
N_TEST_FAULTY_ROUNDS = 4


def _clean_token(value):
    """Strip mojibake/whitespace artifacts from a motor/propeller/file-id cell."""
    if pd.isna(value):
        return ""
    return re.sub(r"[^A-Za-z0-9]", "", str(value))


def _leading_int(value):
    """Extract the leading integer from a cell like '1\\xa0' or '9'."""
    if pd.isna(value):
        return None
    match = re.match(r"\s*(\d+)", str(value))
    return int(match.group(1)) if match else None


def _load_healthy_inventory():
    """Parse Healthy Data Final (H001-H108) + Data_Round_2 (H109-H396) into one row-per-file table."""
    frames = []
    for path in (HEALTHY_FINAL_CSV, HEALTHY_ROUND2_CSV):
        raw = pd.read_csv(path, header=None, skiprows=1, encoding="cp1252", dtype=str)
        df = pd.DataFrame({
            "file_id": raw[0].map(_clean_token),
            "motor": raw[2].map(_clean_token),
            "propeller": raw[3].map(_clean_token),
            "condition": raw[4].map(_leading_int),
        })
        frames.append(df)
    combined = pd.concat(frames, ignore_index=True)
    combined["label"] = "healthy"
    combined["fault_type"] = "none"
    combined = combined[combined["file_id"].str.match(r"^H\d+$", na=False)].copy()
    combined["file_num"] = combined["file_id"].str.extract(r"(\d+)").astype(int)
    return combined.sort_values("file_num").reset_index(drop=True)


def _load_faulty_inventory():
    """Parse Faulty Data Final (F001-F081). Column layout has an extra Fault-Desc field vs healthy sheets."""
    raw = pd.read_csv(FAULTY_FINAL_CSV, header=None, skiprows=1, encoding="cp1252", dtype=str)
    df = pd.DataFrame({
        "file_id": raw[0].map(_clean_token),
        "fault_type": raw[2].map(_clean_token),   # 'B' = bearing, 'P' = propeller
        "motor": raw[3].map(_clean_token),
        "propeller": raw[4].map(_clean_token),
        "condition": raw[5].map(_leading_int),
    })
    df["label"] = "faulty"
    df = df[df["file_id"].str.match(r"^F\d+$", na=False)].copy()
    df["file_num"] = df["file_id"].str.extract(r"(\d+)").astype(int)
    return df.sort_values("file_num").reset_index(drop=True)


def _build_rounds(file_table, audio_dir):
    """Chunk a sorted, gapless file table into groups of 9 and validate each as a 'round'."""
    rounds = []
    n = len(file_table)
    if n % CONDITIONS_PER_ROUND != 0:
        print(f"WARNING: {file_table['label'].iloc[0]} inventory has {n} rows, "
              f"not a multiple of {CONDITIONS_PER_ROUND}. Trailing rows will be dropped.")
    n_rounds = n // CONDITIONS_PER_ROUND

    for r in range(n_rounds):
        chunk = file_table.iloc[r * CONDITIONS_PER_ROUND: (r + 1) * CONDITIONS_PER_ROUND]
        file_ids = chunk["file_id"].tolist()
        motors = set(chunk["motor"])
        props = set(chunk["propeller"])
        conditions = sorted(x for x in chunk["condition"].tolist() if x is not None)

        flags = []
        if len(motors) != 1:
            flags.append(f"mixed motor labels {sorted(motors)}")
        if len(props) != 1:
            flags.append(f"mixed propeller labels {sorted(props)}")
        if conditions != list(range(1, CONDITIONS_PER_ROUND + 1)):
            flags.append(f"conditions not exactly 1-9: {conditions}")

        missing_files = [fid for fid in file_ids
                          if not os.path.exists(os.path.join(audio_dir, f"{fid}.wav"))]

        rounds.append({
            "round_id": f"{chunk['label'].iloc[0]}_{r}",
            "label": chunk["label"].iloc[0],
            "motor": chunk["motor"].iloc[0] if len(motors) == 1 else "MIXED",
            "propeller": chunk["propeller"].iloc[0] if len(props) == 1 else "MIXED",
            "fault_type": chunk["fault_type"].iloc[0] if "fault_type" in chunk else "none",
            "file_ids": file_ids,
            "complete": len(missing_files) == 0,
            "missing_files": missing_files,
            "flagged": len(flags) > 0,
            "flag_reason": "; ".join(flags),
        })
    return pd.DataFrame(rounds)


def build_round_table(verbose=True):
    """Return a DataFrame of all rounds (healthy + faulty) with usability flags."""
    healthy_files = _load_healthy_inventory()
    faulty_files = _load_faulty_inventory()

    healthy_rounds = _build_rounds(healthy_files, HEALTHY_AUDIO_DIR)
    faulty_rounds = _build_rounds(faulty_files, FAULTY_AUDIO_DIR)
    rounds = pd.concat([healthy_rounds, faulty_rounds], ignore_index=True)

    if verbose:
        for label in ("healthy", "faulty"):
            subset = rounds[rounds["label"] == label]
            usable = subset[subset["complete"] & ~subset["flagged"]]
            print(f"[round_data_loader] {label}: {len(subset)} rounds parsed from CSV, "
                  f"{len(usable)} usable (complete audio, no data-quality flags)")
            flagged = subset[subset["flagged"]]
            if len(flagged):
                print(f"  Flagged rounds excluded from splits by default:")
                for _, row in flagged.iterrows():
                    print(f"    {row['round_id']} ({row['file_ids'][0]}-{row['file_ids'][-1]}): {row['flag_reason']}")
            incomplete = subset[~subset["complete"] & ~subset["flagged"]]
            if len(incomplete):
                print(f"  Incomplete rounds (missing audio) excluded from splits:")
                for _, row in incomplete.iterrows():
                    print(f"    {row['round_id']} ({row['file_ids'][0]}-{row['file_ids'][-1]}): "
                          f"missing {row['missing_files']}")
    return rounds


def get_paper_split(rounds=None, seed=SEED):
    """
    Reproduce the paper's round-based train/test allocation (Section 4.5, Table 3):
      - Autoencoder train (+val): 13 healthy rounds only
      - Test set (shared by both models): 4 healthy + 4 faulty rounds
      - Logistic Regression train: all remaining healthy rounds + 5 remaining faulty rounds
        (the paper states the 9 available faulty rounds were "evenly divided" 5 train / 4 test;
         it does not restrict LR's healthy training data to 13 rounds the way it does for the
         Autoencoder, since that restriction was specifically to test the Autoencoder's
         data-efficiency -- this is an explicit modeling assumption, not stated verbatim in the
         paper's garbled Table 3 extraction, so revisit if you have the original table).

    Returns a dict of lists of round_id strings.
    """
    if rounds is None:
        rounds = build_round_table(verbose=True)

    usable_healthy = rounds[(rounds["label"] == "healthy") & rounds["complete"] & ~rounds["flagged"]]
    usable_faulty = rounds[(rounds["label"] == "faulty") & rounds["complete"] & ~rounds["flagged"]]

    need_healthy = N_AE_TRAIN_ROUNDS + N_TEST_HEALTHY_ROUNDS
    need_faulty = N_TEST_FAULTY_ROUNDS + 1  # at least 1 faulty round left for LR training
    if len(usable_healthy) < need_healthy:
        raise ValueError(f"Only {len(usable_healthy)} usable healthy rounds available, "
                          f"need at least {need_healthy}.")
    if len(usable_faulty) < need_faulty:
        raise ValueError(f"Only {len(usable_faulty)} usable faulty rounds available, "
                          f"need at least {need_faulty}.")

    rng = np.random.RandomState(seed)

    healthy_ids = usable_healthy["round_id"].tolist()
    faulty_ids = usable_faulty["round_id"].tolist()

    test_healthy = list(rng.choice(healthy_ids, N_TEST_HEALTHY_ROUNDS, replace=False))
    remaining_healthy = [r for r in healthy_ids if r not in test_healthy]
    ae_train_healthy = list(rng.choice(remaining_healthy, N_AE_TRAIN_ROUNDS, replace=False))
    lr_train_healthy = remaining_healthy  # all remaining healthy rounds (see docstring assumption)

    test_faulty = list(rng.choice(faulty_ids, N_TEST_FAULTY_ROUNDS, replace=False))
    lr_train_faulty = [r for r in faulty_ids if r not in test_faulty]

    split = {
        "ae_train_healthy": ae_train_healthy,
        "test_healthy": test_healthy,
        "test_faulty": test_faulty,
        "lr_train_healthy": lr_train_healthy,
        "lr_train_faulty": lr_train_faulty,
    }

    print("\n[round_data_loader] Paper-style round split (seed={}):".format(seed))
    print(f"  Autoencoder train rounds (healthy only): {len(ae_train_healthy)}")
    print(f"  LR train rounds: {len(lr_train_healthy)} healthy + {len(lr_train_faulty)} faulty")
    print(f"  Shared test rounds: {len(test_healthy)} healthy + {len(test_faulty)} faulty")

    return split, rounds


def rounds_to_files(round_ids, rounds):
    """Given a list of round_ids, return (file_ids, label) pairs in condition 1-9 order, flattened."""
    files = []
    for rid in round_ids:
        row = rounds.loc[rounds["round_id"] == rid].iloc[0]
        files.extend(row["file_ids"])
    return files


def file_audio_path(file_id):
    """Resolve a file_id like 'H042' or 'F017' to its .wav path under Data/."""
    if file_id.startswith("H"):
        return os.path.join(HEALTHY_AUDIO_DIR, f"{file_id}.wav")
    elif file_id.startswith("F"):
        return os.path.join(FAULTY_AUDIO_DIR, f"{file_id}.wav")
    raise ValueError(f"Unrecognized file_id: {file_id}")


if __name__ == "__main__":
    table = build_round_table(verbose=True)
    split, _ = get_paper_split(table)
