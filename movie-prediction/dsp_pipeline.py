import pandas as pd
import numpy as np
import pickle
import os
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, classification_report
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# --- Configuration ---
RAW_DATA_PATH = "movies.csv"
GOOD_DATA_PATH = "good_data_clean.csv"
MODEL_DIR = "models"
POPULARITY_MODEL_PATH = os.path.join(MODEL_DIR, "popularity_classifier.pkl")
RECOMMENDATION_MODEL_PATH = os.path.join(MODEL_DIR, "content_model_artifacts.pkl")
POPULARITY_THRESHOLD = 50.0  # Threshold used to create the 'is_popular' feature
RANDOM_STATE = 42

def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    """Performs required cleaning (duplicates, median imputation) and feature engineering."""
    print("--- Starting Data Cleaning and Feature Engineering ---")

    # 1. Remove Duplicates
    df.drop_duplicates(subset=["id"], inplace=True)

    # 2. Handle Missing Data (Impute with MEDIAN for core numeric columns)
    median_popularity = df['popularity'].median()
    median_vote_count = df['vote_count'].median()
    
    df['popularity'].fillna(median_popularity, inplace=True)
    df['vote_count'].fillna(median_vote_count, inplace=True)
    
    # Fill missing text data with an empty string for safety in NLP
    df['overview'].fillna('', inplace=True)

    # 3. Feature Engineering: Add the Boolean column 'is_popular' (Target Variable)
    # Convert to integer (0 or 1) for classification
    df['is_popular'] = (df['popularity'] > POPULARITY_THRESHOLD).astype(int)
    print(f"Target distribution (0=Not Popular, 1=Popular):")
    print(df['is_popular'].value_counts()) # Check imbalance
    
    return df

def train_popularity_classifier(df: pd.DataFrame):
    """
    Trains a Random Forest model, using class weighting to fix F1-score issue.
    This is the corrected logic for CELL 3.
    """
    print("\n--- Training Popularity Classifier (Random Forest with Class Weighting) ---")
    
    # Features (X) - Using reliable numeric features
    X = df[['vote_average', 'vote_count']]
    # Target (Y)
    Y = df['is_popular']

    # 1. Split Data
    X_train, X_test, Y_train, Y_test = train_test_split(
        X, Y, test_size=0.2, random_state=RANDOM_STATE, stratify=Y
    )

    # 2. Train Random Forest Model with Class Weighting (FIX for F1=0.00)
    # 'balanced' automatically weights the minority class (1) much higher.
    model = RandomForestClassifier(
        n_estimators=100, 
        random_state=RANDOM_STATE,
        class_weight='balanced'  # <--- CRITICAL FIX
    )
    model.fit(X_train, Y_train)

    # 3. Predict and Evaluate
    Y_pred = model.predict(X_test)
    
    # 4. Print Performance Metrics (should now show non-zero F1 for Class 1)
    accuracy = accuracy_score(Y_test, Y_pred)
    f1 = f1_score(Y_test, Y_pred, zero_division=0)
    
    print("\n--- Popularity Classification Performance (Corrected) ---")
    print(f"Accuracy Score: {accuracy:.4f} (Overall Correctness)")
    print(f"F1-Score: {f1:.4f} (Measure of Relevance for 'Popular' movies)")
    print("\nClassification Report:")
    print(classification_report(Y_test, Y_pred, zero_division=0))

    # 5. Save the model
    with open(POPULARITY_MODEL_PATH, 'wb') as file:
        pickle.dump(model, file)
    print(f"Popularity Model saved to {POPULARITY_MODEL_PATH}")

def train_recommendation_model(df: pd.DataFrame):
    """Trains a Content-Based Recommendation Model (TF-IDF & Cosine Similarity)."""
    print("\n--- Training Content-Based Recommender ---")
    
    corpus = df['overview'].astype(str)

    # 1. Create the TF-IDF Vectorizer
    tfidf = TfidfVectorizer(stop_words='english')
    tfidf_matrix = tfidf.fit_transform(corpus)

    # 2. Compute Cosine Similarity Matrix (The "Model")
    cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)

    # 3. Save Model Artifacts
    with open(RECOMMENDATION_MODEL_PATH, 'wb') as file:
        pickle.dump({
            'similarity_matrix': cosine_sim, 
            'dataframe': df
        }, file)
        
    print(f"Recommendation artifacts saved to {RECOMMENDATION_MODEL_PATH}")

if __name__ == "__main__":
    # Ensure models directory exists
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    try:
        df_raw = pd.read_csv(RAW_DATA_PATH, low_memory=False)
    except FileNotFoundError:
        print(f"FATAL: The file '{RAW_DATA_PATH}' must be in the current directory.")
        # Exit or create a dummy dataset here if necessary for testing
        exit()

    df_clean = prepare_data(df_raw.copy())
    df_clean.to_csv(GOOD_DATA_PATH, index=False)
    
    # Train both models
    train_popularity_classifier(df_clean)
    train_recommendation_model(df_clean)
    print("\n--- Pipeline Complete. Run FastAPI and Streamlit next. ---")
