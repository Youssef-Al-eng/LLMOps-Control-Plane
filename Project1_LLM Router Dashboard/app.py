"""
🟢 Phase 7 - Project 1: LLM Router Dashboard
Compare responses from multiple LLM models side-by-side using Groq API
"""

import streamlit as st
import time
import os
from groq import Groq
import tiktoken

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LLM Router Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap');

:root {
    --bg: #0a0a0f;
    --surface: #12121a;
    --border: #1e1e2e;
    --accent1: #7c3aed;
    --accent2: #06b6d4;
    --accent3: #10b981;
    --text: #e2e8f0;
    --muted: #64748b;
}

html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'Syne', sans-serif;
}

[data-testid="stSidebar"] {
    background-color: var(--surface) !important;
    border-right: 1px solid var(--border);
}

.stTextArea textarea, .stTextInput input {
    background-color: var(--surface) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
    border-radius: 8px !important;
}

.stButton > button {
    background: linear-gradient(135deg, var(--accent1), var(--accent2)) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: 1px !important;
    padding: 0.6rem 2rem !important;
    transition: all 0.3s !important;
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(124, 58, 237, 0.4) !important;
}

.metric-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin: 0.4rem 0;
    font-family: 'JetBrains Mono', monospace;
}

.metric-value {
    font-size: 1.6rem;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
}

.model-header {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 1.1rem;
    letter-spacing: 0.5px;
    padding: 0.5rem 1rem;
    border-radius: 8px;
    margin-bottom: 0.5rem;
    display: inline-block;
}

.response-box {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.2rem;
    min-height: 200px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.85rem;
    line-height: 1.7;
    white-space: pre-wrap;
    overflow-x: auto;
}

.title-hero {
    font-family: 'Syne', sans-serif;
    font-size: 2.8rem;
    font-weight: 800;
    background: linear-gradient(135deg, #7c3aed, #06b6d4, #10b981);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -1px;
    line-height: 1.1;
}

.subtitle {
    color: var(--muted);
    font-size: 1rem;
    margin-top: -0.5rem;
    margin-bottom: 1.5rem;
    font-family: 'JetBrains Mono', monospace;
}

.winner-badge {
    background: linear-gradient(135deg, #10b981, #06b6d4);
    color: white;
    padding: 0.2rem 0.8rem;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 1px;
}

.stSelectbox select, [data-baseweb="select"] {
    background-color: var(--surface) !important;
    color: var(--text) !important;
}

div[data-testid="metric-container"] {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    padding: 0.8rem !important;
}

.stMarkdown code {
    background: var(--border) !important;
    color: var(--accent2) !important;
    border-radius: 4px;
    padding: 0.1rem 0.4rem;
}

.stAlert {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
}

[data-testid="stMetricValue"] { color: var(--text) !important; }
[data-testid="stMetricLabel"] { color: var(--muted) !important; }
[data-testid="stMetricDelta"] { font-family: 'JetBrains Mono', monospace !important; }

hr { border-color: var(--border) !important; }

.stSpinner > div { border-top-color: var(--accent1) !important; }
</style>
""", unsafe_allow_html=True)

# ── Model configs ─────────────────────────────────────────────────────────────
MODELS = {
    "Llama 3.3 70B": {
        "id": "llama-3.3-70b-versatile",
        "cost_per_1k_input": 0.00059,
        "cost_per_1k_output": 0.00079,
        "color": "#7c3aed",
        "emoji": "🦙",
    },
    "Llama 3.1 8B": {
        "id": "llama-3.1-8b-instant",
        "cost_per_1k_input": 0.00005,
        "cost_per_1k_output": 0.00008,
        "color": "#06b6d4",
        "emoji": "⚡",
    },
    "Mixtral 8x7B": {
        "id": "mixtral-8x7b-32768",
        "cost_per_1k_input": 0.00027,
        "cost_per_1k_output": 0.00027,
        "color": "#10b981",
        "emoji": "🌀",
    },
    "Gemma2 9B": {
        "id": "gemma2-9b-it",
        "cost_per_1k_input": 0.0002,
        "cost_per_1k_output": 0.0002,
        "color": "#f59e0b",
        "emoji": "💎",
    },
}

SYSTEM_PRESETS = {
    "🧠 General Assistant": "You are a helpful, concise, and accurate AI assistant.",
    "💻 Code Expert": "You are an expert software engineer. Provide clean, efficient, well-commented code with explanations.",
    "✍️ Creative Writer": "You are a creative writer with vivid imagination. Write engaging, descriptive content.",
    "📊 Data Analyst": "You are a data analysis expert. Provide structured, analytical responses with insights.",
    "🎓 Teacher": "You are a patient teacher. Explain concepts clearly with examples, suitable for beginners.",
}

# ── Helper functions ──────────────────────────────────────────────────────────
def count_tokens(text: str) -> int:
    try:
        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except:
        return len(text.split()) * 1.3  # rough estimate

def calc_cost(input_tokens: int, output_tokens: int, model_name: str) -> float:
    m = MODELS[model_name]
    return (input_tokens / 1000 * m["cost_per_1k_input"]) + \
           (output_tokens / 1000 * m["cost_per_1k_output"])

def query_groq(client: Groq, model_name: str, system_prompt: str, user_prompt: str, temperature: float, max_tokens: int):
    model_id = MODELS[model_name]["id"]
    input_tokens = count_tokens(system_prompt + user_prompt)
    
    start = time.perf_counter()
    try:
        response = client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        latency = (time.perf_counter() - start) * 1000
        content = response.choices[0].message.content
        output_tokens = count_tokens(content)
        usage = response.usage
        actual_input = usage.prompt_tokens if usage else input_tokens
        actual_output = usage.completion_tokens if usage else output_tokens
        cost = calc_cost(actual_input, actual_output, model_name)
        return {
            "success": True,
            "content": content,
            "input_tokens": actual_input,
            "output_tokens": actual_output,
            "total_tokens": actual_input + actual_output,
            "latency_ms": latency,
            "cost_usd": cost,
            "tokens_per_sec": actual_output / (latency / 1000) if latency > 0 else 0,
        }
    except Exception as e:
        latency = (time.perf_counter() - start) * 1000
        return {
            "success": False,
            "content": f"❌ Error: {str(e)}",
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "latency_ms": latency,
            "cost_usd": 0,
            "tokens_per_sec": 0,
        }

def color_metric(value, best_value, higher_is_better=True):
    if value == best_value:
        return "🥇"
    return ""

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="title-hero" style="font-size:1.6rem;">⚡ LLM Router</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Dashboard v1.0</div>', unsafe_allow_html=True)
    st.divider()

    api_key = st.text_input(
        "🔑 Groq API Key",
        type="password",
        placeholder="gsk_...",
        help="Get your free key at console.groq.com",
        value=os.getenv("GROQ_API_KEY", ""),
    )

    st.divider()
    st.markdown("**⚙️ Model Selection**")
    selected_models = st.multiselect(
        "Choose models to compare",
        list(MODELS.keys()),
        default=list(MODELS.keys())[:3],
        help="Select 2-4 models",
    )

    st.divider()
    st.markdown("**🎛️ Parameters**")
    temperature = st.slider("Temperature", 0.0, 1.0, 0.7, 0.05)
    max_tokens = st.slider("Max Tokens", 128, 4096, 1024, 128)

    st.divider()
    st.markdown("**🎭 System Prompt**")
    preset = st.selectbox("Preset Role", list(SYSTEM_PRESETS.keys()))
    system_prompt = st.text_area(
        "Edit System Prompt",
        value=SYSTEM_PRESETS[preset],
        height=120,
    )

    st.divider()
    st.markdown("**📊 Session Stats**")
    if "total_queries" not in st.session_state:
        st.session_state.total_queries = 0
        st.session_state.total_cost = 0.0
        st.session_state.history = []

    col1, col2 = st.columns(2)
    col1.metric("Queries", st.session_state.total_queries)
    col2.metric("Total Cost", f"${st.session_state.total_cost:.4f}")

    if st.button("🗑️ Clear History"):
        st.session_state.history = []
        st.session_state.total_queries = 0
        st.session_state.total_cost = 0.0
        st.rerun()

# ── Main UI ───────────────────────────────────────────────────────────────────
st.markdown('<div class="title-hero">⚡ LLM Router Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle"># Compare · Analyze · Route · Optimize</div>', unsafe_allow_html=True)

if not api_key:
    st.warning("👈 Enter your **Groq API Key** in the sidebar to get started. Get one free at [console.groq.com](https://console.groq.com)")
    st.stop()

if len(selected_models) < 1:
    st.warning("Please select at least one model in the sidebar.")
    st.stop()

# Prompt input
prompt = st.text_area(
    "💬 Enter your prompt",
    placeholder="Ask anything... compare how different models respond to the same question.",
    height=120,
    label_visibility="visible",
)

col_btn1, col_btn2, col_btn3 = st.columns([2, 1, 1])
with col_btn1:
    run_btn = st.button("🚀 RUN COMPARISON", use_container_width=True)
with col_btn2:
    st.markdown(f"<small style='color:#64748b'>Models: {len(selected_models)} selected</small>", unsafe_allow_html=True)
with col_btn3:
    st.markdown(f"<small style='color:#64748b'>Temp: {temperature} | Max: {max_tokens}</small>", unsafe_allow_html=True)

# ── Run comparison ─────────────────────────────────────────────────────────────
if run_btn and prompt.strip():
    client = Groq(api_key=api_key)
    results = {}

    progress = st.progress(0, text="Querying models...")
    cols = st.columns(len(selected_models))

    placeholders = {}
    for i, model_name in enumerate(selected_models):
        with cols[i]:
            color = MODELS[model_name]["color"]
            emoji = MODELS[model_name]["emoji"]
            st.markdown(
                f'<div class="model-header" style="background:{color}22;color:{color};border:1px solid {color}44">'
                f'{emoji} {model_name}</div>',
                unsafe_allow_html=True,
            )
            placeholders[model_name] = {
                "spinner": st.empty(),
                "response": st.empty(),
                "metrics": st.empty(),
            }
            placeholders[model_name]["spinner"].info("⏳ Querying...")

    # Query all models
    for idx, model_name in enumerate(selected_models):
        result = query_groq(client, model_name, system_prompt, prompt, temperature, max_tokens)
        results[model_name] = result
        progress.progress((idx + 1) / len(selected_models), text=f"✓ {model_name} done")

    progress.empty()

    # Find best performers
    successful = {k: v for k, v in results.items() if v["success"]}
    if successful:
        fastest = min(successful, key=lambda k: successful[k]["latency_ms"])
        cheapest = min(successful, key=lambda k: successful[k]["cost_usd"])
        most_detailed = max(successful, key=lambda k: successful[k]["output_tokens"])

    # Display results
    for model_name in selected_models:
        result = results[model_name]
        color = MODELS[model_name]["color"]

        badges = []
        if successful and model_name == fastest: badges.append("⚡ FASTEST")
        if successful and model_name == cheapest: badges.append("💰 CHEAPEST")
        if successful and model_name == most_detailed: badges.append("📝 MOST DETAILED")

        badge_html = " ".join([f'<span class="winner-badge">{b}</span>' for b in badges])

        placeholders[model_name]["spinner"].empty()
        placeholders[model_name]["response"].markdown(
            f'{badge_html}<div class="response-box">{result["content"]}</div>',
            unsafe_allow_html=True,
        )

        if result["success"]:
            placeholders[model_name]["metrics"].markdown(
                f"""
                <div class="metric-card">
                  <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.5rem;">
                    <div><small style="color:#64748b">LATENCY</small><br>
                      <span class="metric-value" style="color:{color}">{result['latency_ms']:.0f}</span>
                      <small style="color:#64748b">ms</small></div>
                    <div><small style="color:#64748b">COST</small><br>
                      <span class="metric-value" style="color:{color}">${result['cost_usd']:.5f}</span></div>
                    <div><small style="color:#64748b">INPUT TOKENS</small><br>
                      <span style="font-family:'JetBrains Mono'">{result['input_tokens']:,}</span></div>
                    <div><small style="color:#64748b">OUTPUT TOKENS</small><br>
                      <span style="font-family:'JetBrains Mono'">{result['output_tokens']:,}</span></div>
                    <div><small style="color:#64748b">TOTAL TOKENS</small><br>
                      <span style="font-family:'JetBrains Mono'">{result['total_tokens']:,}</span></div>
                    <div><small style="color:#64748b">SPEED</small><br>
                      <span style="font-family:'JetBrains Mono'">{result['tokens_per_sec']:.1f} tok/s</span></div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Update session stats
    st.session_state.total_queries += 1
    session_cost = sum(r["cost_usd"] for r in results.values() if r["success"])
    st.session_state.total_cost += session_cost
    st.session_state.history.append({
        "prompt": prompt[:80] + "..." if len(prompt) > 80 else prompt,
        "models": list(results.keys()),
        "results": results,
        "cost": session_cost,
    })

    # Summary table
    st.divider()
    st.markdown("### 📊 Comparison Summary")
    import pandas as pd
    summary_data = []
    for model_name, result in results.items():
        if result["success"]:
            summary_data.append({
                "Model": f"{MODELS[model_name]['emoji']} {model_name}",
                "Latency (ms)": f"{result['latency_ms']:.0f}",
                "Input Tokens": result["input_tokens"],
                "Output Tokens": result["output_tokens"],
                "Total Tokens": result["total_tokens"],
                "Speed (tok/s)": f"{result['tokens_per_sec']:.1f}",
                "Cost (USD)": f"${result['cost_usd']:.5f}",
            })

    if summary_data:
        df = pd.DataFrame(summary_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Chart
        import plotly.graph_objects as go
        fig = go.Figure()

        model_names = [d["Model"] for d in summary_data]
        latencies = [float(d["Latency (ms)"]) for d in summary_data]
        colors = [MODELS[m]["color"] for m in selected_models if results[m]["success"]]

        fig.add_trace(go.Bar(
            name="Latency (ms)", x=model_names, y=latencies,
            marker_color=colors, opacity=0.85,
        ))
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0a0a0f",
            plot_bgcolor="#12121a",
            font=dict(family="JetBrains Mono", color="#e2e8f0"),
            height=300,
            margin=dict(t=30, b=30),
            title="Response Latency Comparison",
        )
        st.plotly_chart(fig, use_container_width=True)

elif run_btn:
    st.warning("⚠️ Please enter a prompt first.")

# ── History ───────────────────────────────────────────────────────────────────
if st.session_state.history:
    st.divider()
    st.markdown("### 🕒 Query History")
    for i, h in enumerate(reversed(st.session_state.history[-5:])):
        with st.expander(f"#{st.session_state.total_queries - i}  —  {h['prompt']}  |  Cost: ${h['cost']:.5f}"):
            for model_name, result in h["results"].items():
                if result["success"]:
                    st.markdown(f"**{MODELS[model_name]['emoji']} {model_name}** — {result['latency_ms']:.0f}ms | {result['total_tokens']} tokens")
                    st.markdown(f"```\n{result['content'][:300]}{'...' if len(result['content']) > 300 else ''}\n```")
