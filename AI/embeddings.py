# Import typing for type hints, numpy for numerical operations, json/urllib for HTTP requests to Ollama
from typing import List
import numpy as np, json, urllib.request
from AI.config import config

# Abstract base class for embedding providers that convert text to vector representations
class EmbeddingProvider:
    def embed(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError

    @property
    def dimension(self) -> int:
        raise NotImplementedError

# Embedding provider that uses Ollama's local API for generating text embeddings
class OllamaEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model_name=None):
        self._model_name = model_name or config.EMBEDDING_MODEL
        self._base_url = config.OLLAMA_BASE_URL.rstrip("/")
        self._dim = 4096  # Default embedding dimension for Llama-based models
        self._available = None  # Cache availability status

    # Check if Ollama server is reachable by querying the /api/tags endpoint
    def _check_availability(self):
        if self._available is not None:
            return self._available
        try:
            req = urllib.request.Request(f"{self._base_url}/api/tags")
            with urllib.request.urlopen(req, timeout=2) as resp:
                self._available = True
                return True
        except:
            self._available = False
            return False

    # Generate embeddings for a list of texts via Ollama's /api/embeddings endpoint
    def embed(self, texts):
        # Return zero vectors if Ollama is unavailable
        if not self._check_availability():
            return [[0.0] * self._dim for _ in texts]

        texts = [t.replace("\n", " ").strip() or " " for t in texts]
        embeddings = []
        for text in texts:
            try:
                payload = json.dumps({"model": self._model_name, "prompt": text}).encode("utf-8")
                req = urllib.request.Request(
                    f"{self._base_url}/api/embeddings", data=payload,
                    headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    emb = json.loads(resp.read().decode("utf-8")).get("embedding", [])
                    embeddings.append(emb if emb else [0.0] * self._dim)
            except:
                embeddings.append([0.0] * self._dim)  # Fallback to zero vector on error
        return embeddings

    @property
    def dimension(self):
        return self._dim

# Embedding provider that uses OpenAI's API (fallback when Ollama is unavailable)
class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, model="text-embedding-ada-002"):
        self._model = model
        self._client = None  # Lazy-loaded OpenAI client

    # Lazily initialize the OpenAI client to avoid import overhead until needed
    def _lazy_load(self):
        if self._client is None:
            import openai
            self._client = openai.OpenAI(api_key=config.OPENAI_API_KEY)

    # Generate embeddings via OpenAI's embeddings API
    def embed(self, texts):
        self._lazy_load()
        texts = [t.replace("\n", " ") for t in texts]
        response = self._client.embeddings.create(input=texts, model=self._model)
        return [r.embedding for r in response.data]

    @property
    def dimension(self):
        return 1536  # OpenAI text-embedding-ada-002 dimension

# Module-level singleton provider instance
_provider = None

# Get or create the embedding provider, preferring Ollama with OpenAI as fallback
def get_embedding_provider() -> EmbeddingProvider:
    global _provider
    if _provider is not None:
        return _provider

    # Try to connect to Ollama first
    try:
        req = urllib.request.Request(f"{config.OLLAMA_BASE_URL.rstrip('/')}/api/tags")
        with urllib.request.urlopen(req, timeout=2) as resp:
            available = [m["name"] for m in json.loads(resp.read().decode("utf-8")).get("models", [])]
            print(f"[Embeddings] Using Ollama with {config.EMBEDDING_MODEL}")
            _provider = OllamaEmbeddingProvider()
            return _provider
    except:
        # Fall back to OpenAI if API key is configured
        if config.OPENAI_API_KEY:
            print("[Embeddings] Ollama unavailable, falling back to OpenAI")
            _provider = OpenAIEmbeddingProvider()
            return _provider
        # If neither is available, return Ollama provider (will retry connection on each embed)
        print("[Embeddings] Ollama unavailable. Using Ollama provider (will retry on embed)")
        _provider = OllamaEmbeddingProvider()
        return _provider