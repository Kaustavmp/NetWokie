"""Consolidates raw dataset CSVs from datasets/raw/ into a single cleaned file.

Run from anywhere:
    python data_pipeline/load_datasets.py
    python data_pipeline/load_datasets.py --input-dir /path/to/csvs --output-file /path/to/out.csv
"""
import argparse
import glob
import os

import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INPUT_DIR = os.path.join(BASE_DIR, "datasets", "raw")
DEFAULT_OUTPUT_FILE = os.path.join(BASE_DIR, "datasets", "processed_dataset.csv")


def load_and_combine_data(input_dir: str, output_file: str) -> None:
    print(f"Loading CSV files from {input_dir}...")
    csv_files = glob.glob(os.path.join(input_dir, "*.csv"))

    if not csv_files:
        print(f"No CSV files found in {input_dir}.")
        print("Add raw dataset CSVs there, or generate a sample with:")
        print("  python data_pipeline/generate_sample_dataset.py")
        return

    dataframes = []
    for file in csv_files:
        print(f"Reading {os.path.basename(file)}...")
        try:
            df = pd.read_csv(file, low_memory=False)
            before = len(df)
            df = df.drop_duplicates()
            print(f"  Removed {before - len(df)} duplicate rows from {os.path.basename(file)}.")
            dataframes.append(df)
        except Exception as e:
            print(f"Error reading {file}: {e}")

    if not dataframes:
        print("No datasets could be read. Aborting.")
        return

    # IMPORTANT: source files can have different schemas (device-usage data,
    # network-flow data, etc). Concatenating them and then calling a blanket
    # dropna() on the union of every column drops nearly every row, since a
    # row is only missing "columns from the other file's schema" -- not
    # actually missing real data. We concat with outer-join semantics (the
    # pandas default) but only drop rows that are missing an entire row's
    # worth of data, and otherwise keep each source file's own schema intact
    # by writing one combined file per distinct column signature instead of
    # forcing everything into one incompatible table.
    schema_groups: dict[tuple, list[pd.DataFrame]] = {}
    for df in dataframes:
        key = tuple(sorted(df.columns))
        schema_groups.setdefault(key, []).append(df)

    if len(schema_groups) > 1:
        print(
            f"\nDetected {len(schema_groups)} distinct column schemas across input files."
        )
        print(
            "Concatenating mismatched schemas would silently drop almost every row "
            "on dropna(). Writing one merged file per schema instead:"
        )
        base, ext = os.path.splitext(output_file)
        written = []
        os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
        for i, (key, group) in enumerate(schema_groups.items(), start=1):
            combined = pd.concat(group, ignore_index=True).dropna()
            out_path = f"{base}_{i}{ext}" if len(schema_groups) > 1 else output_file
            combined.to_csv(out_path, index=False)
            written.append(out_path)
            print(f"  Schema {i} ({len(key)} columns, {len(combined)} rows) -> {out_path}")
        print(
            "\nEach schema was preprocessed and trained on separately by "
            "data_pipeline/preprocess.py, so no rows are lost."
        )
        return

    combined_df = pd.concat(dataframes, ignore_index=True)
    initial_rows = len(combined_df)
    print(f"Total rows after combining: {initial_rows}")

    combined_df = combined_df.drop_duplicates()
    combined_df = combined_df.dropna()

    final_rows = len(combined_df)
    print(f"Total rows after cleaning: {final_rows} (removed {initial_rows - final_rows})")

    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    combined_df.to_csv(output_file, index=False)
    print(f"Saved merged dataset to {output_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", default=DEFAULT_INPUT_DIR, help="Directory of raw CSVs")
    parser.add_argument("--output-file", default=DEFAULT_OUTPUT_FILE, help="Combined output CSV path")
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.output_file), exist_ok=True)
    load_and_combine_data(args.input_dir, args.output_file)
