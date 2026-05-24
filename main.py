import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import inngest
import inngest.fast_api
from dotenv import load_dotenv
import os
from api.routes import router
from api.routes.rag import inngest_client, rag_ingest_pdf, rag_query_documents

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn")

# Initialize FastAPI app
app = FastAPI(
    title="RAG API",
    description="Retrieval Augmented Generation API for PDF Q&A",
    version="0.1.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router)

# Serve Inngest functions
inngest.fast_api.serve(app, inngest_client, [rag_ingest_pdf, rag_query_documents])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "RAG API is running",
        "docs": "/docs",
        "api_prefix": "/api",
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
    )
