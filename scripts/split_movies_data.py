"""
Script to split the main movies.csv file into 5 equal parts for ingestion pipeline.
Run this before triggering the ingestion DAG.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import sys

def split_movies_csv(movies_file: Path, output_folder: Path, num_parts: int = 5):
    """
    Split movies.csv into equal parts.
    
    Args:
        movies_file: Path to the main movies.csv file
        output_folder: Path to output folder (data/raw-data)
        num_parts: Number of parts to split into (default 5)
    """
    if not movies_file.exists():
        print(f"Error: {movies_file} not found!")
        sys.exit(1)
    
    # Read the main CSV with error handling for malformed lines
    print(f"Reading {movies_file}...")
    try:
        df = pd.read_csv(movies_file, on_bad_lines='skip', engine='python')
    except Exception as e:
        print(f"Error reading CSV with python engine: {e}")
        print("Trying with default engine and error skipping...")
        df = pd.read_csv(movies_file, on_bad_lines='warn')
    print(f"Total rows: {len(df)}")
    
    # Split into parts
    parts = np.array_split(df, num_parts)
    
    # Create output folder if it doesn't exist
    output_folder.mkdir(parents=True, exist_ok=True)
    
    # Clear existing split files
    for f in output_folder.glob('movies_part_*.csv'):
        f.unlink()
        print(f"Removed old file: {f.name}")
    
    # Save each part
    print(f"\nSplitting into {num_parts} parts...")
    for i, part in enumerate(parts, 1):
        output_file = output_folder / f'movies_part_{i}.csv'
        part.to_csv(output_file, index=False)
        print(f"  ✓ Created {output_file.name} with {len(part)} rows")
    
    print(f"\nDone! Split {movies_file.name} into {num_parts} parts in {output_folder}/")
    return len(parts)

if __name__ == "__main__":
    # Define paths
    repo_root = Path(__file__).resolve().parents[1]
    movies_csv = repo_root / "movies.csv"
    raw_data_folder = repo_root / "data" / "raw-data"
    
    # Split the file
    split_movies_csv(movies_csv, raw_data_folder, num_parts=5)
