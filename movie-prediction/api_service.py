from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import pickle
import os
import pandas as pd
from typing import List, Dict, Any

# --- Configuration (Must match dsp_pipeline.py) ---
MODEL_DIR = "models"
POPULARITY_MODEL_PATH = os.path.join(MODEL_DIR, "popularity_classifier.pkl")
RECOMMENDATION_MODEL_PATH = os.path.join(MODEL_DIR, "content_model_artifacts.pkl")

# Initialize FastAPI app
app = FastAPI(
    title="Movie Prediction API",
    description="Provides real-time predictions for your DSP project."
)

# Global model artifacts
popularity_model = None
cosine_sim = None
movies_df = None
title_to_index = {}

# --- Pydantic Schemas ---
class PopularityRequest(BaseModel):
    vote_average: float
    vote_count: int

class PopularityResponse(BaseModel):
    is_popular: int
    prediction_probability: float

class RecommendationRequest(BaseModel):
    movie_title: str
    top_n: int = 10

# --- Startup Event ---
@app.on_event("startup")
async def startup_event():
    global popularity_model, cosine_sim, movies_df, title_to_index
    try:
        # Load Popularity Classifier
        with open(POPULARITY_MODEL_PATH, 'rb') as file:
            popularity_model = pickle.load(file)
            
        # Load Recommendation Artifacts
        with open(RECOMMENDATION_MODEL_PATH, 'rb') as file:
            data = pickle.load(file)
            cosine_sim = data['similarity_matrix']
            movies_df = data['dataframe']

        title_to_index = pd.Series(movies_df.index, index=movies_df['title']).drop_duplicates()
        print("All models loaded successfully.")
    except Exception as e:
        print(f"FATAL ERROR: Failed to load models. Ensure 'dsp_pipeline.py' was run. Error: {e}")
        raise RuntimeError("Model loading failed.")

# --- API Endpoints ---

@app.post("/predict/popularity", response_model=PopularityResponse)
def predict_popularity(request: PopularityRequest):
    """Predicts if a movie is popular (Class 1) or not (Class 0)."""
    try:
        features = pd.DataFrame([[request.vote_average, request.vote_count]], 
                                columns=['vote_average', 'vote_count'])
        
        prediction = popularity_model.predict(features)[0]
        # Get probability for the positive class (Class 1)
        probability = popularity_model.predict_proba(features)[0][1]

        # NOTE: Implement logging to your PostgreSQL database here!
        
        return PopularityResponse(
            is_popular=int(prediction), 
            prediction_probability=round(probability, 4)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Popularity prediction failed: {e}")


@app.post("/predict/recommend", response_model=List[str])
def get_recommendations(request: RecommendationRequest):
    """Returns a list of content-based movie recommendations."""
    movie_title = request.movie_title
    top_n = request.top_n
    
    if movie_title not in title_to_index:
        # Handle unknown movie and suggest alternatives
        suggestions = movies_df[movies_df['title'].str.contains(movie_title, case=False, na=False)]['title'].head(5).tolist()
        if suggestions:
            raise HTTPException(status_code=404, detail=f"Movie '{movie_title}' not found. Did you mean: {', '.join(suggestions)}?")
        else:
            raise HTTPException(status_code=404, detail=f"Movie '{movie_title}' not found in the dataset.")

    try:
        idx = title_to_index[movie_title]
        sim_scores = list(enumerate(cosine_sim[idx]))
        sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
        sim_scores = sim_scores[1:top_n + 1] # Skip the 1st (itself)
        
        movie_indices = [i[0] for i in sim_scores]
        recommended_titles = movies_df['title'].iloc[movie_indices].tolist()

        # NOTE: Implement logging to your PostgreSQL database here!
        
        return recommended_titles
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {e}")
