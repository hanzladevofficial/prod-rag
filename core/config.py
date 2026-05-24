from dotenv import load_dotenv
import os

load_dotenv()

# Inngest Configuration
INNGEST_ENV = os.getenv("INNGEST_ENV", "development")
INNGEST_BASE_URL = os.getenv("INNGEST_BASE_URL", "http://localhost:8288")

# Ollama Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2:3b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")

# Qdrant Vector Database Configuration
QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "rag_docs")

# Backend URL
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Frontend URL
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:8501")
