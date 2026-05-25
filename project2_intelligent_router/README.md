# 🧭 Intelligent Multi-LLM Router

> Automatically **classify** incoming queries and **route** them to the optimal Groq model — with fallback chains, response caching, and cost tracking.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red)
![Groq](https://img.shields.io/badge/Groq-API-orange)

---

## 🧠 How It Works

```
User Query
    │
    ▼
┌─────────────────┐
│   Classifier    │  (llama-3.1-8b-instant — cheap & fast)
│  query_type     │  → simple / complex / code / creative /
│  complexity     │     analytical / factual / long_context
│  confidence     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Routing Table  │  Maps query_type → ordered model list
│  (priority)     │  e.g. code → [Mixtral, Llama70B, Llama8B]
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Cache Check    │  In-memory LRU cache (200 entries)
│  (MD5 hash)     │  Hit → return instantly, $0 cost
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Groq API      │  Try model #1 → fallback #2 → fallback #3
│   + Fallback    │  Records latency, tokens, cost per call
└────────┬────────┘
         │
         ▼
    Response + Full Metrics
```

---

## 🚀 Features

| Feature | Description |
|---|---|
| **Auto-Classification** | LLM-based + rule-based query type detection (7 categories) |
| **Smart Routing** | Maps query type to best model using priority routing table |
| **Fallback Chain** | Auto-retries with next best model on failure |
| **Response Cache** | In-memory LRU cache (MD5 hashed) — zero cost on cache hits |
| **Cost Tracking** | Per-query, per-model, and cumulative cost + token tracking |
| **Cost-Optimize Mode** | Toggle to prefer cheapest model over best quality |
| **Classify-Only Mode** | Preview routing decision before spending tokens |
| **Session Analytics** | Pie charts, bar charts, and sortable history table |
| **Example Queries** | One-click example queries for all 6 query types |

---

## 🗺️ Routing Table

| Query Type | Priority 1 | Priority 2 | Priority 3 |
|---|---|---|---|
| `simple` | Llama 3.1 8B ⚡ | Gemma2 9B 💎 | Mixtral 🌀 |
| `complex` | Llama 3.3 70B 🦙 | Mixtral 🌀 | Llama 3.1 8B ⚡ |
| `code` | Mixtral 🌀 | Llama 3.3 70B 🦙 | Llama 3.1 8B ⚡ |
| `long_context` | Llama 3.3 70B 🦙 | Llama 3.1 8B ⚡ | Mixtral 🌀 |
| `creative` | Llama 3.3 70B 🦙 | Gemma2 9B 💎 | Mixtral 🌀 |
| `analytical` | Llama 3.3 70B 🦙 | Mixtral 🌀 | Llama 3.1 8B ⚡ |
| `factual` | Llama 3.3 70B 🦙 | Mixtral 🌀 | Gemma2 9B 💎 |

---

## 📦 Installation

```bash
cd project2_intelligent_router
pip install -r requirements.txt

# Optional: set API key as environment variable
export GROQ_API_KEY="gsk_your_key_here"
```

---

## ▶️ Run

```bash
streamlit run app.py
```

Open → `http://localhost:8501`

---

## 🗂️ Project Structure

```
project2_intelligent_router/
├── router.py           # Core: classifier, routing logic, cache, cost tracker
├── app.py              # Streamlit UI
├── requirements.txt
└── README.md
```

---

## 🔧 Key Classes

### `IntelligentRouter`
Main orchestrator.
```python
router = IntelligentRouter(api_key, use_cache=True, cost_optimize=False)
response = router.route("Explain quantum entanglement")
print(response.content)
print(response.classification.query_type)   # "complex"
print(response.model_used)                   # "llama-3.3-70b-versatile"
print(f"${response.cost_usd:.5f}")
```

### `ClassificationResult`
```python
@dataclass
class ClassificationResult:
    query_type: str       # one of 7 categories
    confidence: float     # 0.0 – 1.0
    reasoning: str        # one-sentence explanation
    word_count: int
    complexity_score: int # 1 – 10
```

### `SimpleCache`
In-memory LRU cache. No Redis needed.
- `cache.get(prompt, model)` → cached `RouterResponse` or `None`
- `cache.set(prompt, model, value)` → stores response
- `cache.size()` → current entry count

### `CostTracker`
Tracks all usage stats.
```python
stats = router.tracker.summary()
# → total_cost, total_queries, cache_hit_rate, model_usage, query_type_counts
```

---

## 💡 Cost Optimization Tips

1. **Enable caching** — repeated queries cost $0
2. **Use Cost-Optimize mode** — routes simple queries to Llama 8B ($0.00005/1k)
3. **Classify-only first** — preview routing without spending tokens
4. **Lower max_tokens** — reduce output cost for brief answers

---

*Built as part of Phase 7 AI Engineering Projects*
