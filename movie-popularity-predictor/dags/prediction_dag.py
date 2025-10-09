# dags/prediction_dag.py

from airflow.decorators import dag, task
from datetime import datetime
import os
import shutil
import pandas as pd
import requests
import json
from scripts.db_utils import get_db_connection # Import utility to interact with DB

# Configuration
GOOD_DATA_FOLDER = os.path.join(os.getcwd(), 'data', 'good-data')
PROCESSED_DATA_FOLDER = os.path.join(os.getcwd(), 'data', 'processed-data')
FASTAPI_URL = "http://host.docker.internal:8000/predict" # Use host.docker.internal to access host machine services from Docker/Airflow

@dag(
    dag_id="movie_prediction_job",
    start_date=datetime(2023, 1, 1),
    schedule_interval=None,
    catchup=False,
    tags=["prediction", "api"]
)
def prediction_dag():
    
    os.makedirs(GOOD_DATA_FOLDER, exist_ok=True)
    os.makedirs(PROCESSED_DATA_FOLDER, exist_ok=True)

    @task
    def check_for_new_data():
        """Checks for new files in good-data. Returns list of file paths or empty list."""
        new_files = [f for f in os.listdir(GOOD_DATA_FOLDER) if f.endswith('.csv')]
        
        if not new_files:
            print("No new files found in good-data. Skipping downstream tasks.")
            # The Airflow context has a mechanism for skipping, but with the TaskFlow API 
            # we return an empty list which the next task handles.
            return [] 

        file_paths = [os.path.join(GOOD_DATA_FOLDER, f) for f in new_files]
        print(f"Found {len(file_paths)} new files for prediction.")
        return file_paths # Passes list of paths via XCom

    @task
    def make_predictions(file_paths: list):
        """
        Reads the files, makes API calls, stores results in DB, and moves files.
        """
        if not file_paths:
            # Explicitly skip if no files were found
            print("No files to process. Task completed (skipped logic).")
            return

        all_predictions = []
        conn = get_db_connection()
        cur = conn.cursor()

        for file_path in file_paths:
            file_name = os.path.basename(file_path)
            print(f"Processing file: {file_name}")
            
            try:
                df = pd.read_csv(file_path)
                
                # Iterate through rows and call the FastAPI
                for index, row in df.iterrows():
                    payload = {
                        "overview": row.get('overview', ''),
                        "vote_average": float(row.get('vote_average', 0.0)),
                        "vote_count": int(row.get('vote_count', 0))
                    }
                    
                    response = requests.post(FASTAPI_URL, json=payload, timeout=10)
                    response.raise_for_status() # Raise exception for bad status codes (4xx or 5xx)
                    
                    prediction_result = response.json().get('predicted_popularity')

                    # 1. Insert into PostgreSQL
                    insert_query = """
                    INSERT INTO movie_predictions 
                    (file_name, title, overview, vote_average, vote_count, predicted_popularity)
                    VALUES (%s, %s, %s, %s, %s, %s);
                    """
                    cur.execute(insert_query, (
                        file_name, 
                        row.get('title'), 
                        row.get('overview'), 
                        row.get('vote_average'), 
                        row.get('vote_count'), 
                        prediction_result
                    ))
                    
                    all_predictions.append({
                        "title": row.get('title'),
                        "prediction": prediction_result
                    })
                
                # 2. Move file to processed folder
                shutil.move(file_path, os.path.join(PROCESSED_DATA_FOLDER, file_name))
                print(f"Successfully processed and archived file: {file_name}")

            except requests.exceptions.RequestException as e:
                print(f"API Error processing {file_name}: {e}")
            except Exception as e:
                print(f"General error processing {file_name}: {e}")
                
        # Commit all transactions after processing all files
        conn.commit()
        cur.close()
        conn.close()
        print(f"Total predictions stored in DB: {len(all_predictions)}")
        return all_predictions

    # Define the sequence of tasks
    new_files = check_for_new_data()
    make_predictions(file_paths=new_files)

# Instantiate the DAG
prediction_dag()