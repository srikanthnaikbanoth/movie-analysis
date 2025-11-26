# scripts/generate_ingestion_data.py

import pandas as pd
import os
import uuid

# Configuration
RAW_DATA_PATH = 'data/raw-data'
SOURCE_FILE = 'movies.csv' # Assuming this is in the root directory

def generate_ingestion_file(n_samples=50):
    """
    Reads the main dataset, takes a random sample, and saves it
    as a new unique file in the raw-data folder.
    """
    os.makedirs(RAW_DATA_PATH, exist_ok=True)
    
    try:
        df = pd.read_csv(SOURCE_FILE)
    except FileNotFoundError:
        print(f"Error: Source file '{SOURCE_FILE}' not found. Ensure it's in the root directory.")
        return

    # Take a random sample
    sample_df = df.sample(n=n_samples, replace=False)

    # Generate a unique file name
    file_id = uuid.uuid4().hex[:8]
    file_name = f"movies_sample_{file_id}.csv"
    output_path = os.path.join(RAW_DATA_PATH, file_name)

    # Save the sample
    sample_df.to_csv(output_path, index=False)
    
    print(f"Successfully generated new file: {output_path} with {n_samples} records.")

if __name__ == '__main__':
    generate_ingestion_file(n_samples=100)
    # Generate a second file to demonstrate DAG's file-by-file logic
    generate_ingestion_file(n_samples=50)