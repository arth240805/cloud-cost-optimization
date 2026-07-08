# Import os for reading environment variables that configure AI model behavior
import os

# Central configuration class for all AI/LLM settings, loaded from environment variables with defaults
class AIConfig:
    # Ollama server base URL for local LLM inference
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    # LLM model name (default: llama3.2)
    LLM_MODEL = os.getenv("AI_LLM_MODEL", "llama3.2")
    # Embedding model name for vector generation
    EMBEDDING_MODEL = os.getenv("AI_EMBEDDING_MODEL", "llama3.2")
    # LLM generation temperature (lower = more deterministic)
    LLM_TEMPERATURE = float(os.getenv("AI_LLM_TEMPERATURE", "0.3"))
    # Maximum tokens per LLM response
    LLM_MAX_TOKENS = int(os.getenv("AI_LLM_MAX_TOKENS", "2048"))
    # Top-p sampling parameter for nucleus sampling
    LLM_TOP_P = float(os.getenv("AI_LLM_TOP_P", "0.9"))
    # Optional OpenAI API key for cloud-based LLM fallback
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", None)
    # Path to the vector store directory for RAG embeddings
    VECTOR_STORE_PATH = os.getenv("AI_VECTOR_STORE_PATH", os.path.join(os.path.dirname(__file__), "vector_store"))
    # Document chunk size for splitting before embedding
    CHUNK_SIZE = int(os.getenv("AI_CHUNK_SIZE", "512"))
    # Overlap between consecutive document chunks
    CHUNK_OVERLAP = int(os.getenv("AI_CHUNK_OVERLAP", "64"))
    # Number of top-k results to retrieve from vector search
    TOP_K_RESULTS = int(os.getenv("AI_TOP_K_RESULTS", "4"))
    # Path to the documentation files directory
    DOCS_PATH = os.getenv("AI_DOCS_PATH", os.path.join(os.path.dirname(__file__), "docs"))
    # Maximum iterations for the AI agent before stopping
    AGENT_MAX_ITERATIONS = int(os.getenv("AI_AGENT_MAX_ITERATIONS", "3"))
    # Early stopping method for the agent (default: generate)
    AGENT_EARLY_STOPPING_METHOD = os.getenv("AI_AGENT_EARLY_STOPPING", "generate")

# Create a singleton config instance for import by other modules
config = AIConfig()