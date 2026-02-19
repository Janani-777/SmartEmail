import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import pickle

# Sample training data (we expand later)
data = {
    "text": [
        "Your interview is scheduled tomorrow",
        "Electricity bill due on 15th",
        "50% discount on shoes",
        "Your Amazon order has shipped",
        "Meeting scheduled at 3 PM",
        "Assignment submission deadline",
        "Credit card transaction alert",
        "Happy birthday bro!",
        "LinkedIn connection request"
    ],
    "category": [
        "Career",
        "Bills & Subscriptions",
        "Promotions & Marketing",
        "Shopping & Orders",
        "Events & Meetings",
        "Academic",
        "Finance",
        "Personal",
        "Social & Networking"
    ]
}

df = pd.DataFrame(data)

vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(df["text"])

model = LogisticRegression()
model.fit(X, df["category"])

pickle.dump((vectorizer, model), open("saved_model.pkl", "wb"))

print("Model trained and saved successfully!")
