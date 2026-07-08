# Import typing for type hints and project modules for RAG, agent, NLP, and vector store
from typing import Dict, Any, List, Optional
from AI.config import config
from AI.rag_chain import get_rag_chain, RAGChain
from AI.agent import get_agent, AgentWorkflow
from AI.nlp_processor import get_nlp_processor, NLPProcessor
from AI.vector_store import get_vector_store

# High-level chatbot that orchestrates the RAG chain, agent workflow, and NLP processor
class Chatbot:
    def __init__(self):
        # Initialize core components (lazy-loaded singletons)
        self._rag = get_rag_chain()          # RAG chain for knowledge retrieval
        self._agent = get_agent()            # Agent workflow for intent routing
        self._nlp = get_nlp_processor()      # NLP processor for intent detection
        self._conversation_history = []      # Stores (user, assistant) message pairs
        self._initialized = False            # Whether the chatbot has been initialized
        self._rag_ready = False              # Whether the RAG system is available

    # Initialize the chatbot: set up RAG system (index documents, connect to Ollama)
    def initialize(self):
        if not self._initialized:
            print("[Chatbot] Initializing...")
            try:
                # Try to initialize RAG (may fail if Ollama is not running)
                self._rag.initialize()
                self._rag_ready = True
                print(f"[Chatbot] Ready. Vector store has {get_vector_store().document_count} documents.")
            except Exception as e:
                # RAG initialization failed - run in offline mode with fallback responses
                print(f"[Chatbot] RAG initialization skipped (Ollama may not be available): {e}\n"
                      f"[Chatbot] Running in offline mode with built-in fallback responses.")
                self._rag_ready = False
            self._initialized = True

    # Process a user message through the agent workflow and return the response
    def chat(self, message):
        self.initialize()
        self._conversation_history.append({"role": "user", "content": message})

        try:
            # Route through the agent workflow for intent-based processing
            result = self._agent.process(message)
            response = result["response"]
            result_type = result.get("type", "direct")
            intent = result.get("intent", "general")
            entities = result.get("entities", {})
            sources = result.get("sources", [])
        except:
            # Fallback: use NLP parsing and rule-based response if everything fails
            parsed = self._nlp.parse_query(message)
            from AI.rag_chain import FallbackLLM
            response = FallbackLLM().invoke(message)
            result_type = "fallback"
            intent = parsed["intent"]
            entities = parsed["entities"]
            sources = []

        self._conversation_history.append({"role": "assistant", "content": response})
        return {
            "response": response,
            "intent": intent,
            "type": result_type,
            "entities": entities,
            "sources": sources,
            "conversation_id": len(self._conversation_history) // 2
        }

    # Get the full conversation history
    def get_history(self):
        return self._conversation_history

    # Clear the conversation history
    def clear_history(self):
        self._conversation_history = []

    # Get the current status of the chatbot and its components
    def get_status(self):
        vs = get_vector_store()
        return {
            "initialized": self._initialized,
            "rag_ready": self._rag_ready,
            "documents_indexed": vs.document_count if self._rag_ready else 0,
            "vector_store_ready": vs.is_initialized if self._rag_ready else False,
            "conversation_turns": len(self._conversation_history) // 2,
            "model": config.LLM_MODEL,
            "embedding_model": config.EMBEDDING_MODEL
        }

# Module-level singleton chatbot instance
_chatbot = None

# Get or create the singleton chatbot
def get_chatbot():
    global _chatbot
    if _chatbot is None:
        _chatbot = Chatbot()
    return _chatbot