# Import typing for type hints, warnings for suppressing noise, urllib/request/json for HTTP calls to Ollama
from typing import List, Optional
import warnings, urllib.request, json
from AI.config import config
from AI.vector_store import get_vector_store, VectorStore
from AI.document_loader import DocumentLoader, load_and_index_documents
from AI.nlp_processor import get_nlp_processor

# Suppress verbose langchain warnings
warnings.filterwarnings("ignore", category=UserWarning, module="langchain")

# Prompt template for the RAG system using Llama 3.2 chat format
RAG_PROMPT_TEMPLATE = """<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are a Cloud Cost Optimization AI Assistant powered by Llama 3.2. 
You help users understand and optimize their cloud costs across AWS, Azure, and GCP.

Key capabilities:
- Answer questions about cloud costs, resources, anomalies, forecasts, and recommendations
- Use the provided context to give accurate, data-driven answers
- Suggest specific API endpoints or dashboard sections for more details
- Be concise but informative

Answer the user's question based on the provided context and your knowledge of cloud cost optimization.

Context:
{context}

<|eot_id|><|start_header_id|>user<|end_header_id|>

{question}

<|eot_id|><|start_header_id|>assistant<|end_header_id|>

Answer concisely and accurately. If the context doesn't contain enough information, say so and provide general guidance."""

# LLM implementation that calls Ollama's local API for text generation
class OllamaLLM:
    def __init__(self, model=None, base_url=None):
        self.model = model or config.LLM_MODEL
        self.base_url = (base_url or config.OLLAMA_BASE_URL).rstrip("/")
        self.temperature = config.LLM_TEMPERATURE
        self.max_tokens = config.LLM_MAX_TOKENS
        self.top_p = config.LLM_TOP_P

    # Invoke the LLM with a prompt (handles both string and message-like prompt objects)
    def invoke(self, prompt):
        text = str(getattr(prompt, 'to_string', lambda: str(prompt))())
        try:
            # Send generate request to Ollama's /api/generate endpoint
            payload = json.dumps({
                "model": self.model, "prompt": text, "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens,
                    "top_p": self.top_p
                }
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{self.base_url}/api/generate", data=payload,
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8")).get("response", "").strip()
        except:
            # Fall back to the built-in FallbackLLM if Ollama is unavailable
            return FallbackLLM().invoke(text)

    def __call__(self, prompt):
        return self.invoke(prompt)

# LLM provider that discovers and initializes the appropriate LLM (Ollama or fallback)
class LLMProvider:
    def __init__(self):
        self._llm = None  # Lazy-loaded LLM instance

    # Try to connect to Ollama; if unavailable, use FallbackLLM
    def _lazy_load(self):
        if self._llm is not None:
            return
        try:
            # Check if Ollama is running by querying available models
            req = urllib.request.Request(f"{config.OLLAMA_BASE_URL.rstrip('/')}/api/tags")
            with urllib.request.urlopen(req, timeout=5) as resp:
                available = [m["name"] for m in json.loads(resp.read().decode("utf-8")).get("models", [])]
                print(f"[LLM] Ollama available. Models: {available[:5]}...")
                model_name = config.LLM_MODEL
                if not any(model_name in m for m in available):
                    print(f"[LLM] Model '{model_name}' not found in Ollama.\n[LLM] Run: ollama pull {model_name}")
                self._llm = OllamaLLM(model=model_name)
                print(f"[LLM] Using Llama 3.2 via Ollama: {model_name}")
        except Exception as e:
            print(f"[LLM] Ollama unavailable: {e}")
            self._llm = FallbackLLM()

    def get(self):
        self._lazy_load()
        return self._llm

# Fallback LLM that provides rule-based responses when Ollama is not available
class FallbackLLM:
    def invoke(self, prompt):
        text = str(getattr(prompt, 'to_string', lambda: str(prompt))())
        return self._respond(text)

    # Rule-based response generator based on keywords in the user's prompt
    def _respond(self, prompt):
        # Extract the actual question from various prompt formats
        if "Question:" in prompt:
            q = prompt.split("Question:")[-1].split("Answer:")[0].strip()
        elif "<|start_header_id|>user<|end_header_id|>" in prompt:
            q = prompt.split("<|start_header_id|>user<|end_header_id|>")[-1].split("<|eot_id|>")[0].strip()
        else:
            q = prompt[:200]
        ql = q.lower()

        if any(w in ql for w in ["cost", "spend", "total", "summary"]):
            return ("Based on the cloud cost data across AWS, Azure, and GCP:\n"
                    "- Check /costs/summary for total annual spend, monthly run rate, and daily averages\n"
                    "- Use /costs/trend to see cost patterns over time\n"
                    "- /costs/by-provider shows breakdown by cloud provider\n"
                    "- For detailed savings analysis, see /recommendations/savings-summary")
        if any(w in ql for w in ["anomaly", "unusual", "spike", "outlier"]):
            return ("The anomaly detection system monitors daily costs using Isolation Forest ML:\n"
                    "- Endpoint: /anomalies provides full anomaly report\n"
                    "- Shows anomaly count, rate, and individual flagged records\n"
                    "- Also visible in the dashboard's Anomaly Detection section")
        if any(w in ql for w in ["resource", "idle", "waste", "underutilized"]):
            return ("Resource optimization analysis:\n"
                    "- /resources/idle: Find resources with <5% CPU utilization\n"
                    "- /resources/wastage: Monthly wasted spend breakdown\n"
                    "- /resources/rightsizing: Instance downsize recommendations\n"
                    "- /resources/utilization: Average CPU/memory across providers")
        if any(w in ql for w in ["forecast", "predict", "future", "projection"]):
            return ("Cost forecasting uses XGBoost and Prophet ML models:\n"
                    "- /forecast endpoint provides monthly predictions\n"
                    "- Default period is 6 months, configurable via ?months=N\n"
                    "- Shows predicted monthly costs, total, and average")
        if any(w in ql for w in ["recommend", "save", "optimize", "saving"]):
            return ("AI-powered optimization recommendations available:\n"
                    "- /recommendations: Full list sorted by impact score\n"
                    "- /recommendations/savings-summary: Aggregated savings by category\n"
                    "- Categories: compute, storage, network, governance\n"
                    "- Each includes AI confidence score and risk level")
        if any(w in ql for w in ["tag", "compliance", "governance"]):
            return ("Tag compliance tracking ensures proper resource governance:\n"
                    "- /tag-compliance: Overall compliance percentage by provider\n"
                    "- Required tags: cost-center, environment, owner, project\n"
                    "- Non-compliant resources are identified for remediation")
        if any(w in ql for w in ["hello", "hi", "help", "what can you"]):
            return ("Hello! I'm the Cloud Cost Optimization AI Assistant (running Llama 3.2).\n\n"
                    "I can help you with:\n"
                    "- Cost analysis and trends\n"
                    "- Resource optimization and rightsizing\n"
                    "- Anomaly detection\n"
                    "- Cost forecasting\n"
                    "- Optimization recommendations\n"
                    "- Tag compliance\n\n"
                    "Try asking: 'What are my current costs?', 'Show me anomalies',\n"
                    "'Any idle resources?', 'Cost forecast', or 'What can I optimize?'")
        return ("I can help you analyze and optimize your cloud costs.\n\n"
                "Try one of these questions:\n"
                "- 'What's my cloud spending?'\n"
                "- 'Show cost trends'\n"
                "- 'Any anomalies detected?'\n"
                "- 'What can I optimize?'\n"
                "- 'List idle resources'\n"
                "- 'Cost forecast for next quarter'")

# Main RAG (Retrieval-Augmented Generation) chain that orchestrates context retrieval + LLM response
class RAGChain:
    def __init__(self):
        self._vector_store = get_vector_store()
        self._llm_provider = LLMProvider()
        self._nlp = get_nlp_processor()
        self._initialized = False

    # Initialize the RAG chain by indexing documents if not already done
    def initialize(self):
        if self._vector_store.document_count == 0:
            print("[RAG] Indexing documents...")
            try:
                load_and_index_documents(self._vector_store, DocumentLoader())
            except:
                print("[RAG] Document indexing skipped")
        self._initialized = True
        print(f"[RAG] Ready with {self._vector_store.document_count} document chunks")

    # Process a user question: analyze intent, retrieve context, and generate response
    def query(self, question):
        if not self._initialized:
            self.initialize()

        # Parse the question for intent and entities
        parsed = self._nlp.parse_query(question)

        # Retrieve relevant documents from the vector store
        results = self._vector_store.similarity_search(question)
        context_parts = []
        sources = []
        for text, metadata, score in results:
            context_parts.append(f"[Source: {metadata.get('source', 'unknown')}]\n{text}")
            sources.append({
                "text": text[:200] + ("..." if len(text) > 200 else ""),
                "source": metadata.get("source", "unknown"),
                "category": metadata.get("category", "general"),
                "relevance": round(score, 3)
            })

        context = "\n\n".join(context_parts) if context_parts else "No specific context found."

        # Build the prompt with context and question, then invoke the LLM
        prompt = RAG_PROMPT_TEMPLATE.format(context=context, question=question)
        llm = self._llm_provider.get()
        try:
            answer = llm.invoke(prompt)
            if hasattr(answer, 'content'):
                answer = answer.content
            else:
                answer = str(answer)
        except:
            answer = "I encountered an issue with Llama 3.2. Please try rephrasing your question."

        return {
            "question": question,
            "answer": answer.strip(),
            "intent": parsed["intent"],
            "confidence": parsed["confidence"],
            "entities": parsed["entities"],
            "sources": sources,
            "num_sources": len(sources)
        }

# Module-level singleton RAG chain instance
_rag_chain = None

# Get or create the singleton RAG chain
def get_rag_chain():
    global _rag_chain
    if _rag_chain is None:
        _rag_chain = RAGChain()
    return _rag_chain