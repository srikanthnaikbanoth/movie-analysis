# dags/data_ingestion_dag.py

from airflow.decorators import dag, task
from datetime import datetime
import os
import random
import shutil

# Configuration
RAW_DATA_FOLDER = os.path.join(os.getcwd(), 'data', 'raw-data')
GOOD_DATA_FOLDER = os.path.join(os.getcwd(), 'data', 'good-data')
INGESTED_ARCHIVE_FOLDER = os.path.join(os.getcwd(), 'data', 'ingested-archive')

@dag(
    dag_id="movie_data_ingestion_pipeline",
    start_date=datetime(2023, 1, 1),
    schedule_interval=None,
    catchup=False,
    tags=["data_pipeline", "ingestion"]
)
def data_ingestion_dag():
    
    os.makedirs(RAW_DATA_FOLDER, exist_ok=True)
    os.makedirs(GOOD_DATA_FOLDER, exist_ok=True)
    os.makedirs(INGESTED_ARCHIVE_FOLDER, exist_ok=True)

    @task
    def read_data_file():
        """Reads one file randomly from raw-data and returns its path."""
        available_files = [f for f in os.listdir(RAW_DATA_FOLDER) if f.endswith('.csv')]
        
        if not available_files:
            print("No files found in raw-data. Skipping task.")
            # Important: Use XCom to pass a clear signal
            return None 
            
        # Select one file randomly
        selected_file = random.choice(available_files)
        raw_file_path = os.path.join(RAW_DATA_FOLDER, selected_file)
        
        print(f"Selected file for ingestion: {selected_file}")
        return raw_file_path # Pass the path via XCom

    @task
    def save_file(raw_file_path: str):
        """Moves the file from raw-data to good-data and archives the original."""
        if not raw_file_path:
            print("No file path received. Skipping move operation.")
            return

        file_name = os.path.basename(raw_file_path)
        good_file_path = os.path.join(GOOD_DATA_FOLDER, file_name)
        archive_file_path = os.path.join(INGESTED_ARCHIVE_FOLDER, file_name)

        # 1. Copy to good-data (for prediction DAG to use)
        shutil.copy(raw_file_path, good_file_path)
        print(f"File copied to good-data: {good_file_path}")

        # 2. Move original to archive (or just delete/move the original from raw-data)
        # We will move it to the archive folder to keep the raw data clean and archived.
        shutil.move(raw_file_path, archive_file_path)
        print(f"Original file moved to archive: {archive_file_path}")
        
        # We return the path in good-data for potential downstream use, 
        # but in this case, it's a terminal task.
        return good_file_path

    # Define the sequence of tasks
    selected_file_path = read_data_file()
    save_file(raw_file_path=selected_file_path)

# Instantiate the DAG
data_ingestion_dag()