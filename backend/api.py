from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Allow frontend (React) to access backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
from gmail_classifier import get_dashboard_data
from fastapi import Query

@app.get("/dashboard")
def dashboard(days: int = Query(10)):
    return get_dashboard_data(days)
