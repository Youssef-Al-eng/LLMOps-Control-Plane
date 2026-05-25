# 🚀 LLMOps Control Plane

> A production-grade suite for **LLM routing, orchestration, benchmarking, observability, and multi-model optimization** powered by Groq ultra-fast inference.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red)
![Groq](https://img.shields.io/badge/Groq-API-orange)
![License](https://img.shields.io/badge/License-MIT-green)

---

# 📦 Projects Included

This repository contains **3 advanced AI Engineering projects** focused on modern **LLMOps**, intelligent routing systems, and production orchestration.

| Project | Description |
|---|---|
| ⚡ **LLM Router Dashboard** | Compare multiple LLMs side-by-side with latency, cost, and token analytics |
| 🧭 **Intelligent Multi-LLM Router** | Auto-classify and route queries to the optimal model with caching + fallbacks |
| 🏭 **Production Orchestration Platform** | Full production-grade LLM gateway with auth, budgets, A/B testing, observability |

---

# 🏗️ Repository Structure

```bash
llmops-control-plane/
│
├── project1_llm_dashboard/
│   ├── app.py
│   ├── requirements.txt
│   └── README.md
│
├── project2_intelligent_router/
│   ├── router.py
│   ├── app.py
│   ├── requirements.txt
│   └── README.md
│
├── project3_orchestration_platform/
│   ├── orchestrator.py
│   ├── app.py
│   ├── requirements.txt
│   └── README.md
│
└── README.md
```

---

# ⚡ Project 1 — LLM Router Dashboard

> Compare responses from multiple LLMs side-by-side in real time.

## ✨ Features

- Compare up to 4 Groq models simultaneously
- Real-time latency, token, and cost tracking
- Auto badges:
  - ⚡ Fastest
  - 💰 Cheapest
  - 📝 Most Detailed
- Plotly visualizations
- Query history tracking
- Session analytics
- Dark themed Streamlit UI

## 🤖 Supported Models

- Llama 3.3 70B
- Llama 3.1 8B
- Mixtral 8x7B
- Gemma2 9B

## ▶️ Run

```bash
cd project1_llm_dashboard

pip install -r requirements.txt

streamlit run app.py
```

---

# 🧭 Project 2 — Intelligent Multi-LLM Router

> Automatically classify incoming requests and route them to the optimal model.

## 🧠 Core Workflow

```text
Query
  → Classification
  → Routing Table
  → Cache Check
  → Model Execution
  → Fallback Chain
  → Response + Metrics
```

## ✨ Features

- LLM-based query classification
- 7 query categories
- Smart routing tables
- Automatic fallback chains
- In-memory LRU caching
- Cost optimization mode
- Classify-only preview mode
- Query analytics dashboards

## 🗺️ Query Types

- simple
- complex
- code
- creative
- analytical
- factual
- long_context

## ▶️ Run

```bash
cd project2_intelligent_router

pip install -r requirements.txt

streamlit run app.py
```

---

# 🏭 Project 3 — Production Orchestration Platform

> Full production-grade multi-LLM gateway and orchestration system.

## 🏗️ Includes

### 🔐 Authentication & User Management
- Multi-tier users
- Feature flags
- Session handling

### 🚦 Rate Limiting
- Sliding window RPM limits
- Per-user enforcement

### 💰 Budget Enforcement
- Monthly spend limits
- Real-time cost tracking

### 🧠 Intelligent Routing
- Query classification
- Priority routing chains
- Premium routing logic

### 🔄 Fallback Chains
- Automatic retry pipelines
- Failure observability

### 📝 Prompt Versioning
- Versioned prompts
- Prompt management UI

### 🧪 A/B Testing
- Traffic splitting
- Variant performance metrics

### 📊 Observability Dashboard
- KPIs
- Request tracing
- Cost analytics
- Usage charts

## ▶️ Run

```bash
cd project3_orchestration_platform

pip install -r requirements.txt

streamlit run app.py
```

---

# 🔑 Environment Variables

```bash
GROQ_API_KEY=gsk_your_key_here
```

Get your free API key at:

https://console.groq.com

---

# 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| LLM Provider | Groq API |
| Visualization | Plotly |
| Data Processing | Pandas |
| Tokenization | tiktoken |
| Language | Python 3.10+ |

---

# 🎯 Skills Demonstrated

This repository demonstrates advanced concepts in:

- LLMOps
- AI Infrastructure Engineering
- Intelligent Model Routing
- Production AI Gateways
- Multi-LLM Orchestration
- Observability Systems
- Prompt Engineering
- Cost Optimization
- Caching Systems
- A/B Testing Frameworks
- Rate Limiting
- AI Platform Architecture

---

# 🚀 Future Improvements

- Redis integration
- PostgreSQL persistence
- Kubernetes deployment
- Streaming responses
- OpenTelemetry tracing
- LangGraph integration
- Async execution engine
- Docker support
- CI/CD pipelines

---


# 👨‍💻 Author
Youssef Alaa