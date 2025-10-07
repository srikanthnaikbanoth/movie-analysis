import pandas as pd
import numpy as np
import joblib
import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from scipy.sparse import hstack
import re
import nltk
nltk.download('stopwords')
nltk.download('wordnet')

# --- 1. Data Cleaning and Preprocessing ---
def clean_text(text):
    """Clean and tokenize text data for TF-IDF."""
    if isinstance(text, float) and np.isnan(text):
        return ""
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = text.lower()
    
    tokens = text.split()
    
    # Simple lemmatization and stopword removal (mimicking the notebook's imports)
    lemmatizer = WordNetLemmatizer()
    stop_words = set(stopwords.words('english'))
    
    cleaned_tokens = [lemmatizer.lemmatize(w) for w in tokens if w not in stop_words]
    return " ".join(cleaned_tokens)

# Load data (Assuming 'movies.csv' is in the current directory)
try:
    df = pd.read_csv('movies.csv')
except FileNotFoundError:
    print("Error: movies.csv not found. Please ensure it is in the same directory.")
    exit()

# Handle missing data by filling NaNs
df['overview'] = df['overview'].fillna('')
df['vote_average'] = df['vote_average'].fillna(df['vote_average'].mean())
df['vote_count'] = df['vote_count'].fillna(df['vote_count'].median())
df['popularity'] = df['popularity'].fillna(df['popularity'].mean())

# Apply text preprocessing
df['clean_overview'] = df['overview'].apply(clean_text)

# Define features (X) and target (y)
X_text = df['clean_overview']
X_numeric = df[['vote_average', 'vote_count']]
y = df['popularity']

# --- 2. Feature Engineering (TF-IDF Vectorization) ---
tfidf = TfidfVectorizer(max_features=5000)
X_text_transformed = tfidf.fit_transform(X_text)

# Dimensionality Reduction (Optional/Skipped for simplicity, but mentioned in notebook for large datasets)
# from sklearn.decomposition import TruncatedSVD
# svd = TruncatedSVD(n_components=100)
# X_text_final = svd.fit_transform(X_text_transformed)

X_combined = hstack([X_text_transformed, X_numeric.values])

# --- 3. Model Training (Random Forest Regressor) ---
print("Training model...")
model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
model.fit(X_combined, y)
print("Model training complete.")

# --- 4. Save Model and Preprocessing Artifacts ---
joblib.dump(model, 'random_forest_model.pkl')
joblib.dump(tfidf, 'tfidf_vectorizer.pkl')
print("Model and vectorizer saved as 'random_forest_model.pkl' and 'tfidf_vectorizer.pkl'.")

# NOTE: For an actual API, we need the column order for prediction consistency. 
# We'll rely on the manual handling in api.py for the small number of numeric features.