# Import typing for type hints and project modules for NLP, RAG, and fallback LLM
from typing import Dict, Any, List, Optional, Callable
from AI.config import config
from AI.nlp_processor import get_nlp_processor
from AI.rag_chain import get_rag_chain, FallbackLLM

# A callable tool that wraps a function with a name and description for agent use
class Tool:
    def __init__(self, name: str, description: str, function: Callable):
        self.name = name
        self.description = description
        self.function = function

    # Execute the tool's function with keyword arguments, returning the result as a string
    def run(self, **kwargs):
        try:
            return str(self.function(**kwargs))
        except Exception as e:
            return f"Error executing {self.name}: {e}"

# Agent workflow that routes user queries to the appropriate tool, RAG chain, or fallback LLM
class AgentWorkflow:
    def __init__(self):
        self._rag = get_rag_chain()          # RAG chain for knowledge-based queries
        self._nlp = get_nlp_processor()       # NLP processor for intent detection
        self._llm = FallbackLLM()             # Fallback LLM for general responses
        self._tools = {}                      # Registered tool registry
        self._register_default_tools()        # Register built-in tools

    # Register the default tools: knowledge_search and intent_analysis
    def _register_default_tools(self):
        # Tool to query the RAG knowledge base
        def rag_query(question):
            return self._rag.query(question)["answer"]

        # Tool to analyze intent and extract entities from a query
        def intent_lookup(query):
            p = self._nlp.parse_query(query)
            return f"Intent: {p['intent']}, Confidence: {p['confidence']}, Entities: {p['entities']}"

        self.register_tool(Tool(
            "knowledge_search",
            "Search the knowledge base for information about cloud cost optimization",
            rag_query
        ))
        self.register_tool(Tool(
            "intent_analysis",
            "Analyze user intent and extract entities from a query",
            intent_lookup
        ))

    # Register a new tool in the agent's tool registry
    def register_tool(self, tool):
        self._tools[tool.name] = tool

    # Map an intent name to the corresponding integration tool name
    def _intent_to_tool(self, intent):
        mapping = {
            "cost_summary": "cost_summary", "cost_trend": "cost_trend",
            "cost_by_provider": "cost_by_provider", "top_services": "top_services",
            "provider_breakdown": "cost_by_provider", "idle_resources": "idle_resources",
            "rightsizing": "idle_resources", "utilization": "idle_resources",
            "anomalies": "anomalies", "forecast": "forecast",
            "recommendations": "recommendations", "tag_compliance": "tag_compliance",
            "savings": "recommendations", "resource_list": "idle_resources",
            "wastage": "wastage_analysis"
        }
        return mapping.get(intent)

    # Call an integration tool directly based on the detected intent and query entities
    def _call_integration_tool(self, intent, query):
        tool_name = self._intent_to_tool(intent)
        if not tool_name or tool_name not in self._tools:
            return None

        parsed = self._nlp.parse_query(query)
        entities = parsed.get("entities", {})
        kwargs = {}

        # Extract period/limit parameters from entities for specific tools
        if tool_name == "cost_trend":
            kwargs["days"] = entities.get("period", {}).get("value", 30)
        elif tool_name == "top_services":
            kwargs["limit"] = entities.get("limit", 5)
        elif tool_name == "forecast":
            kwargs["months"] = entities.get("period", {}).get("value", 3)

        return {
            "type": "direct",
            "query": query,
            "intent": intent,
            "response": self._tools[tool_name].run(**kwargs),
            "sources": [],
            "entities": parsed["entities"],
            "tool_used": tool_name
        }

    # Main entry point: process a user query through the agent workflow
    def process(self, query):
        parsed = self._nlp.parse_query(query)
        intent = parsed["intent"]

        # Step 1: Try direct integration tool call for specific intents
        if intent not in ("general", "help", "greeting"):
            try:
                r = self._call_integration_tool(intent, query)
                if r is not None:
                    return r
            except:
                pass

        # Step 2: For general/help intents with sufficient confidence, use RAG
        if intent in ("general", "help") and parsed["confidence"] > 0.3:
            try:
                r = self._rag.query(query)
                return {
                    "type": "direct",
                    "query": query,
                    "intent": intent,
                    "response": r["answer"],
                    "sources": r["sources"],
                    "entities": parsed["entities"]
                }
            except:
                pass

        # Step 3: Fall back to the full agent workflow
        try:
            return self._agent_workflow(query, parsed)
        except:
            # Step 4: Ultimate fallback to the rule-based FallbackLLM
            return {
                "type": "fallback",
                "query": query,
                "intent": intent,
                "response": FallbackLLM().invoke(query),
                "sources": [],
                "entities": parsed["entities"]
            }

    # Internal agent workflow: use tools to gather data, then generate a response
    def _agent_workflow(self, query, parsed):
        intent_name = parsed["intent"]
        tool_name = self._intent_to_tool(intent_name)
        knowledge = ""

        # If a matching tool exists, run it with extracted entities
        if tool_name and tool_name in self._tools:
            entities = parsed.get("entities", {})
            kwargs = {}
            if tool_name == "cost_trend":
                kwargs["days"] = entities.get("period", {}).get("value", 30)
            elif tool_name == "top_services":
                kwargs["limit"] = entities.get("limit", 5)
            elif tool_name == "forecast":
                kwargs["months"] = entities.get("period", {}).get("value", 3)
            knowledge = self._tools[tool_name].run(**kwargs)
        else:
            # Fall back to knowledge search for unknown intents
            knowledge = self._tools["knowledge_search"].run(question=query)

        # If we got useful data from the tool, use it directly; otherwise generate via LLM
        if tool_name and knowledge and knowledge not in ("No data available.", ""):
            final_response = knowledge
        else:
            final_response = self._llm._respond(
                f"User Query: {query}\n\nRetrieved Data:\n{knowledge}\n\n"
                f"Based on the above, provide a helpful, concise response."
            )

        return {
            "type": "agent_workflow",
            "query": query,
            "intent": intent_name,
            "response": final_response,
            "steps": [],
            "entities": parsed["entities"]
        }

# Module-level singleton agent instance
_agent = None

# Get or create the singleton agent
def get_agent():
    global _agent
    if _agent is None:
        _agent = AgentWorkflow()
    return _agent