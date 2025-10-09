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


def clean_text(text):
    """Clean and tokenize text data for TF-IDF."""
    if isinstance(text, float) and np.isnan(text):
        return ""
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = text.lower()
    tokens = text.split()
    lemmatizer = WordNetLemmatizer()
    stop_words = set(stopwords.words('english'))
    
    cleaned_tokens = [lemmatizer.lemmatize(w) for w in tokens if w not in stop_words]
    return " ".join(cleaned_tokens)


try:
    df = pd.read_csv('movies.csv')
except FileNotFoundError:
    print("Error: movies.csv not found. Please ensure it is in the same directory.")
    exit()


df['overview'] = df['overview'].fillna('')
df['vote_average'] = df['vote_average'].fillna(df['vote_average'].mean())
df['vote_count'] = df['vote_count'].fillna(df['vote_count'].median())
df['popularity'] = df['popularity'].fillna(df['popularity'].mean())
df['clean_overview'] = df['overview'].apply(clean_text)


X_text = df['clean_overview']
X_numeric = df[['vote_average', 'vote_count']]
y = df['popularity']


tfidf = TfidfVectorizer(max_features=5000)
X_text_transformed = tfidf.fit_transform(X_text)


X_combined = hstack([X_text_transformed, X_numeric.values])


print("Training model...")
model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
model.fit(X_combined, y)
print("Model training complete.")


joblib.dump(model, 'random_forest_model.pkl')
joblib.dump(tfidf, 'tfidf_vectorizer.pkl')
print("Model and vectorizer saved as 'random_forest_model.pkl' and 'tfidf_vectorizer.pkl'.")