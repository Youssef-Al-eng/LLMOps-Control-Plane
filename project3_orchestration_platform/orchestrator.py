"""
orchestrator.py — Production-grade Multi-LLM Orchestration Core
Handles: auth, rate limiting, routing, fallback, cost tracking, prompt versioning, A/B testing
"""

import time
import uuid
import json
import hashlib
import random
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta
from groq import Groq


# ── Model Registry ────────────────────────────────────────────────────────────
MODELS = {
    "llama-3.3-70b-versatile": {
        "name": "Llama 3.3 70B", "emoji": "🦙",
        "tier": "premium", "cost_in": 0.00059, "cost_out": 0.00079,
        "ctx": 128000, "strengths": ["complex", "reasoning", "long_context"],
    },
    "llama-3.1-8b-instant": {
        "name": "Llama 3.1 8B", "emoji": "⚡",
        "tier": "economy", "cost_in": 0.00005, "cost_out": 0.00008,
        "ctx": 128000, "strengths": ["simple", "fast"],
    },
    "mixtral-8x7b-32768": {
        "name": "Mixtral 8x7B", "emoji": "🌀",
        "tier": "standard", "cost_in": 0.00027, "cost_out": 0.00027,
        "ctx": 32768, "strengths": ["code", "balanced"],
    },
    "gemma2-9b-it": {
        "name": "Gemma2 9B", "emoji": "💎",
        "tier": "standard", "cost_in": 0.0002, "cost_out": 0.0002,
        "ctx": 8192, "strengths": ["creative", "general"],
    },
}

ROUTING_TABLE = {
    "simple":       ["llama-3.1-8b-instant", "gemma2-9b-it"],
    "complex":      ["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
    "code":         ["mixtral-8x7b-32768", "llama-3.3-70b-versatile"],
    "creative":     ["llama-3.3-70b-versatile", "gemma2-9b-it"],
    "analytical":   ["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
    "factual":      ["llama-3.3-70b-versatile", "mixtral-8x7b-32768"],
    "long_context": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
}


# ── Data classes ──────────────────────────────────────────────────────────────
@dataclass
class User:
    user_id: str
    username: str
    api_key: str
    tier: str = "free"           # free | pro | enterprise
    monthly_budget: float = 1.0  # USD
    rate_limit_rpm: int = 10     # requests per minute
    feature_flags: Dict[str, bool] = field(default_factory=lambda: {
        "streaming": False, "priority_routing": False, "cache": True
    })
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class RequestLog:
    request_id: str
    user_id: str
    timestamp: str
    query: str
    query_type: str
    model_used: str
    prompt_version: str
    ab_variant: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cost_usd: float
    success: bool
    cached: bool
    error: Optional[str] = None
    feature: str = "default"


@dataclass
class PromptVersion:
    version_id: str
    name: str
    system_prompt: str
    created_at: str
    active: bool = True
    description: str = ""


@dataclass
class ABTest:
    test_id: str
    name: str
    variant_a: str   # prompt version id
    variant_b: str   # prompt version id
    split: float     # 0-1, fraction going to A
    active: bool = True
    results: Dict[str, Any] = field(default_factory=lambda: {
        "a_count": 0, "b_count": 0,
        "a_cost": 0.0, "b_cost": 0.0,
        "a_latency": 0.0, "b_latency": 0.0,
    })


# ── In-memory stores (replaces Redis/PostgreSQL for demo) ──────────────────────
class InMemoryStore:
    def __init__(self):
        self.users: Dict[str, User] = {}
        self.request_logs: List[RequestLog] = []
        self.prompt_versions: Dict[str, PromptVersion] = {}
        self.ab_tests: Dict[str, ABTest] = {}
        self.cache: Dict[str, Any] = {}
        self.rate_limit_windows: Dict[str, List[float]] = {}
        self.user_costs: Dict[str, float] = {}

    def seed_defaults(self):
        """Seed with demo users and prompt versions."""
        users = [
            User("u_free", "alice_free", "key_free", "free", 0.5, 5),
            User("u_pro", "bob_pro", "key_pro", "pro", 5.0, 30,
                 {"streaming": True, "priority_routing": True, "cache": True}),
            User("u_ent", "carol_enterprise", "key_ent", "enterprise", 50.0, 100,
                 {"streaming": True, "priority_routing": True, "cache": True}),
        ]
        for u in users:
            self.users[u.user_id] = u
            self.user_costs[u.user_id] = 0.0

        versions = [
            PromptVersion("v1", "Default Assistant", "You are a helpful, accurate, and concise AI assistant.", datetime.now().isoformat(), True, "Base system prompt"),
            PromptVersion("v2", "Concise Mode", "You are a helpful AI. Be extremely concise. Max 3 sentences.", datetime.now().isoformat(), True, "Ultra-short responses"),
            PromptVersion("v3", "Expert Mode", "You are a world-class expert. Provide deep, nuanced, well-structured answers with examples.", datetime.now().isoformat(), True, "Detailed expert responses"),
        ]
        for v in versions:
            self.prompt_versions[v.version_id] = v

        ab = ABTest("ab_001", "Default vs Expert", "v1", "v3", 0.5, True)
        self.ab_tests[ab.test_id] = ab

        return self


# ── Auth Manager ──────────────────────────────────────────────────────────────
class AuthManager:
    def __init__(self, store: InMemoryStore):
        self.store = store

    def authenticate(self, user_id: str) -> Optional[User]:
        return self.store.users.get(user_id)

    def create_user(self, username: str, tier: str = "free") -> User:
        uid = f"u_{uuid.uuid4().hex[:8]}"
        user = User(uid, username, f"key_{uuid.uuid4().hex[:16]}", tier,
                    {"free": 0.5, "pro": 5.0, "enterprise": 50.0}.get(tier, 0.5),
                    {"free": 5, "pro": 30, "enterprise": 100}.get(tier, 5))
        self.store.users[uid] = user
        self.store.user_costs[uid] = 0.0
        return user


# ── Rate Limiter ──────────────────────────────────────────────────────────────
class RateLimiter:
    def __init__(self, store: InMemoryStore):
        self.store = store

    def check(self, user: User) -> tuple[bool, str]:
        now = time.time()
        window = 60  # 1 minute
        key = user.user_id

        if key not in self.store.rate_limit_windows:
            self.store.rate_limit_windows[key] = []

        # Clean old entries
        self.store.rate_limit_windows[key] = [
            t for t in self.store.rate_limit_windows[key] if now - t < window
        ]

        count = len(self.store.rate_limit_windows[key])
        if count >= user.rate_limit_rpm:
            wait = window - (now - self.store.rate_limit_windows[key][0])
            return False, f"Rate limit exceeded ({count}/{user.rate_limit_rpm} rpm). Wait {wait:.0f}s"

        self.store.rate_limit_windows[key].append(now)
        return True, "OK"

    def remaining(self, user: User) -> int:
        now = time.time()
        key = user.user_id
        if key not in self.store.rate_limit_windows:
            return user.rate_limit_rpm
        recent = [t for t in self.store.rate_limit_windows[key] if now - t < 60]
        return max(0, user.rate_limit_rpm - len(recent))


# ── Budget Manager ────────────────────────────────────────────────────────────
class BudgetManager:
    def __init__(self, store: InMemoryStore):
        self.store = store

    def check(self, user: User, estimated_cost: float) -> tuple[bool, str]:
        spent = self.store.user_costs.get(user.user_id, 0.0)
        if spent + estimated_cost > user.monthly_budget:
            return False, f"Budget exceeded. Spent: ${spent:.4f} / ${user.monthly_budget:.2f}"
        return True, "OK"

    def record(self, user_id: str, cost: float):
        self.store.user_costs[user_id] = self.store.user_costs.get(user_id, 0.0) + cost

    def remaining(self, user: User) -> float:
        spent = self.store.user_costs.get(user.user_id, 0.0)
        return max(0.0, user.monthly_budget - spent)


# ── Prompt Version Manager ─────────────────────────────────────────────────────
class PromptManager:
    def __init__(self, store: InMemoryStore):
        self.store = store

    def get(self, version_id: str) -> Optional[PromptVersion]:
        return self.store.prompt_versions.get(version_id)

    def create(self, name: str, prompt: str, description: str = "") -> PromptVersion:
        vid = f"v{len(self.store.prompt_versions) + 1}"
        pv = PromptVersion(vid, name, prompt, datetime.now().isoformat(), True, description)
        self.store.prompt_versions[vid] = pv
        return pv

    def list_active(self) -> List[PromptVersion]:
        return [v for v in self.store.prompt_versions.values() if v.active]

    def resolve_ab(self, ab_test: ABTest) -> tuple[str, str]:
        """Return (variant_label, prompt_version_id)."""
        if random.random() < ab_test.split:
            return "A", ab_test.variant_a
        return "B", ab_test.variant_b


# ── Classifier ────────────────────────────────────────────────────────────────
class QueryClassifier:
    PROMPT = """Classify the user query. Return ONLY valid JSON (no markdown):
{"query_type": "<simple|complex|code|creative|analytical|factual|long_context>", "confidence": <0-1>}"""

    def __init__(self, client: Groq):
        self.client = client

    def classify(self, query: str) -> tuple[str, float]:
        wc = len(query.split())
        code_kws = ["python", "javascript", "code", "function", "debug", "error", "implement", "```", "def ", "class "]
        if any(k in query.lower() for k in code_kws): return "code", 0.9
        if wc <= 8: return "simple", 0.9

        try:
            r = self.client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "system", "content": self.PROMPT},
                          {"role": "user", "content": query[:400]}],
                temperature=0.1, max_tokens=80,
            )
            raw = r.choices[0].message.content.strip()
            if "```" in raw: raw = raw.split("```")[1].replace("json", "").strip()
            data = json.loads(raw)
            return data.get("query_type", "simple"), float(data.get("confidence", 0.7))
        except:
            if wc > 100: return "complex", 0.6
            return "simple", 0.5


# ── Response Cache ─────────────────────────────────────────────────────────────
class ResponseCache:
    def __init__(self, store: InMemoryStore, max_size: int = 500):
        self.store = store
        self.max_size = max_size

    def _key(self, query: str, model: str, version: str) -> str:
        return hashlib.md5(f"{model}:{version}:{query}".encode()).hexdigest()

    def get(self, query: str, model: str, version: str) -> Optional[dict]:
        return self.store.cache.get(self._key(query, model, version))

    def set(self, query: str, model: str, version: str, value: dict):
        if len(self.store.cache) >= self.max_size:
            oldest = next(iter(self.store.cache))
            del self.store.cache[oldest]
        self.store.cache[self._key(query, model, version)] = value

    def size(self) -> int:
        return len(self.store.cache)


# ── Observability ─────────────────────────────────────────────────────────────
class ObservabilityEngine:
    def __init__(self, store: InMemoryStore):
        self.store = store

    def record(self, log: RequestLog):
        self.store.request_logs.append(log)
        # Keep last 500 logs
        if len(self.store.request_logs) > 500:
            self.store.request_logs = self.store.request_logs[-500:]

    def get_dashboard_data(self) -> dict:
        logs = self.store.request_logs
        if not logs:
            return {}

        total = len(logs)
        successes = sum(1 for l in logs if l.success)
        total_cost = sum(l.cost_usd for l in logs)
        total_tokens = sum(l.input_tokens + l.output_tokens for l in logs)
        avg_latency = sum(l.latency_ms for l in logs if l.success) / max(successes, 1)
        cache_hits = sum(1 for l in logs if l.cached)

        # Model usage
        model_stats: dict = {}
        for log in logs:
            m = log.model_used
            if m not in model_stats:
                model_stats[m] = {"queries": 0, "cost": 0.0, "tokens": 0, "latency_sum": 0.0}
            model_stats[m]["queries"] += 1
            model_stats[m]["cost"] += log.cost_usd
            model_stats[m]["tokens"] += log.input_tokens + log.output_tokens
            model_stats[m]["latency_sum"] += log.latency_ms

        # Query type distribution
        type_dist: dict = {}
        for log in logs:
            type_dist[log.query_type] = type_dist.get(log.query_type, 0) + 1

        # Per-user costs
        user_costs: dict = {}
        for log in logs:
            user_costs[log.user_id] = user_costs.get(log.user_id, 0.0) + log.cost_usd

        # AB test results
        ab_results = {}
        for ab_id, ab in self.store.ab_tests.items():
            ab_results[ab.name] = ab.results

        # Recent logs
        recent = [asdict(l) for l in logs[-10:]][::-1]

        return {
            "total_requests": total,
            "success_rate": successes / max(total, 1),
            "total_cost": total_cost,
            "total_tokens": total_tokens,
            "avg_latency_ms": avg_latency,
            "cache_hit_rate": cache_hits / max(total, 1),
            "model_stats": model_stats,
            "type_distribution": type_dist,
            "user_costs": user_costs,
            "ab_results": ab_results,
            "recent_logs": recent,
            "total_users": len(self.store.users),
        }


# ── Main Gateway ──────────────────────────────────────────────────────────────
class OrchestrationGateway:
    """
    Full production orchestration gateway.
    """

    def __init__(self, groq_api_key: str):
        self.client = Groq(api_key=groq_api_key)
        self.store = InMemoryStore().seed_defaults()
        self.auth = AuthManager(self.store)
        self.rate_limiter = RateLimiter(self.store)
        self.budget = BudgetManager(self.store)
        self.prompt_mgr = PromptManager(self.store)
        self.classifier = QueryClassifier(self.client)
        self.cache = ResponseCache(self.store)
        self.obs = ObservabilityEngine(self.store)

    def _call_model(self, model_id: str, system: str, query: str,
                    temp: float, max_tok: int) -> dict:
        start = time.perf_counter()
        r = self.client.chat.completions.create(
            model=model_id,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": query}],
            temperature=temp, max_tokens=max_tok,
        )
        lat = (time.perf_counter() - start) * 1000
        content = r.choices[0].message.content
        usage = r.usage
        in_t = usage.prompt_tokens if usage else 0
        out_t = usage.completion_tokens if usage else 0
        m = MODELS[model_id]
        cost = (in_t / 1000 * m["cost_in"]) + (out_t / 1000 * m["cost_out"])
        return {"content": content, "in_t": in_t, "out_t": out_t,
                "latency": lat, "cost": cost}

    def process(self, user_id: str, query: str, feature: str = "default",
                temperature: float = 0.7, max_tokens: int = 1024,
                ab_test_id: Optional[str] = None,
                force_model: Optional[str] = None) -> dict:

        request_id = f"req_{uuid.uuid4().hex[:12]}"
        ts = datetime.now().isoformat()

        # ── Auth ──────────────────────────────────────────────────────────────
        user = self.auth.authenticate(user_id)
        if not user:
            return {"success": False, "error": "Unauthorized", "request_id": request_id}

        # ── Rate limit ────────────────────────────────────────────────────────
        ok, msg = self.rate_limiter.check(user)
        if not ok:
            return {"success": False, "error": msg, "request_id": request_id}

        # ── Classify ──────────────────────────────────────────────────────────
        query_type, confidence = self.classifier.classify(query)

        # ── A/B Test / Prompt version ─────────────────────────────────────────
        ab_variant = "none"
        prompt_version_id = "v1"

        if ab_test_id and ab_test_id in self.store.ab_tests:
            ab = self.store.ab_tests[ab_test_id]
            if ab.active:
                ab_variant, prompt_version_id = self.prompt_mgr.resolve_ab(ab)
                res = ab.results
                if ab_variant == "A":
                    res["a_count"] += 1
                else:
                    res["b_count"] += 1
        else:
            # Use active AB test if exists
            active_abs = [a for a in self.store.ab_tests.values() if a.active]
            if active_abs:
                ab = active_abs[0]
                ab_variant, prompt_version_id = self.prompt_mgr.resolve_ab(ab)
                res = ab.results
                if ab_variant == "A":
                    res["a_count"] += 1
                else:
                    res["b_count"] += 1

        pv = self.prompt_mgr.get(prompt_version_id)
        system_prompt = pv.system_prompt if pv else "You are a helpful AI assistant."

        # ── Model selection ───────────────────────────────────────────────────
        if force_model and force_model in MODELS:
            model_chain = [force_model]
        else:
            model_chain = ROUTING_TABLE.get(query_type, list(MODELS.keys()))
            if user.feature_flags.get("priority_routing"):
                # Premium users get best model first
                model_chain = ["llama-3.3-70b-versatile"] + [m for m in model_chain if m != "llama-3.3-70b-versatile"]

        # ── Cache check ───────────────────────────────────────────────────────
        cached_resp = None
        if user.feature_flags.get("cache"):
            cached_resp = self.cache.get(query, model_chain[0], prompt_version_id)

        if cached_resp:
            log = RequestLog(
                request_id=request_id, user_id=user_id, timestamp=ts,
                query=query[:100], query_type=query_type, model_used=model_chain[0],
                prompt_version=prompt_version_id, ab_variant=ab_variant,
                input_tokens=cached_resp["in_t"], output_tokens=cached_resp["out_t"],
                latency_ms=0, cost_usd=0, success=True, cached=True, feature=feature,
            )
            self.obs.record(log)
            return {**cached_resp, "success": True, "cached": True,
                    "request_id": request_id, "query_type": query_type,
                    "model_used": model_chain[0], "prompt_version": prompt_version_id,
                    "ab_variant": ab_variant, "latency_ms": 0, "cost_usd": 0,
                    "rate_limit_remaining": self.rate_limiter.remaining(user),
                    "budget_remaining": self.budget.remaining(user)}

        # ── Budget estimate ────────────────────────────────────────────────────
        est_cost = (max_tokens / 1000) * MODELS[model_chain[0]]["cost_out"]
        ok, msg = self.budget.check(user, est_cost)
        if not ok:
            return {"success": False, "error": msg, "request_id": request_id}

        # ── Call with fallback ─────────────────────────────────────────────────
        last_error = None
        for attempt, model_id in enumerate(model_chain, 1):
            try:
                result = self._call_model(model_id, system_prompt, query, temperature, max_tokens)

                # Record budget
                self.budget.record(user_id, result["cost"])

                # Update AB test metrics
                active_abs = [a for a in self.store.ab_tests.values() if a.active]
                if active_abs:
                    ab = active_abs[0]
                    res = ab.results
                    if ab_variant == "A":
                        res["a_cost"] += result["cost"]
                        res["a_latency"] = (res["a_latency"] * max(res["a_count"] - 1, 1) + result["latency"]) / max(res["a_count"], 1)
                    elif ab_variant == "B":
                        res["b_cost"] += result["cost"]
                        res["b_latency"] = (res["b_latency"] * max(res["b_count"] - 1, 1) + result["latency"]) / max(res["b_count"], 1)

                # Cache
                if user.feature_flags.get("cache"):
                    self.cache.set(query, model_id, prompt_version_id, result)

                # Log
                log = RequestLog(
                    request_id=request_id, user_id=user_id, timestamp=ts,
                    query=query[:100], query_type=query_type, model_used=model_id,
                    prompt_version=prompt_version_id, ab_variant=ab_variant,
                    input_tokens=result["in_t"], output_tokens=result["out_t"],
                    latency_ms=result["latency"], cost_usd=result["cost"],
                    success=True, cached=False, feature=feature,
                )
                self.obs.record(log)

                return {
                    "success": True, "content": result["content"],
                    "request_id": request_id, "query_type": query_type,
                    "model_used": model_id, "prompt_version": prompt_version_id,
                    "ab_variant": ab_variant, "attempt": attempt,
                    "latency_ms": result["latency"], "cost_usd": result["cost"],
                    "input_tokens": result["in_t"], "output_tokens": result["out_t"],
                    "cached": False,
                    "rate_limit_remaining": self.rate_limiter.remaining(user),
                    "budget_remaining": self.budget.remaining(user),
                }

            except Exception as e:
                last_error = str(e)
                log = RequestLog(
                    request_id=request_id, user_id=user_id, timestamp=ts,
                    query=query[:100], query_type=query_type, model_used=model_id,
                    prompt_version=prompt_version_id, ab_variant=ab_variant,
                    input_tokens=0, output_tokens=0,
                    latency_ms=0, cost_usd=0, success=False, cached=False,
                    error=str(e), feature=feature,
                )
                self.obs.record(log)
                continue

        return {"success": False, "error": f"All models failed. Last: {last_error}",
                "request_id": request_id}
