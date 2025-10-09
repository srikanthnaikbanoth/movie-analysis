from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import pandas as pd
from scipy.sparse import hstack
import re
from nltk.stem import WordNetLemmatizer
from nltk.corpus import stopwords
import uvicorn
import numpy as np

# --- 1. Load Model and Artifacts ---
# NOTE: Ensure train_model.py has been run and generated these files.
try:
    model = joblib.load('random_forest_model.pkl')
    tfidf = joblib.load('tfidf_vectorizer.pkl')
except FileNotFoundError:
    raise RuntimeError("Model files not found. Please run 'python train_model.py' first.")
except Exception as e:
    raise RuntimeError(f"Error loading model artifacts: {e}")

# --- 2. Text Preprocessing Function (must match the one used in training) ---
# It's safest to keep the core preprocessing function in the API script
# for standalone operation, although in a production system this would be 
# part of a utility module.
def clean_text(text):
    """Clean and tokenize text data."""
    if isinstance(text, float) and np.isnan(text):
        return ""
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = text.lower()
    
    lemmatizer = WordNetLemmatizer()
    stop_words = set(stopwords.words('english'))
    
    tokens = text.split()
    cleaned_tokens = [lemmatizer.lemmatize(w) for w in tokens if w not in stop_words]
    return " ".join(cleaned_tokens)

# --- 3. FastAPI Setup ---
app = FastAPI(title="Movie Popularity Prediction API")

# Define the expected input schema using Pydantic
class MovieFeatures(BaseModel):
    overview: str
    vote_average: float = 6.8  # Default value for ease of use
    vote_count: int = 1000     # Default value for ease of use

@app.get("/")
def home():
    """Simple root endpoint for API health check."""
    return {"message": "Movie Popularity API is running. Use the /predict endpoint."}

@app.post("/predict")
def predict_popularity(features: MovieFeatures):
    """Accepts movie features and returns a predicted popularity score."""
    
    # 1. Prepare text data
    text_data = [clean_text(features.overview)]
    X_text_new = tfidf.transform(text_data)
    
    # 2. Prepare numerical features
    X_numeric_new = pd.DataFrame({
        'vote_average': [features.vote_average],
        'vote_count': [features.vote_count]
    })
    
    # 3. Combine features (must match the order in training: [text_features, numerical_features])
    X_combined_new = hstack([X_text_new, X_numeric_new.values])
    
    # 4. Make prediction
    prediction_raw = model.predict(X_combined_new)[0]
    
    # Round the prediction for a cleaner output
    predicted_popularity = round(float(prediction_raw), 4)

    return {
        "predicted_popularity": predicted_popularity,
        "model_used": "RandomForestRegressor"
    }

# --- 4. Run the API (For development/local testing) ---
# To run this, use the command: uvicorn api:app --reload
# When running with Streamlit, ensure FastAPI is running first (e.g., in a separate terminal)
# if __name__ == "__main__":
#     # This block is commented out because it conflicts with the notebook executor, 
#     # but this is how you would run it normally.
#     uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)