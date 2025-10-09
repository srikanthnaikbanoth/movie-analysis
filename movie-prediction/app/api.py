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


try:
    model = joblib.load('random_forest_model.pkl')
    tfidf = joblib.load('tfidf_vectorizer.pkl')
except FileNotFoundError:
    raise RuntimeError("Model files not found. Please run 'python train_model.py' first.")
except Exception as e:
    raise RuntimeError(f"Error loading model artifacts: {e}")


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


app = FastAPI(title="Movie Popularity Prediction API")


class MovieFeatures(BaseModel):
    overview: str
    vote_average: float = 6.8  
    vote_count: int = 1000     

@app.get("/")
def home():
    """Simple root endpoint for API health check."""
    return {"message": "Movie Popularity API is running. Use the /predict endpoint."}

@app.post("/predict")
def predict_popularity(features: MovieFeatures):
    """Accepts movie features and returns a predicted popularity score."""
    

    text_data = [clean_text(features.overview)]
    X_text_new = tfidf.transform(text_data)
    

    X_numeric_new = pd.DataFrame({
        'vote_average': [features.vote_average],
        'vote_count': [features.vote_count]
    })
    
   
    X_combined_new = hstack([X_text_new, X_numeric_new.values])
    

    prediction_raw = model.predict(X_combined_new)[0]
    
 
    predicted_popularity = round(float(prediction_raw), 4)

    return {
        "predicted_popularity": predicted_popularity,
        "model_used": "RandomForestRegressor"
    }
