import streamlit as st
import requests
import json
import pandas as pd

# --- Configuration ---
FASTAPI_URL = "http://127.0.0.1:8000/predict"

st.set_page_config(
    page_title="Movie Popularity Predictor",
    layout="wide"
)

# --- Frontend Logic ---

st.title("🎬 FastAPI + Streamlit: Movie Popularity Predictor")
st.markdown("---")
st.markdown(
    """
    Enter the details for a movie below. The app will use the trained **Random Forest Regressor** model hosted on the FastAPI backend to predict its popularity score.
    """
)

# Input fields
with st.form(key='movie_form'):
    # Text input for overview
    overview_text = st.text_area(
        "Movie Overview/Synopsis",
        "A small town sheriff battles a ruthless outlaw who has returned for a final bloody confrontation. The fate of the entire town rests on his moral courage.",
        height=200
    )

    # Numerical inputs
    col1, col2 = st.columns(2)
    with col1:
        vote_average = st.slider(
            "Average Vote Score (1.0 to 10.0)",
            min_value=1.0,
            max_value=10.0,
            value=7.5,
            step=0.1
        )
    with col2:
        vote_count = st.number_input(
            "Vote Count (Minimum 100)",
            min_value=100,
            value=2500,
            step=100
        )

    submit_button = st.form_submit_button(label='Get Popularity Prediction')

# Process form submission
if submit_button:
    if not overview_text:
        st.error("Please provide a movie overview.")
    else:
        # Data payload matching the FastAPI Pydantic model
        payload = {
            "overview": overview_text,
            "vote_average": vote_average,
            "vote_count": vote_count
        }

        try:
            # Send POST request to FastAPI
            response = requests.post(FASTAPI_URL, json=payload)
            
            if response.status_code == 200:
                result = response.json()
                predicted_popularity = result.get('predicted_popularity')
                
                # Display result
                st.markdown("---")
                st.subheader("Prediction Result")
                st.metric(
                    label="Predicted Popularity Score (TMDB Scale)", 
                    value=f"{predicted_popularity:.4f} 🔥"
                )
                
                st.caption(f"Note: This is a raw score, higher typically means more popular/trending.")

            else:
                st.error(f"Error calling API. Status code: {response.status_code}")
                st.json(response.json())
        
        except requests.exceptions.ConnectionError:
            st.error("Connection Error: Could not connect to FastAPI server.")
            st.warning("Please ensure your FastAPI application is running in a separate terminal: `uvicorn api:app --reload`")
        except Exception as e:
            st.error(f"An unexpected error occurred: {e}")

st.markdown("---")
st.caption("Backend: FastAPI | Frontend: Streamlit")