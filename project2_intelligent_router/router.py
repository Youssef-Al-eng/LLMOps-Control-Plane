"""
router.py — Intelligent query classifier & model router (Groq-only, no Redis/PG dependency)
"""

import time
import json
import hashlib
from dataclasses import dataclass, field, asdict
from typing import Optional
from groq import Groq


# ── Model registry ────────────────────────────────────────────────────────────
MODELS = {
    "llama-3.3-70b-versatile": {
        "name": "Llama 3.3 70B",
        "cost_per_1k_in": 0.00059,
        "cost_per_1k_out": 0.00079,
        "context_window": 128_000,
        "strengths": ["complex", "reasoning", "long_context"],
        "emoji": "🦙",
        "tier": "premium",
    },
    "llama-3.1-8b-instant": {
        "name": "Llama 3.1 8B",
        "cost_per_1k_in": 0.00005,
        "cost_per_1k_out": 0.00008,
        "context_window": 128_000,
        "strengths": ["simple", "fast"],
        "emoji": "⚡",
        "tier": "economy",
    },
    "mixtral-8x7b-32768": {
        "name": "Mixtral 8x7B",
        "cost_per_1k_in": 0.00027,
        "cost_per_1k_out": 0.00027,
        "context_window": 32_768,
        "strengths": ["code", "multilingual", "balanced"],
        "emoji": "🌀",
        "tier": "standard",
    },
    "gemma2-9b-it": {
        "name": "Gemma2 9B",
        "cost_per_1k_in": 0.0002,
        "cost_per_1k_out": 0.0002,
        "context_window": 8_192,
        "strengths": ["simple", "fast", "creative"],
        "emoji": "💎",
        "tier": "standard",
    },
}

# Query type → best model routing table
ROUTING_TABLE = {
    "simple":       ["llama-3.1-8b-instant", "gemma2-9b-it", "mixtral-8x7b-32768"],
    "complex":      ["llama-3.3-70b-versatile", "mixtral-8x7b-32768", "llama-3.1-8b-instant"],
    "code":         ["mixtral-8x7b-32768", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
    "long_context": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
    "creative":     ["llama-3.3-70b-versatile", "gemma2-9b-it", "mixtral-8x7b-32768"],
    "analytical":   ["llama-3.3-70b-versatile", "mixtral-8x7b-32768", "llama-3.1-8b-instant"],
    "factual":      ["llama-3.3-70b-versatile", "mixtral-8x7b-32768", "gemma2-9b-it"],
}


@dataclass
class ClassificationResult:
    query_type: str
    confidence: float
    reasoning: str
    word_count: int
    complexity_score: int  # 1-10


@dataclass
class RoutingDecision:
    selected_model: str
    fallback_chain: list
    classification: ClassificationResult
    routing_reason: str


@dataclass
class RouterResponse:
    success: bool
    content: str
    model_used: str
    attempts: int
    classification: ClassificationResult
    routing_decision: RoutingDecision
    latency_ms: float
    input_tokens: int
    output_tokens: int
    cost_usd: float
    cached: bool = False
    error: Optional[str] = None


class SimpleCache:
    """In-memory LRU-style cache (no Redis required)."""
    def __init__(self, max_size: int = 200):
        self._store: dict = {}
        self._max_size = max_size

    def _key(self, prompt: str, model: str) -> str:
        return hashlib.md5(f"{model}:{prompt}".encode()).hexdigest()

    def get(self, prompt: str, model: str):
        return self._store.get(self._key(prompt, model))

    def set(self, prompt: str, model: str, value):
        if len(self._store) >= self._max_size:
            # evict oldest
            oldest = next(iter(self._store))
            del self._store[oldest]
        self._store[self._key(prompt, model)] = value

    def size(self) -> int:
        return len(self._store)

    def clear(self):
        self._store.clear()


class CostTracker:
    """Track cumulative costs and usage stats."""
    def __init__(self):
        self.total_cost = 0.0
        self.total_queries = 0
        self.total_tokens = 0
        self.cache_hits = 0
        self.model_usage: dict = {m: {"queries": 0, "cost": 0.0, "tokens": 0} for m in MODELS}
        self.query_type_counts: dict = {}
        self.errors = 0

    def record(self, model_id: str, cost: float, tokens: int, query_type: str, cached: bool = False):
        self.total_cost += cost
        self.total_queries += 1
        self.total_tokens += tokens
        if cached:
            self.cache_hits += 1
        if model_id in self.model_usage:
            self.model_usage[model_id]["queries"] += 1
            self.model_usage[model_id]["cost"] += cost
            self.model_usage[model_id]["tokens"] += tokens
        self.query_type_counts[query_type] = self.query_type_counts.get(query_type, 0) + 1

    def record_error(self):
        self.errors += 1

    def summary(self) -> dict:
        return {
            "total_cost": self.total_cost,
            "total_queries": self.total_queries,
            "total_tokens": self.total_tokens,
            "cache_hits": self.cache_hits,
            "cache_hit_rate": self.cache_hits / max(self.total_queries, 1),
            "errors": self.errors,
            "model_usage": self.model_usage,
            "query_type_counts": self.query_type_counts,
        }


class IntelligentRouter:
    """
    Classifies queries and routes to the best Groq model.
    Includes fallback chain, caching, and cost tracking.
    """

    CLASSIFIER_PROMPT = """You are a query classifier. Analyze the user query and return ONLY valid JSON.

Categories:
- simple: greeting, single factual Q, short task (< 50 words)
- complex: multi-step reasoning, detailed analysis, philosophical (> 100 words or deep topic)
- code: programming, debugging, algorithms, technical implementation
- long_context: requires processing large amounts of text, summarization of long docs
- creative: stories, poems, brainstorming, imaginative content
- analytical: data analysis, comparisons, pros/cons, structured evaluation
- factual: specific facts, definitions, historical events, scientific concepts

Return this exact JSON (no markdown, no explanation):
{
  "query_type": "<category>",
  "confidence": <0.0-1.0>,
  "reasoning": "<one sentence>",
  "word_count": <integer>,
  "complexity_score": <1-10>
}"""

    def __init__(self, api_key: str, use_cache: bool = True, cost_optimize: bool = False):
        self.client = Groq(api_key=api_key)
        self.cache = SimpleCache()
        self.tracker = CostTracker()
        self.use_cache = use_cache
        self.cost_optimize = cost_optimize  # prefer cheaper models

    def classify(self, query: str) -> ClassificationResult:
        """Use fast cheap model to classify the query."""
        word_count = len(query.split())

        # Rule-based fast path for very obvious cases
        if word_count <= 10 and "?" not in query:
            return ClassificationResult("simple", 0.9, "Short imperative task", word_count, 2)

        code_keywords = ["code", "function", "debug", "error", "python", "javascript", "sql",
                         "algorithm", "implement", "class", "def ", "import ", "```"]
        if any(kw in query.lower() for kw in code_keywords):
            return ClassificationResult("code", 0.88, "Contains programming keywords", word_count, 6)

        try:
            resp = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",  # cheapest for classification
                messages=[
                    {"role": "system", "content": self.CLASSIFIER_PROMPT},
                    {"role": "user", "content": f"Classify this query: {query[:500]}"},
                ],
                temperature=0.1,
                max_tokens=150,
            )
            raw = resp.choices[0].message.content.strip()
            # strip markdown if present
            if "```" in raw:
                raw = raw.split("```")[1].replace("json", "").strip()
            data = json.loads(raw)
            return ClassificationResult(
                query_type=data.get("query_type", "simple"),
                confidence=float(data.get("confidence", 0.7)),
                reasoning=data.get("reasoning", ""),
                word_count=word_count,
                complexity_score=int(data.get("complexity_score", 5)),
            )
        except Exception:
            # fallback classification
            if word_count > 100:
                qt = "complex"
            elif word_count > 50:
                qt = "analytical"
            else:
                qt = "simple"
            return ClassificationResult(qt, 0.5, "Fallback rule-based classification", word_count, 5)

    def build_routing_decision(self, classification: ClassificationResult) -> RoutingDecision:
        chain = ROUTING_TABLE.get(classification.query_type, list(MODELS.keys()))

        if self.cost_optimize:
            # sort by cost ascending
            chain = sorted(chain, key=lambda m: MODELS[m]["cost_per_1k_out"])

        selected = chain[0]
        reason = (
            f"Query classified as '{classification.query_type}' "
            f"(confidence: {classification.confidence:.0%}). "
            f"Selected {MODELS[selected]['name']} as optimal model."
        )
        return RoutingDecision(
            selected_model=selected,
            fallback_chain=chain[1:],
            classification=classification,
            routing_reason=reason,
        )

    def _call_model(self, model_id: str, system_prompt: str, query: str,
                    temperature: float, max_tokens: int) -> dict:
        start = time.perf_counter()
        resp = self.client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        latency_ms = (time.perf_counter() - start) * 1000
        content = resp.choices[0].message.content
        usage = resp.usage
        in_tok = usage.prompt_tokens if usage else 0
        out_tok = usage.completion_tokens if usage else 0
        m = MODELS[model_id]
        cost = (in_tok / 1000 * m["cost_per_1k_in"]) + (out_tok / 1000 * m["cost_per_1k_out"])
        return {
            "content": content,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "latency_ms": latency_ms,
            "cost_usd": cost,
        }

    def route(self, query: str, system_prompt: str = "You are a helpful AI assistant.",
              temperature: float = 0.7, max_tokens: int = 1024) -> RouterResponse:
        """Main entry point — classify, route, call with fallback."""

        # Check cache
        if self.use_cache:
            cached = self.cache.get(query, "any")
            if cached:
                self.tracker.record(
                    cached.model_used,
                    0.0,
                    cached.input_tokens + cached.output_tokens,
                    cached.classification.query_type,
                    cached=True,
                )
                cached.cached = True
                return cached

        # Classify
        classification = self.classify(query)

        # Build routing decision
        decision = self.build_routing_decision(classification)

        # Try models with fallback
        full_chain = [decision.selected_model] + decision.fallback_chain
        last_error = None
        attempts = 0

        for model_id in full_chain:
            attempts += 1
            try:
                result = self._call_model(model_id, system_prompt, query, temperature, max_tokens)

                response = RouterResponse(
                    success=True,
                    content=result["content"],
                    model_used=model_id,
                    attempts=attempts,
                    classification=classification,
                    routing_decision=decision,
                    latency_ms=result["latency_ms"],
                    input_tokens=result["input_tokens"],
                    output_tokens=result["output_tokens"],
                    cost_usd=result["cost_usd"],
                    cached=False,
                )

                self.tracker.record(
                    model_id,
                    result["cost_usd"],
                    result["input_tokens"] + result["output_tokens"],
                    classification.query_type,
                )

                if self.use_cache:
                    self.cache.set(query, "any", response)

                return response

            except Exception as e:
                last_error = str(e)
                self.tracker.record_error()
                continue

        # All models failed
        return RouterResponse(
            success=False,
            content="",
            model_used="none",
            attempts=attempts,
            classification=classification,
            routing_decision=decision,
            latency_ms=0,
            input_tokens=0,
            output_tokens=0,
            cost_usd=0,
            error=last_error,
        )
