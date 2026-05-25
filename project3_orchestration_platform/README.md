# 🏭 Production Multi-LLM Orchestration Platform

> A **full production-grade gateway** for multi-LLM orchestration — authentication, rate limiting, intelligent routing, fallback chains, cost tracking per user, prompt versioning, A/B testing, and an observability dashboard. All powered by **Groq API**.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red)
![Groq](https://img.shields.io/badge/Groq-API-orange)
![Grade](https://img.shields.io/badge/Grade-Production-gold)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   ORCHESTRATION GATEWAY                 │
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐  │
│  │   AUTH   │  │  RATE    │  │  BUDGET MANAGER      │  │
│  │ MANAGER  │→ │ LIMITER  │→ │  Per-user monthly    │  │
│  │ User     │  │ Per-user │  │  budget enforcement  │  │
│  │ sessions │  │ RPM      │  │                      │  │
│  └──────────┘  └──────────┘  └──────────────────────┘  │
│        │                              │                  │
│        ▼                              ▼                  │
│  ┌──────────────────┐   ┌───────────────────────────┐  │
│  │ QUERY CLASSIFIER │   │   A/B TEST ENGINE         │  │
│  │ LLM + rule-based │   │   Prompt variant routing  │  │
│  │ 7 query types    │   │   50/50 or custom split   │  │
│  └────────┬─────────┘   └───────────┬───────────────┘  │
│           │                         │                    │
│           ▼                         ▼                    │
│  ┌─────────────────────────────────────────────────┐    │
│  │          INTELLIGENT MODEL ROUTER               │    │
│  │  query_type → [model1, model2, model3] chain    │    │
│  │  Priority routing for premium users             │    │
│  │  Force-model override available                 │    │
│  └──────────────────┬──────────────────────────────┘    │
│                     │                                    │
│  ┌──────────────────▼──────────────────────────────┐    │
│  │              RESPONSE CACHE                     │    │
│  │  MD5(query + model + prompt_version) → response │    │
│  │  500-entry LRU, $0 cost on hit                  │    │
│  └──────────────────┬──────────────────────────────┘    │
│                     │                                    │
│  ┌──────────────────▼──────────────────────────────┐    │
│  │              GROQ API LAYER                     │    │
│  │  Try model[0] → fallback model[1] → model[2]   │    │
│  │  Track tokens, latency, cost per attempt        │    │
│  └──────────────────┬──────────────────────────────┘    │
│                     │                                    │
│  ┌──────────────────▼──────────────────────────────┐    │
│  │           OBSERVABILITY ENGINE                  │    │
│  │  Request log (500 entries), per-model stats     │    │
│  │  Per-user costs, A/B results, type distribution │    │
│  └─────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 Features

### 🔐 Authentication & User Management
- Multi-tier users: `free` / `pro` / `enterprise`
- Per-user feature flags: cache, priority routing, streaming
- Create new users from the UI

### 🚦 Rate Limiting
- Per-user RPM (requests per minute) limits
- Sliding window (60-second) enforcement
- Real-time remaining capacity display

### 💰 Budget Management
- Per-user monthly spending limits
- Real-time budget tracking ($0.0001 precision)
- Pre-request budget estimation and enforcement

### 🧠 Intelligent Routing
- 7 query type classifiers: simple, complex, code, creative, analytical, factual, long_context
- Priority routing table: each type maps to an ordered model chain
- Premium users get best-model-first routing
- Force-model override for testing

### 🔄 Fallback Chain
- Auto-retries with next model on failure
- Logs each attempt with error details
- Observability captures which fallback was triggered

### 🗂️ Response Cache
- MD5-hashed cache keyed on `(query, model, prompt_version)`
- 500-entry LRU with automatic eviction
- Per-user cache toggle (enterprise feature)

### 📝 Prompt Version Manager
- Named, versioned system prompts
- Create new versions from the UI
- Version ID tracked in every request log

### 🧪 A/B Testing
- Route traffic between two prompt versions
- Configurable split (10%–90%)
- Live metrics: request counts, avg latency, total cost per variant
- Visual bar chart comparison
- Create new tests from the UI

### 📊 Observability Dashboard
- 6 live KPI cards: requests, success rate, cost, latency, cache rate, tokens
- 3 charts: query type donut, model usage bar, cost per user bar
- Full model performance table
- Scrollable recent request log with full metadata

---

## 👥 Demo Users

| User | Tier | Budget | Rate Limit | Features |
|---|---|---|---|---|
| alice_free | 🆓 free | $0.50 | 5 rpm | Basic |
| bob_pro | ⭐ pro | $5.00 | 30 rpm | Cache + Priority |
| carol_enterprise | 🏆 enterprise | $50.00 | 100 rpm | All features |

---

## 📦 Installation

```bash
cd project3_orchestration_platform
pip install -r requirements.txt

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
project3_orchestration_platform/
├── orchestrator.py     # Core gateway engine (all business logic)
├── app.py              # Streamlit UI (5 tabs)
├── requirements.txt
└── README.md
```

---

## 🔧 Core Classes

| Class | Role |
|---|---|
| `OrchestrationGateway` | Main entry point — wires all components |
| `AuthManager` | User lookup and creation |
| `RateLimiter` | Sliding-window RPM enforcement |
| `BudgetManager` | Per-user spend tracking and limits |
| `QueryClassifier` | LLM + rule-based query type detection |
| `PromptManager` | Version CRUD and A/B resolution |
| `ResponseCache` | MD5-hashed LRU response cache |
| `ObservabilityEngine` | Request logging and dashboard aggregation |
| `InMemoryStore` | Unified state store (replaces Redis + PG for demo) |

---

## 🔑 API Key

Get your free Groq key at → [console.groq.com](https://console.groq.com)

All models used: Llama 3.3 70B, Llama 3.1 8B, Mixtral 8x7B, Gemma2 9B

---

## 🗺️ Navigation

| Tab | Contents |
|---|---|
| 🚀 Gateway | Send queries, see full routing trace + response |
| 👥 Users | Manage users, view rate limit windows |
| 📝 Prompts | Create and manage prompt versions |
| 🧪 A/B Tests | Run and compare prompt experiments |
| 📊 Observability | Live KPIs, charts, model stats, request logs |

---

*Built as part of Phase 7 AI Engineering Projects — Production Grade Edition*
