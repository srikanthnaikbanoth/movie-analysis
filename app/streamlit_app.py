import os
from datetime import datetime, timedelta
from typing import List, Dict

import pandas as pd
import requests
import streamlit as st


API_BASE_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
FASTAPI_PREDICT_URL = f"{API_BASE_URL}/predict"
FASTAPI_HISTORY_URL = f"{API_BASE_URL}/past-predictions"
API_TIMEOUT = float(os.getenv("API_TIMEOUT_SECONDS", "20"))

st.set_page_config(
    page_title="Movie Popularity Predictor",
    layout="wide"
)

def _call_predict_api(records: List[Dict], source: str = "webapp", file_name: str | None = None):
    payload = {"source": source, "records": records}
    if file_name:
        payload["file_name"] = file_name
    response = requests.post(FASTAPI_PREDICT_URL, json=payload, timeout=API_TIMEOUT)
    return response


@st.cache_data(ttl=300)
def fetch_prediction_history(start_iso: str | None, end_iso: str | None, source: str, limit: int = 200):
    params = {"limit": limit, "source": source}
    if start_iso:
        params["start_date"] = start_iso
    if end_iso:
        params["end_date"] = end_iso
    response = requests.get(FASTAPI_HISTORY_URL, params=params, timeout=API_TIMEOUT)
    if response.status_code != 200:
        raise RuntimeError(response.text)
    body = response.json()
    return pd.DataFrame(body.get("items", []))


st.title("Movie Popularity Predictor")
st.caption("FastAPI backend • Streamlit frontend • PostgreSQL storage")
st.markdown("---")

tab1, tab2, tab3 = st.tabs(["Single Prediction", "Batch Prediction", "Prediction History"])


with tab1:
    st.header("Predict a Single Movie's Popularity")
    with st.form(key='movie_form'):
        overview_text = st.text_area(
            "Movie Overview/Synopsis",
            "A small town sheriff battles a ruthless outlaw who has returned for a final bloody confrontation.",
            height=200
        )
        col1, col2 = st.columns(2)
        with col1:
            vote_average = st.slider("Average Vote Score (1.0 to 10.0)", 1.0, 10.0, 7.5, 0.1)
        with col2:
            vote_count = st.number_input("Vote Count (Minimum 100)", 100, value=2500, step=100)
        submit_button = st.form_submit_button(label='Get Popularity Prediction')

    if submit_button:
        if not overview_text:
            st.error("Please provide a movie overview.")
        else:
            record = [{"overview": overview_text, "vote_average": vote_average, "vote_count": vote_count}]
            try:
                response = _call_predict_api(record, source="webapp")
                if response.status_code == 200:
                    result = response.json()
                    summary = result.get("summary", {})
                    st.success(f"Request ID: {result.get('request_id')}")
                    st.metric("Predicted Popularity", f"{result.get('predicted_popularity', 0):.4f}")
                    df = pd.DataFrame(result.get("predictions", []))
                    if not df.empty:
                        st.dataframe(df[["overview", "vote_average", "vote_count", "predicted_popularity"]])
                        st.caption(f"Mean: {summary.get('mean_prediction', 0):.4f}  •  Max: {summary.get('max_prediction', 0):.4f}  •  Min: {summary.get('min_prediction', 0):.4f}")
                else:
                    st.error(f"Error calling API. Status: {response.status_code}")
                    st.json(response.json())
            except requests.exceptions.ConnectionError:
                st.error(f"Connection Error: Could not connect to the API service at {API_BASE_URL}.")
            except requests.exceptions.ReadTimeout:
                st.error(f"API timed out after {API_TIMEOUT}s. Try again or increase API_TIMEOUT_SECONDS.")
            except Exception as e:
                st.error(f"An unexpected error occurred: {e}")


with tab2:
    st.header("Predict Popularity for a Batch of Movies")
    uploaded_file = st.file_uploader("Upload a CSV file with `overview`, `vote_average`, `vote_count` columns.", type="csv")
    if uploaded_file is not None:
        try:
            df = pd.read_csv(uploaded_file)
            required_cols = {'overview', 'vote_average', 'vote_count'}
            if not required_cols.issubset(df.columns):
                st.error(f"CSV must contain: {', '.join(required_cols)}")
            else:
                st.success("CSV file validated!")
                if st.button("Run Batch Prediction"):
                    try:
                        records = df[['overview', 'vote_average', 'vote_count']].to_dict(orient='records')
                        response = _call_predict_api(records, source="webapp", file_name=getattr(uploaded_file, 'name', None))
                        if response.status_code != 200:
                            st.error(f"Batch prediction failed: {response.status_code}")
                            st.json(response.json())
                        else:
                            body = response.json()
                            result_df = pd.DataFrame(body.get('predictions', []))
                            st.success(f"Processed {len(result_df)} rows | Request ID: {body.get('request_id')}")
                            st.dataframe(result_df)
                            st.download_button(
                                "Download results",
                                result_df.to_csv(index=False).encode('utf-8'),
                                'prediction_results.csv',
                                'text/csv'
                            )
                    except requests.exceptions.RequestException as exc:
                        st.error(f"API call failed: {exc}")
        except Exception as e:
            st.error(f"Error processing file: {e}")


with tab3:
    st.header("View Past Predictions")
    default_end = datetime.utcnow()
    default_start = default_end - timedelta(days=7)
    col_start, col_end, col_source = st.columns([1, 1, 1])
    with col_start:
        start_date = st.date_input("Start date", default_start.date())
    with col_end:
        end_date = st.date_input("End date", default_end.date())
    with col_source:
        source_filter = st.selectbox("Prediction source", ["all", "webapp", "scheduled", "api"])

    if st.button("Fetch History"):
        start_iso = datetime.combine(start_date, datetime.min.time()).isoformat()
        end_iso = datetime.combine(end_date, datetime.max.time()).isoformat()
        try:
            history_df = fetch_prediction_history(start_iso, end_iso, source_filter)
            if history_df.empty:
                st.info("No prediction history found for the selected filters.")
            else:
                st.dataframe(history_df, use_container_width=True)
        except Exception as exc:
            st.error(f"Unable to load past predictions: {exc}")

st.markdown("---")
st.caption("Backend: FastAPI | Frontend: Streamlit | Database: PostgreSQL")
