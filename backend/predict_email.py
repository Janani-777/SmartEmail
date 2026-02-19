import joblib

# Load model and vectorizer
model = joblib.load("email_classifier.pkl")
vectorizer = joblib.load("tfidf_vectorizer.pkl")

def predict_email(text):
    text_vector = vectorizer.transform([text])
    prediction = model.predict(text_vector)
    return prediction[0]

# Test example
sample_email = """
Check out the latest collection"""

result = predict_email(sample_email)

print("Predicted Category:", result)
