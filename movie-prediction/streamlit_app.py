import streamlit as st
import requests
from typing import List, Dict, Any

# --- Configuration ---
API_URL = "http://localhost:8000" 

# --- Helper Functions for API Calls ---

def get_popularity_prediction(vote_avg: float, vote_count: int) -> Dict[str, Any]:
    """Calls the FastAPI Popularity Prediction endpoint."""
    try:
        response = requests.post(f"{API_URL}/predict/popularity", json={
            "vote_average": vote_avg,
            "vote_count": vote_count
        })
        response.raise_for_status() 
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Error connecting to Popularity API. Is FastAPI running at {API_URL}? Details: {e}")
        return {}

def get_recommendations(title: str, top_n: int) -> List[str]:
    """Calls the FastAPI Recommendation endpoint."""
    try:
        response = requests.post(f"{API_URL}/predict/recommend", json={
            "movie_title": title,
            "top_n": top_n
        })
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as e:
        if response.status_code == 404:
            st.warning(response.json().get('detail', 'Movie not found.'))
        else:
            st.error(f"Error getting recommendations: {e}")
        return []
    except requests.exceptions.RequestException as e:
        st.error(f"Error connecting to Recommendation API. Is FastAPI running at {API_URL}? Details: {e}")
        return []

# --- Streamlit App Layout ---

st.set_page_config(
    page_title="DSP Movie Predictor",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🎬 Movie Analysis & Prediction Service")
st.markdown("This Streamlit app serves as the **User Interface** for your DSP project, consuming predictions from the **FastAPI Model Service**.")

# --- Tab View for Hybrid Prediction ---
tab1, tab2 = st.tabs(["Popularity Prediction", "Movie Recommendation"])

# ==============================================================================
# TAB 1: Popularity Prediction
# ==============================================================================
with tab1:
    st.header("Is This Movie Going to Be Popular? (Classification)")

    col1, col2 = st.columns(2)

    with col1:
        # Input for vote average
        vote_avg = st.slider(
            "Average User Rating (0-10)", 
            min_value=0.0, max_value=10.0, value=7.5, step=0.1
        )
    
    with col2:
        # Input for vote count 
        vote_count = st.number_input(
            "Number of User Votes",
            min_value=0, max_value=100000, value=2000, step=100
        )

    if st.button("Predict Popularity", use_container_width=True, type="primary"):
        with st.spinner('Calculating popularity...'):
            prediction_data = get_popularity_prediction(vote_avg, vote_count)
            
            if prediction_data:
                is_popular = prediction_data['is_popular']
                probability = prediction_data['prediction_probability']
                
                # Display Results
                st.subheader("Prediction Result")
                
                if is_popular == 1:
                    st.success(f"Prediction: 🚀 POPULAR")
                    st.metric("Confidence Score (P=1)", f"{probability*100:.2f}%")
                    st.balloons()
                else:
                    st.info(f"Prediction: 🍿 NOT POPULAR")
                    st.metric("Confidence Score (P=1)", f"{probability*100:.2f}%")
                
                st.caption(f"Predicted based on two features (vote_average and vote_count) by the Random Forest Classifier.")

# ==============================================================================
# TAB 2: Movie Recommendation
# ==============================================================================
with tab2:
    st.header("Get Content-Based Recommendations")
    
    # Input for Movie Title
    movie_title = st.text_input(
        "Enter a Movie Title (e.g., The Shawshank Redemption, Avatar)",
        value="The Shawshank Redemption"
    )
    
    # Input for Top N recommendations
    top_n = st.slider(
        "Number of Recommendations to Display",
        min_value=1, max_value=25, value=10
    )

    if st.button("Find Recommendations", use_container_width=True, type="secondary"):
        if movie_title:
            with st.spinner(f'Searching for {top_n} movies similar to "{movie_title}"...'):
                recommendations = get_recommendations(movie_title, top_n)
                
                if recommendations:
                    st.subheader(f"Top {len(recommendations)} Recommendations")
                    
                    # Display recommendations as a numbered list
                    for i, title in enumerate(recommendations):
                        st.markdown(f"**{i+1}.** {title}")
                else:
                    st.warning("Please verify the movie title is correct and present in your dataset.")

st.sidebar.markdown("### Project Components")
st.sidebar.markdown("- **dsp_pipeline.py:** Scheduled data ingestion & model training.")
st.sidebar.markdown("- **api_service.py:** Model as a service (FastAPI).")
st.sidebar.markdown("- **streamlit_app.py:** User Interface.")
