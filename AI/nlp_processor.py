# Import re for regex-based entity extraction and typing for type hints
import re
from typing import Dict, Any, Optional, Tuple

# Intent classification dictionary: maps intent names to lists of trigger keywords/phrases
INTENTS = {
    "cost_summary": ["total cost", "spending", "how much", "cost overview", "summary", "spend",
                     "cloud cost", "cloud costs", "my cost", "my costs", "total spend",
                     "current cost", "current spend", "how much am i", "how much are",
                     "what is my", "what are my", "what's my", "costs", " cost "],
    "cost_trend": ["trend", "over time", "history", "daily cost", "cost pattern", "change",
                   "cost trend", "cost history", "cost change", "how has"],
    "cost_by_provider": ["by provider", "per provider", "aws cost", "azure cost", "gcp cost",
                         "cloud provider", "each provider", "per cloud", "provider breakdown"],
    "top_services": ["top service", "most expensive", "biggest cost", "highest spend",
                     "costly service", "top cost", "largest cost", "biggest spend"],
    "provider_breakdown": ["breakdown", "detail", "specific provider", "provider detail"],
    "idle_resources": ["idle", "unused", "wasted", "waste", "underutilized", "zombie",
                       "idle resource", "unused resource", "not using"],
    "rightsizing": ["rightsize", "resize", "downsize", "instance size", "overprovisioned",
                    "too big", "too large"],
    "utilization": ["utilization", "cpu", "memory", "usage", "how used", "resource usage"],
    "anomalies": ["anomaly", "anomalies", "unusual", "spike", "outlier", "abnormal",
                  "suspicious", "something wrong", "weird", "strange", "unexpected"],
    "forecast": ["forecast", "predict", "future cost", "projection", "estimate",
                 "next month", "next quarter", "next year", "coming month", "will be",
                 "expected cost"],
    "recommendations": ["recommend", "suggestion", "optimize", "save money", "optimization",
                        "what should i", "how can i", "best practice", "improve"],
    "tag_compliance": ["tag", "compliance", "governance", "untagged", "label", "tagging",
                       "compliant"],
    "savings": ["savings", "save", "reduce cost", "cut cost", "cheaper", "how to save",
                "reduce spending"],
    "resource_list": ["resource", "inventory", "what do i have", "list resource", "list all",
                      "what resources", "show resources"],
    "wastage": ["wastage", "waste", "inefficient", "overspend", "wasting", "throwing away"],
    "greeting": ["hello", "hi", "hey", "greetings", "good morning", "good afternoon",
                 "good evening", "howdy"],
    "help": ["help", "what can you do", "capabilities", "commands", "how to",
             "what do you", "what questions"],
    "general": []  # Catch-all for queries that don't match any specific intent
}

# Natural Language Processor that classifies user queries into intents and extracts entities
class NLPProcessor:
    def __init__(self):
        self.intents = INTENTS

    # Detect the most likely intent from a user query based on keyword matching
    def detect_intent(self, query: str) -> Tuple[str, float]:
        q = query.lower().strip()
        scores = {}
        # Score each intent by the proportion of matching keywords
        for intent, keywords in self.intents.items():
            if not keywords:
                continue
            score = sum(1 for kw in keywords if kw in q)
            if score > 0:
                scores[intent] = score / len(keywords)
        if not scores:
            return ("general", 0.0)  # Fallback to general intent
        # Return the intent with the highest normalized score
        best = max(scores, key=scores.get)
        return (best, scores[best])

    # Extract structured entities (provider, time period, service, etc.) from the query
    def extract_entities(self, query: str) -> Dict[str, Any]:
        q = query.lower()
        entities = {}

        # Detect cloud provider from aliases
        for alias, provider in {
            "aws": "AWS", "amazon": "AWS", "azure": "Azure", "microsoft": "Azure",
            "gcp": "GCP", "google cloud": "GCP", "google": "GCP"
        }.items():
            if alias in q:
                entities["provider"] = provider
                break

        # Extract time period references (days, months, years, or "last N")
        for pattern, key in [
            (r"(\d+)\s*days?", "days"), (r"(\d+)\s*months?", "months"),
            (r"(\d+)\s*years?", "years"), (r"last\s+(\d+)", "recent"),
            (r"past\s+(\d+)", "recent")
        ]:
            m = re.search(pattern, q)
            if m:
                entities["period"] = {"value": int(m.group(1)), "unit": key}
                break

        # Extract result limit (e.g., "top 5", "limit 10")
        m = re.search(r"(?:top|limit)\s*(\d+)", q)
        if m:
            entities["limit"] = int(m.group(1))

        # Detect resource status filters
        if any(w in q for w in ["idle", "stopped", "unused"]):
            entities["status"] = "idle"
        elif any(w in q for w in ["running", "active"]):
            entities["status"] = "running"

        # Detect specific service names from aliases
        for alias, svc in {
            "ec2": "EC2", "compute": "EC2", "s3": "S3", "storage": "S3",
            "rds": "RDS", "database": "RDS", "lambda": "Lambda", "serverless": "Lambda",
            "eks": "EKS", "kubernetes": "EKS"
        }.items():
            if alias in q:
                entities["service"] = svc
                break

        # Detect optimization category keywords
        for kw, cat in {
            "compute": "compute", "storage": "storage",
            "network": "network", "governance": "governance"
        }.items():
            if kw in q:
                entities["category"] = cat
                break

        return entities

    # Full query parsing: detect intent, extract entities, and determine if RAG is needed
    def parse_query(self, query: str) -> Dict[str, Any]:
        intent, confidence = self.detect_intent(query)
        entities = self.extract_entities(query)
        return {
            "raw_query": query,
            "intent": intent,
            "confidence": round(confidence, 3),
            "entities": entities,
            "needs_rag": intent in ("general", "help", "savings", "recommendations")
        }

# Module-level singleton NLP processor instance
_nlp = None

# Get or create the singleton NLP processor
def get_nlp_processor() -> NLPProcessor:
    global _nlp
    if _nlp is None:
        _nlp = NLPProcessor()
    return _nlp