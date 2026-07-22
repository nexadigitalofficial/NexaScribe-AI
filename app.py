import os
import threading
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List

from nexascribe.downloader import NexaScribeEngine
from nexascribe.rag import RAGEngine
from nexascribe.llm import LLMEngine

app = FastAPI(title="NexaScribe-AI NotebookLM Studio")

# Global Instances
OUTPUT_DIR = "output_transcripts"
rag_engine = RAGEngine(transcripts_dir=OUTPUT_DIR)
llm_engine = LLMEngine()

# State Tracking
ingestion_state = {
    "status": "idle", # idle, scraping, indexing, done, error
    "message": "Ready to ingest channel.",
    "current_channel": None,
    "progress": 0
}

# Auto-index on startup
@app.on_event("startup")
def startup_event():
    if os.path.exists(OUTPUT_DIR):
        rag_engine.load_and_index()

# Serve Static Files
static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
def read_root():
    return FileResponse(os.path.join(static_dir, "index.html"))

# Pydantic Schemas
class IngestRequest(BaseModel):
    channel_url: str
    languages: Optional[List[str]] = ["tr", "en"]

class QueryRequest(BaseModel):
    query: str
    api_key: Optional[str] = None

class StudioRequest(BaseModel):
    tool_type: str  # summary, takeaways, guide, faq
    api_key: Optional[str] = None

def run_ingestion_background(channel_url: str, languages: List[str]):
    global ingestion_state
    try:
        ingestion_state["status"] = "scraping"
        ingestion_state["message"] = f"Scraping channel catalog & transcripts: {channel_url}"
        ingestion_state["current_channel"] = channel_url

        engine = NexaScribeEngine(
            channel_url=channel_url,
            output_dir=OUTPUT_DIR,
            languages=languages
        )
        engine.process_all()

        ingestion_state["status"] = "indexing"
        ingestion_state["message"] = "Indexing transcripts into RAG Vector Store..."
        rag_engine.load_and_index()

        ingestion_state["status"] = "done"
        ingestion_state["message"] = "Channel ingested & RAG Knowledge Store updated successfully!"
    except Exception as e:
        ingestion_state["status"] = "error"
        ingestion_state["message"] = f"Error during ingestion: {str(e)}"

@app.post("/api/ingest")
def start_ingest(req: IngestRequest, background_tasks: BackgroundTasks):
    global ingestion_state
    if ingestion_state["status"] in ["scraping", "indexing"]:
        raise HTTPException(status_code=400, detail="Ingestion already in progress.")

    background_tasks.add_task(run_ingestion_background, req.channel_url, req.languages)
    return {"status": "started", "message": "Ingestion task queued successfully."}

@app.get("/api/status")
def get_status():
    stats = rag_engine.get_stats()
    return {
        "ingestion": ingestion_state,
        "rag_stats": stats
    }

@app.get("/api/sources")
def get_sources():
    return {
        "sources": rag_engine.get_sources_list()
    }

@app.get("/api/source_content")
def get_source_content(filename: str):
    filepath = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    return {"filename": filename, "content": content}

@app.post("/api/query")
def query_rag(req: QueryRequest):
    if not rag_engine.is_indexed:
        rag_engine.load_and_index()

    chunks = rag_engine.retrieve(req.query, top_k=6)
    
    # Update API key dynamically if user provided one in UI
    llm = LLMEngine(api_key=req.api_key) if req.api_key else llm_engine
    answer = llm.generate_response(req.query, chunks)

    return {
        "answer": answer,
        "retrieved_chunks": chunks
    }

@app.post("/api/studio")
def studio_generate(req: StudioRequest):
    if not rag_engine.is_indexed:
        rag_engine.load_and_index()

    # Get sample chunks for studio synthesis
    chunks = rag_engine.chunks[:15] if rag_engine.chunks else []
    llm = LLMEngine(api_key=req.api_key) if req.api_key else llm_engine
    res = llm.generate_studio_tool(req.tool_type, chunks)

    return {
        "tool_type": req.tool_type,
        "content": res
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
