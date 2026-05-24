# RAG Q&A System

A full-stack Retrieval Augmented Generation (RAG) application that enables users to upload PDF documents and ask questions about their content using local LLMs.

## 🎯 Features

- **PDF Upload & Processing**: Upload PDF files and automatically extract, chunk, and embed content
- **Semantic Search**: Find relevant document sections using vector similarity
- **LLM-Powered Answers**: Generate contextual answers using Ollama with llama3.2:3b
- **Source Citations**: Get direct references to the sources used in answers
- **Chat History**: Track all conversations and view previous Q&A
- **Session Management**: Maintain separate sessions for different users
- **Async Processing**: Background job processing with Inngest
- **Responsive UI**: Clean Streamlit interface with real-time updates

## 🏗️ Architecture

```
┌──────────────────────────┐
│   Streamlit Frontend      │
│  (http://localhost:8501)  │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│    FastAPI Backend       │
│  (http://localhost:8000) │
└────────────┬─────────────┘
             │
    ┌────────┼────────┐
    ▼        ▼        ▼
┌─────┐ ┌───────┐ ┌──────┐
│Inngest │ Qdrant │ Ollama │
│ Jobs   │Vector │  LLM   │
└────────┴────────┴───────┘
```

### Components

- **Frontend**: Streamlit web application for user interaction
- **Backend**: FastAPI server for API endpoints
- **Async Jobs**: Inngest for background PDF processing and queries
- **Vector Database**: Qdrant for semantic search on document embeddings
- **LLM**: Ollama running llama3.2:3b for answer generation
- **Embeddings**: Ollama's nomic-embed-text model for text embeddings

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Or: Python 3.13+, Ollama, Qdrant, Inngest

### With Docker Compose (Recommended)

```bash
# Clone the repository
cd rag

# Create .env file (if needed)
cp .env.example .env

# Start all services
docker-compose up -d

# Wait for Ollama to pull models (2-5 minutes on first run)
docker-compose logs ollama-init -f

# Access the application
# Frontend: http://localhost:8501
# API Docs: http://localhost:8000/docs
# Inngest Dev: http://localhost:8288
```

Or use the quick start script:
```bash
chmod +x start.sh
./start.sh
```

### Without Docker (Local Development)

1. **Install dependencies**:
```bash
pip install -r requirements.txt
# Or with uv:
uv sync
```

2. **Start Ollama** (separately):
```bash
# On macOS
brew install ollama
ollama serve

# Then in another terminal:
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

3. **Start Qdrant** (separately):
```bash
docker run -d -p 6333:6333 qdrant/qdrant
```

4. **Start Inngest** (optional, for async processing):
```bash
docker run -p 8288:8288 inngest/inngest inngest dev
```

5. **Start Backend**:
```bash
uvicorn main:app --reload
```

6. **Start Frontend** (in another terminal):
```bash
streamlit run frontend/app.py
```

## 📖 Usage

### 1. Upload a PDF
- Go to http://localhost:8501
- Click "Upload a PDF file" in the sidebar
- Select and upload a PDF document
- Wait for processing to complete

### 2. Ask Questions
- Type your question in the text area
- Click "🔍 Ask Question"
- View the generated answer with source citations

### 3. View Chat History
- Click the "📜 Chat History" tab
- View all previous Q&A interactions
- Expand any conversation to see details

### 4. Manage Settings
- Adjust **Chunk Size**: How large each text segment is
- Adjust **Chunk Overlap**: How much overlap between chunks
- Adjust **Top K Results**: How many sources to use for answer generation

## 🔌 API Endpoints

### Health Check
```
GET /api/health
```
Returns service status.

### Upload & Process PDF
```
POST /api/ingest
Content-Type: multipart/form-data

Parameters:
- file: PDF file (binary)
- file_id: Unique identifier for the file
- filename: Original filename
- session_id: User session identifier

Response:
{
  "status": "ingesting",
  "file_id": "...",
  "filename": "...",
  "message": "File is being processed in the background"
}
```

### Query Documents
```
POST /api/query
Content-Type: application/json

{
  "question": "What is the main topic?",
  "session_id": "...",
  "file_ids": ["file_id_1", "file_id_2"],
  "top_k": 3
}

Response:
{
  "answer": "The main topic is...",
  "sources": [
    {
      "file": "document.pdf",
      "text": "Relevant excerpt...",
      "score": 0.92,
      "chunk_number": 5,
      "page": 5
    }
  ]
}
```

## 📁 Project Structure

```
rag/
├── main.py                 # FastAPI app entry point
├── pyproject.toml         # Python dependencies
├── docker-compose.yml     # Docker services
├── Dockerfile             # Container image
├── .env                   # Environment variables
├── .env.example          # Example env file
│
├── core/
│   └── config.py         # Configuration and settings
│
├── api/
│   └── routes/
│       ├── __init__.py
│       └── rag.py        # RAG routes and Inngest functions
│
├── frontend/
│   └── app.py            # Streamlit UI
│
└── README.md             # This file
```

## ⚙️ Configuration

Edit `.env` file to customize:

```env
# Inngest
INNGEST_ENV=development
INNGEST_BASE_URL=http://localhost:8288

# Ollama (LLM Server)
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=llama3.2:3b
EMBED_MODEL=nomic-embed-text

# Qdrant (Vector Database)
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION=rag_docs

# URLs
BACKEND_URL=http://localhost:8000
FRONTEND_URL=http://localhost:8501
```

## 🔍 How It Works

### PDF Ingestion Process
1. User uploads PDF via Streamlit
2. File is sent to `/api/ingest` endpoint
3. Inngest function is triggered for async processing:
   - Extract text using PyPDF2 or pdfplumber
   - Split text into overlapping chunks (512 chars, 100 char overlap)
   - Create embeddings using Ollama's nomic-embed-text
   - Store chunks and embeddings in Qdrant
4. Frontend shows processing status

### Query Processing
1. User asks a question in Streamlit
2. Question sent to `/api/query` endpoint
3. Inngest function is triggered:
   - Create embedding for the question
   - Search Qdrant for similar chunks (top-k)
   - Pass question + context to Ollama's LLM
   - Generate answer with context awareness
   - Return answer with source citations
4. Display answer and sources in UI

### Fallback Behavior
- If Inngest is unavailable, functions process synchronously
- Supports multiple PDF libraries (PyPDF2, pdfplumber)
- Clear error messages in UI and logs

## 🧪 Testing

### Test PDF Upload
```bash
curl -X POST "http://localhost:8000/api/ingest" \
  -F "file=@sample.pdf" \
  -F "file_id=test123" \
  -F "filename=sample.pdf" \
  -F "session_id=session123"
```

### Test Query
```bash
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is this document about?",
    "session_id": "session123",
    "file_ids": ["test123"],
    "top_k": 3
  }'
```

### Check Health
```bash
curl http://localhost:8000/api/health
```

## 📊 Monitoring

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f app
docker-compose logs -f frontend
docker-compose logs -f ollama
```

### Access Inngest Dev UI
- Open http://localhost:8288 to see async jobs

### API Documentation
- OpenAPI docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 🛑 Stopping Services

```bash
# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

## 🐛 Troubleshooting

### Ollama Models Not Loading
```bash
# Check Ollama status
docker-compose logs ollama

# Manually pull models
docker-compose exec ollama ollama pull llama3.2:3b
docker-compose exec ollama ollama pull nomic-embed-text
```

### Slow Responses
- First request may be slow while Ollama warms up
- Larger PDFs take more time to process
- Increase `top_k` for more context (slower)
- Decrease `chunk_size` for more specific results

### Port Already in Use
- Change ports in `docker-compose.yml`
- Or stop other services using those ports

### Memory Issues
- Ensure Docker has 8GB+ RAM available
- llama3.2:3b requires ~2-3GB
- Reduce model size if needed

## 📝 Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `INNGEST_ENV` | development | Inngest environment |
| `INNGEST_BASE_URL` | http://localhost:8288 | Inngest server URL |
| `OLLAMA_BASE_URL` | http://localhost:11434 | Ollama API endpoint |
| `LLM_MODEL` | llama3.2:3b | LLM model name |
| `EMBED_MODEL` | nomic-embed-text | Embedding model |
| `QDRANT_HOST` | localhost | Vector DB host |
| `QDRANT_PORT` | 6333 | Vector DB port |
| `QDRANT_COLLECTION` | rag_docs | Vector DB collection |
| `BACKEND_URL` | http://localhost:8000 | Backend URL |
| `FRONTEND_URL` | http://localhost:8501 | Frontend URL |

## 🚀 Performance Tips

- **Chunk Size**: 256-1024 chars (balance between context and specificity)
- **Chunk Overlap**: 50-200 chars (helps with continuity)
- **Top-K Results**: 3-5 (more sources = better context but slower)
- **Model Selection**: llama3.2:3b is fast but smaller; use larger models for better quality

## 📚 Advanced Configuration

### Using Different Models
Edit `.env`:
```env
LLM_MODEL=neural-chat:latest
EMBED_MODEL=all-minilm:22m
```

### Custom Qdrant Configuration
See `core/config.py` for Qdrant settings.

### Scaling
- Deploy Ollama separately for better resource management
- Use managed Qdrant service
- Run Inngest separately for better throughput

## 🤝 Contributing

1. Create a feature branch
2. Make changes
3. Test with `docker-compose up`
4. Submit pull request

## 📄 License

[Add your license here]

## 🆘 Support

- Check logs: `docker-compose logs -f`
- Review IMPLEMENTATION.md for architecture details
- Check API docs: http://localhost:8000/docs

## 🗺️ Roadmap

- [ ] Support for multiple document types (DOCX, TXT, MD)
- [ ] User authentication
- [ ] Document management features
- [ ] Query result filtering
- [ ] Answer quality scoring
- [ ] Export capabilities
- [ ] Multi-language support
- [ ] Performance analytics

---

**Made with ❤️ for RAG enthusiasts**
