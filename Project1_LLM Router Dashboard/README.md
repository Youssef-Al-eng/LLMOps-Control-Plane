# ⚡ LLM Router Dashboard

> Compare responses from multiple LLM models **side-by-side** — powered by Groq's ultra-fast inference API.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-red)
![Groq](https://img.shields.io/badge/Groq-API-orange)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 🚀 Features

| Feature | Description |
|---|---|
| **Side-by-Side Comparison** | Query up to 4 models simultaneously and compare outputs |
| **Real-time Metrics** | Token count, cost (USD), latency (ms), tokens/sec for each model |
| **Smart Badges** | Auto-highlights ⚡ Fastest, 💰 Cheapest, 📝 Most Detailed |
| **System Prompt Presets** | 5 built-in roles: Assistant, Code Expert, Writer, Analyst, Teacher |
| **Visual Charts** | Interactive Plotly bar charts for latency comparison |
| **Query History** | Track last 5 queries with full metrics |
| **Session Stats** | Cumulative query count and total cost tracking |
| **Dark Theme UI** | Beautiful dark dashboard with custom fonts & gradient accents |

---

## 🤖 Supported Models (via Groq)

| Model | ID | Speed | Best For |
|---|---|---|---|
| 🦙 Llama 3.3 70B | `llama-3.3-70b-versatile` | Fast | Complex reasoning |
| ⚡ Llama 3.1 8B | `llama-3.1-8b-instant` | Ultra-fast | Quick responses |
| 🌀 Mixtral 8x7B | `mixtral-8x7b-32768` | Fast | Balanced tasks |
| 💎 Gemma2 9B | `gemma2-9b-it` | Fast | General purpose |

---

## 📦 Installation

```bash
# 1. Clone or navigate to this directory
cd project1_llm_dashboard

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set your Groq API key (optional - can also enter in sidebar)
export GROQ_API_KEY="gsk_your_key_here"
```

Get your **free** Groq API key at → [console.groq.com](https://console.groq.com)

---

## ▶️ Run the App

```bash
streamlit run app.py
```

Then open → `http://localhost:8501`

---

## 🎯 How to Use

1. **Enter API Key** — Paste your Groq API key in the left sidebar
2. **Select Models** — Choose 2–4 models to compare
3. **Set Parameters** — Adjust temperature and max tokens
4. **Choose a Role** — Pick a system prompt preset or write your own
5. **Enter Prompt** — Type your question or task
6. **Click RUN COMPARISON** — Results appear side-by-side with full metrics
7. **Analyze** — Use the summary table and chart to find the best model

---

## 💡 Use Cases

- **Cost Optimization** — Find the cheapest model for your use case
- **Speed Testing** — Identify fastest model for latency-sensitive apps
- **Quality Comparison** — Evaluate response quality across models
- **Prompt Engineering** — Test how different models respond to your prompts
- **Model Selection** — Make data-driven decisions for production deployments

---

## 📊 Metrics Explained

| Metric | Formula |
|---|---|
| **Latency** | Wall-clock time from request to full response |
| **Input Tokens** | Tokens in system prompt + user message |
| **Output Tokens** | Tokens in model's response |
| **Cost** | `(input_tokens × input_rate + output_tokens × output_rate) / 1000` |
| **Speed** | `output_tokens / latency_seconds` |

---

## 🗂️ Project Structure

```
project1_llm_dashboard/
├── app.py              # Main Streamlit application
├── requirements.txt    # Python dependencies
└── README.md           # This file
```

---

## 🔑 Environment Variables

| Variable | Description | Required |
|---|---|---|
| `GROQ_API_KEY` | Your Groq API key | Optional (can enter in UI) |

---

## 🧰 Stack

- **Frontend**: Streamlit + Custom CSS (JetBrains Mono + Syne fonts)
- **LLM API**: Groq Cloud (ultra-fast inference)
- **Charts**: Plotly
- **Data**: Pandas
- **Tokenization**: tiktoken (cl100k_base)

---

*Built as part of Phase 7 AI Engineering Projects*
