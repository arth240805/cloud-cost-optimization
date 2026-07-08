# Import system modules for path resolution, typing for type hints, and FastAPI for REST API
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from AI.chatbot import get_chatbot
from AI.integration import initialize_integration
from AI.vector_store import get_vector_store

# Pydantic models for request/response validation
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    intent: str = "general"
    type: str = "direct"
    entities: dict = {}
    sources: list = []
    conversation_id: int = 0

class StatusResponse(BaseModel):
    status: str
    initialized: bool
    documents_indexed: int
    vector_store_ready: bool
    conversation_turns: int
    llm_model: str

# Create FastAPI application for the AI Chatbot with CORS enabled
app = FastAPI(title="AI Chatbot API (Llama 3.2)", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)

# On startup: initialize integration tools and the chatbot (indexes documents, connects to Ollama)
@app.on_event("startup")
async def startup():
    print("[AI Chatbot] Starting up with Llama 3.2...")
    initialize_integration()
    get_chatbot().initialize()
    print("[AI Chatbot] Ready.")

# GET / - Root endpoint with API information and available endpoints
@app.get("/")
async def root():
    return {
        "service": "AI Chatbot for Cloud Cost Optimizer",
        "model": "Llama 3.2 via Ollama",
        "version": "1.0.0",
        "endpoints": {
            "/": "This info",
            "/chat": "POST - Send a message to the chatbot",
            "/status": "GET - Get chatbot status",
            "/reset": "POST - Reset conversation history"
        }
    }

# POST /chat - Send a message to the chatbot and receive a response
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    try:
        result = get_chatbot().chat(request.message)
        return ChatResponse(
            response=result["response"],
            intent=result.get("intent", "general"),
            type=result.get("type", "direct"),
            entities=result.get("entities", {}),
            sources=result.get("sources", []),
            conversation_id=result.get("conversation_id", 0)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# POST /reset - Clear the chatbot's conversation history
@app.post("/reset")
async def reset():
    get_chatbot().clear_history()
    return {"status": "Conversation history cleared"}

# GET /status - Get the current status of the chatbot and its components
@app.get("/status", response_model=StatusResponse)
async def status():
    chatbot = get_chatbot()
    vs = get_vector_store()
    # Determine which LLM provider is active
    llm_ref = chatbot._rag._llm_provider._llm
    model_name = "llama3.2 (Ollama)" if llm_ref and "Ollama" in type(llm_ref).__name__ else "fallback responder"
    return StatusResponse(
        status="ready" if chatbot._initialized else "initializing",
        initialized=chatbot._initialized,
        documents_indexed=vs.document_count,
        vector_store_ready=vs.is_initialized,
        conversation_turns=len(chatbot._conversation_history) // 2,
        llm_model=model_name
    )

# Start the uvicorn server for standalone operation
def start():
    import uvicorn
    print("[AI Chatbot] Server starting on http://0.0.0.0:8001\n[AI Chatbot] Model: Llama 3.2 via Ollama")
    uvicorn.run(app, host="0.0.0.0", port=8001)

# Run the server if this script is executed directly
if __name__ == "__main__":
    start()