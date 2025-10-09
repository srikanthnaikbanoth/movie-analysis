# scripts/db_utils.py

import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    """Establishes and returns a connection to the PostgreSQL database."""
    conn = psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        database=os.getenv("POSTGRES_DB", "moviedb"),
        user=os.getenv("POSTGRES_USER", "myuser"),
        password=os.getenv("POSTGRES_PASSWORD", "mypassword")
    )
    return conn

def create_predictions_table():
    """Creates the table to store movie features and prediction results."""
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Table to store original features + prediction
        create_table_query = """
        CREATE TABLE IF NOT EXISTS movie_predictions (
            prediction_id SERIAL PRIMARY KEY,
            file_name VARCHAR(255) NOT NULL,
            title VARCHAR(500),
            overview TEXT,
            vote_average REAL,
            vote_count INTEGER,
            predicted_popularity REAL,
            prediction_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        cur.execute(create_table_query)
        conn.commit()
        print("Table 'movie_predictions' ensured/created successfully.")
        cur.close()
    except (Exception, psycopg2.Error) as error:
        print("Error while connecting to PostgreSQL or creating table:", error)
    finally:
        if conn:
            conn.close()

if __name__ == '__main__':
    create_predictions_table()
    print("Database setup script executed.")