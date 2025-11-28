"""CLI utility to split the master dataset into multiple raw-data chunks."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import List

import pandas as pd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate ingestion files for the raw-data folder.")
    parser.add_argument("--source", default="movies.csv", help="Path to the master dataset (CSV).")
    parser.add_argument(
        "--output-dir",
        default="data/raw-data",
        help="Directory where generated files will be written.",
    )
    parser.add_argument("--num-files", type=int, default=50, help="Number of files to generate (default: 50).")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for shuffling rows.")
    return parser.parse_args()


def chunk_dataframe(df: pd.DataFrame, num_files: int) -> List[pd.DataFrame]:
    """Split dataset into num_files chunks with approximately equal rows."""
    if num_files > len(df):
        raise ValueError(
            f"Requested {num_files} files but dataset only has {len(df)} rows."
        )
    rows_per_file = len(df) // num_files
    remainder = len(df) % num_files
    
    chunks: List[pd.DataFrame] = []
    start = 0
    for i in range(num_files):
        # Distribute remainder rows across first chunks
        chunk_size = rows_per_file + (1 if i < remainder else 0)
        end = start + chunk_size
        chunks.append(df.iloc[start:end].copy())
        start = end
    return chunks


def main():
    args = parse_args()
    source_path = Path(args.source)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not source_path.exists():
        raise FileNotFoundError(f"Source dataset not found at {source_path}")

    print(f"Loading dataset from {source_path}...")
    df = pd.read_csv(source_path, on_bad_lines='skip')
    print(f"Loaded {len(df)} rows with {len(df.columns)} columns.")
    
    # Shuffle the dataset
    df = df.sample(frac=1, random_state=args.seed).reset_index(drop=True)
    
    # Split into chunks
    print(f"\nSplitting into {args.num_files} clean files...")
    chunks = chunk_dataframe(df, args.num_files)

    for idx, chunk in enumerate(chunks, start=1):
        out_file = output_dir / f"raw_movies_{idx:03d}.csv"
        chunk.to_csv(out_file, index=False)
        print(f"✓ Created {out_file.name}: {len(chunk)} rows")
    
    print(f"\n{'='*60}")
    print(f"CLEAN DATA GENERATION COMPLETE")
    print(f"{'='*60}")
    print(f"Total files created: {args.num_files}")
    print(f"Total rows: {len(df)}")
    print(f"Output directory: {output_dir.absolute()}")
    print(f"\nNote: Use generate_data_issues.ipynb to create")
    print(f"error samples with intentional data quality issues.")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()