from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import app.db.models
from app.db.database import engine, Base
from app.api.repositories import router as repositories_router

# Initialize database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CodeMind AI API",
    description="AI-powered software repository analysis platform API",
    version="1.0.0"
)

# CORS configuration for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allow all origins for dev flexibility
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(repositories_router)

@app.get("/")
def read_root():
    return {
        "status": "online",
        "name": "CodeMind AI API",
        "version": "1.0.0",
        "documentation": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
