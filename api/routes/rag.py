import logging
from typing import Optional
from pydantic import BaseModel
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
import inngest
import tempfile
import os

from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, Settings
from llama_index.core.storage import StorageContext
from llama_index.vector_stores.qdrant import QdrantVectorStore
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama
from llama_index.core.node_parser import SimpleNodeParser
from qdrant_client import QdrantClient

from core.config import (
    OLLAMA_BASE_URL,
    LLM_MODEL,
    EMBED_MODEL,
    QDRANT_HOST,
    QDRANT_PORT,
    QDRANT_COLLECTION,
)

router = APIRouter(prefix="/api", tags=["RAG"])

logger = logging.getLogger("uvicorn")

# Initialize llama-index components
embed_model = OllamaEmbedding(
    model_name=EMBED_MODEL,
    base_url=OLLAMA_BASE_URL,
    request_timeout=60.0,
)

llm = Ollama(
    model=LLM_MODEL,
    base_url=OLLAMA_BASE_URL,
    temperature=0.3,  # Very low for consistent, fast responses
    context_window=2048,
    request_timeout=180.0,
)

# Set global settings
Settings.embed_model = embed_model
Settings.llm = llm

# Initialize Qdrant client and vector store
qdrant_client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
vector_store = QdrantVectorStore(
    client=qdrant_client,
    collection_name=QDRANT_COLLECTION,
)


# Pydantic models
class IngestRequest(BaseModel):
    file_id: str
    filename: str
    session_id: str


class QueryRequest(BaseModel):
    question: str
    session_id: str
    file_ids: list[str]
    top_k: int = 2  # Reduced from 3 to 2 for faster processing


class QueryResponse(BaseModel):
    answer: str
    sources: list[dict]


# Inngest functions
def get_inngest_client() -> inngest.Inngest:
    """Get or create Inngest client"""
    return inngest.Inngest(
        app_id="rag-app",
        logger=logger,
        is_production=False,
    )


inngest_client = get_inngest_client()


@inngest_client.create_function(
    fn_id="rag/ingest_pdf",
    trigger=inngest.TriggerEvent(event="rag/ingest_pdf"),
)
async def rag_ingest_pdf(ctx: inngest.Context):
    """
    Inngest function to process PDF ingestion using llama-index
    """
    event_data = ctx.event.data
    file_id = event_data.get("file_id")
    filename = event_data.get("filename")
    file_path = event_data.get("file_path")
    
    logger.info(f"Starting PDF ingestion for {filename} (ID: {file_id})")
    
    try:
        result = await ctx.step.run(
            "load_and_index_pdf",
            load_and_index_pdf,
            file_path,
            file_id,
            filename,
        )
        
        logger.info(f"Successfully ingested {result['nodes_count']} nodes for {filename}")
        return {
            "status": "success",
            "file_id": file_id,
            "nodes_processed": result["nodes_count"],
            "message": "PDF ingested and indexed successfully"
        }
    
    except Exception as e:
        logger.error(f"Error ingesting PDF {filename}: {str(e)}")
        return {"status": "failed", "file_id": file_id, "error": str(e)}


@inngest_client.create_function(
    fn_id="rag/query_documents",
    trigger=inngest.TriggerEvent(event="rag/query_documents"),
)
async def rag_query_documents(ctx: inngest.Context):
    """
    Inngest function to process queries
    """
    event_data = ctx.event.data
    question = event_data.get("question")
    file_ids = event_data.get("file_ids", [])
    top_k = event_data.get("top_k", 2)
    
    logger.info(f"Processing query: {question}")
    
    try:
        result = await ctx.step.run(
            "query_index",
            query_index,
            question,
            top_k,
        )
        
        logger.info(f"Query processed successfully")
        return {
            "status": "success",
            "answer": result["answer"],
            "sources": result["sources"],
        }
    
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        return {
            "status": "failed",
            "answer": "An error occurred while processing your query.",
            "sources": [],
            "error": str(e),
        }


# Helper functions
def load_and_index_pdf(file_path: str, file_id: str, filename: str) -> dict:
    """
    Load PDF and index using llama-index
    """
    try:
        temp_dir = tempfile.mkdtemp()
        
        import shutil
        temp_file = os.path.join(temp_dir, os.path.basename(file_path))
        shutil.copy(file_path, temp_file)
        
        documents = SimpleDirectoryReader(temp_dir).load_data()
        
        if not documents:
            raise ValueError(f"No documents loaded from {filename}")
        
        # Optimize chunking for faster embedding
        node_parser = SimpleNodeParser.from_defaults(
            chunk_size=256,  # Smaller chunks = faster embeddings
            chunk_overlap=50,
        )
        
        nodes = node_parser.get_nodes_from_documents(documents)
        
        for node in nodes:
            node.metadata["file_id"] = file_id
            node.metadata["filename"] = filename
        
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        index = VectorStoreIndex(
            nodes=nodes,
            storage_context=storage_context,
            show_progress=True,
        )
        
        shutil.rmtree(temp_dir)
        
        logger.info(f"Indexed {len(nodes)} nodes from {filename}")
        
        return {
            "nodes_count": len(nodes),
            "file_id": file_id,
            "filename": filename,
        }
    
    except Exception as e:
        logger.error(f"Error loading and indexing PDF: {str(e)}")
        raise


def query_index(question: str, top_k: int = 2) -> dict:
    """
    Query the vector index - optimized for speed
    """
    try:
        logger.info(f"[QUERY] Starting query for: {question}")
        
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        index = VectorStoreIndex.from_vector_store(vector_store=vector_store)
        
        # Use simpler response mode for faster generation
        query_engine = index.as_query_engine(
            similarity_top_k=top_k,
            response_mode="compact",
            streaming=False,
        )
        
        logger.info(f"[QUERY] Executing query engine...")
        response = query_engine.query(question)
        logger.info(f"[QUERY] Query completed")
        
        sources = []
        if hasattr(response, 'source_nodes') and response.source_nodes:
            for node in response.source_nodes:
                source_text = node.node.get_content()
                metadata = node.node.metadata
                
                sources.append({
                    "file": metadata.get("filename", "Unknown"),
                    "text": source_text[:300],  # Reduced from 500
                    "score": float(node.score) if node.score else 0.0,
                })
        
        answer_text = str(response)
        logger.info(f"[QUERY] Generated answer with {len(sources)} sources")
        
        return {
            "answer": answer_text,
            "sources": sources,
        }
    
    except Exception as e:
        logger.error(f"[QUERY] Error querying index: {str(e)}", exc_info=True)
        raise


# API Endpoints
@router.post("/ingest")
async def ingest_pdf(
    file: UploadFile = File(...),
    file_id: str = Form(...),
    filename: str = Form(...),
    session_id: str = Form(...),
):
    """
    Upload and ingest a PDF file
    """
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        try:
            inngest_client.send_sync(
                inngest.Event(
                    name="rag/ingest_pdf",
                    data={
                        "file_id": file_id,
                        "filename": filename,
                        "file_path": tmp_path,
                        "session_id": session_id,
                    },
                )
            )
        except Exception as e:
            logger.warning(f"Could not trigger Inngest: {str(e)}")
            result = load_and_index_pdf(tmp_path, file_id, filename)
        
        return {
            "status": "ingesting",
            "file_id": file_id,
            "filename": filename,
            "message": "File is being processed",
        }
    
    except Exception as e:
        logger.error(f"Error ingesting PDF: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Query documents and get answer with sources
    """
    try:
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        logger.info(f"[API] Query request received: {request.question}")
        
        try:
            inngest_client.send_sync(
                inngest.Event(
                    name="rag/query_documents",
                    data={
                        "question": request.question,
                        "file_ids": request.file_ids,
                        "top_k": request.top_k,
                        "session_id": request.session_id,
                    },
                )
            )
        except Exception as e:
            logger.warning(f"Could not trigger Inngest: {str(e)}")
        
        logger.info(f"[API] Executing synchronous query...")
        result = query_index(request.question, request.top_k)
        logger.info(f"[API] Query completed successfully")
        
        return QueryResponse(
            answer=result["answer"],
            sources=result["sources"],
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Error querying documents: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "RAG API",
    }