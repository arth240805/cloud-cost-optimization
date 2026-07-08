# Import os for file paths, glob for file pattern matching, typing for type hints
import os, glob
from typing import List, Dict, Any, Optional
from AI.config import config

# Simple document class holding content text and associated metadata
class Document:
    def __init__(self, content: str, metadata: Dict[str, Any]):
        self.content = content
        self.metadata = metadata
    def __repr__(self):
        return f"Document(meta={self.metadata}, len={len(self.content)})"

# Document loader that creates and chunks documents from inline text, project context, or files
class DocumentLoader:
    def __init__(self, chunk_size=None, chunk_overlap=None):
        # Use config defaults if not explicitly provided
        self.chunk_size = chunk_size or config.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or config.CHUNK_OVERLAP

    # Load a single text string as a document, returning chunked result
    def load_text(self, text, source="inline"):
        return self._chunk_text([Document(text, {"source": source, "type": "text"})])

    # Load hardcoded project context documents describing the system's capabilities
    def load_project_context(self):
        return self._chunk_text([
            Document("Cloud Cost Optimizer is a multi-cloud cost management platform supporting AWS, Azure, and GCP. It provides cost analysis, anomaly detection, forecasting, resource rightsizing, tag compliance monitoring, and optimization recommendations.",
                     {"source": "project_overview", "type": "context", "category": "overview"}),
            Document("Cost Analysis module: Tracks daily cloud spending by provider, service, region, environment, department, and cost center. Provides cost trends, provider breakdowns, top services by spend, and detailed provider-level breakdowns.",
                     {"source": "cost_analysis", "type": "context", "category": "costs"}),
            Document("Resource Management module: Maintains an inventory of all cloud resources including compute instances, storage volumes, and databases. Tracks CPU utilization, memory utilization, monthly costs, and status. Identifies idle resources, wastage, and provides rightsizing recommendations.",
                     {"source": "resource_mgmt", "type": "context", "category": "resources"}),
            Document("Anomaly Detection module: Uses Isolation Forest algorithm to detect unusual cost patterns. Flags anomalous daily costs based on deviation from expected values. Reports anomaly rate, average deviation percentage, and maximum anomaly cost.",
                     {"source": "anomaly_detection", "type": "context", "category": "anomalies"}),
            Document("Forecasting module: Uses ML models (XGBoost, Prophet, TensorFlow LSTM) to predict future cloud costs. Generates monthly cost predictions with total and average forecasted values. Supports configurable forecast periods.",
                     {"source": "forecasting", "type": "context", "category": "forecast"}),
            Document("Optimization Recommendations module: AI-powered recommendations for reducing cloud costs. Categories include compute, storage, network, and governance. Each recommendation includes potential savings, implementation effort, risk level, impact score, and AI confidence rating.",
                     {"source": "recommendations", "type": "context", "category": "optimization"}),
            Document("Tag Compliance module: Enforces consistent resource tagging across all cloud providers. Tracks compliance percentage, identifies missing tags, and provides provider-level compliance summaries. Required tags include cost-center, environment, owner, and project.",
                     {"source": "tag_compliance", "type": "context", "category": "governance"}),
            Document("The Cloud Cost Optimizer API provides REST endpoints for: /costs/summary, /costs/trend, /costs/by-provider, /costs/top-services, /costs/{provider}/breakdown, /resources, /resources/idle, /resources/wastage, /resources/rightsizing, /resources/utilization, /anomalies, /forecast, /recommendations, /recommendations/savings-summary, /tag-compliance, /dashboard, /health. The backend runs on FastAPI with automatic CORS support.",
                     {"source": "api_docs", "type": "context", "category": "api"}),
            Document("Database schema: PostgreSQL with SQLAlchemy ORM. Tables include daily_costs, resources, optimization_recommendations, tag_compliance, anomaly_records, forecast_records, and cost_summaries. Supports both PostgreSQL and MySQL.",
                     {"source": "database", "type": "context", "category": "architecture"}),
            Document("Machine Learning module includes: forecaster.py (XGBoost, Prophet, TensorFlow LSTM for cost prediction), anomaly.py (Isolation Forest for anomaly detection), clustering.py (K-means for resource grouping and cost pattern analysis).",
                     {"source": "ml_module", "type": "context", "category": "ml"}),
        ])

    # Load documents from files in the specified directory (supports .txt, .md, .rst, .pdf)
    def load_from_files(self, directory=None):
        docs = []
        dir_path = directory or config.DOCS_PATH
        if not os.path.exists(dir_path):
            return docs
        # Recursively find all files in the directory
        for filepath in glob.glob(os.path.join(dir_path, "**/*.*"), recursive=True):
            ext = os.path.splitext(filepath)[1].lower()
            try:
                if ext in (".txt", ".md", ".rst"):
                    # Read text-based files directly
                    with open(filepath, "r", encoding="utf-8") as f:
                        content = f.read()
                    docs.append(Document(content, {
                        "source": filepath, "type": "file",
                        "filename": os.path.basename(filepath)
                    }))
                elif ext == ".pdf":
                    # Extract text from PDF files using PyPDF2/pypdf
                    try:
                        from pypdf import PdfReader
                        text = "\n".join(
                            page.extract_text() for page in PdfReader(filepath).pages
                        )
                        docs.append(Document(text, {
                            "source": filepath, "type": "pdf",
                            "filename": os.path.basename(filepath)
                        }))
                    except ImportError:
                        pass  # Skip PDFs if pypdf is not installed
            except:
                pass  # Skip files that can't be read
        return self._chunk_text(docs)

    # Split documents into smaller chunks with configurable size and overlap
    def _chunk_text(self, documents):
        chunked = []
        for doc in documents:
            content = doc.content
            # If content fits in a single chunk, keep it as-is
            if len(content) <= self.chunk_size:
                chunked.append(doc)
                continue

            start = 0
            chunk_idx = 0
            while start < len(content):
                # Calculate the end position for this chunk
                end = min(start + self.chunk_size, len(content))
                if end < len(content):
                    # Try to break at a sentence boundary for more natural chunks
                    for sep in (". ", ".\n", "! ", "? ", "\n\n"):
                        ls = content.rfind(sep, start, end)
                        if ls != -1:
                            end = ls + len(sep)
                            break
                text = content[start:end].strip()
                if text:
                    chunked.append(Document(text, {**doc.metadata, "chunk": chunk_idx}))
                    chunk_idx += 1
                # Move start position back by overlap amount for context continuity
                start = max(end - self.chunk_overlap, 0)
        return chunked

# Convenience function: load project context + file documents and index them into the vector store
def load_and_index_documents(vector_store, loader=None):
    loader = loader or DocumentLoader()
    all_docs = loader.load_project_context() + loader.load_from_files()
    if not all_docs:
        print("[DocLoader] No documents to index")
        return
    # Add all document texts with their metadata to the vector store
    vector_store.add_documents([d.content for d in all_docs], [d.metadata for d in all_docs])
    vector_store.save()
    print(f"[DocLoader] Indexed {len(all_docs)} chunks into vector store")