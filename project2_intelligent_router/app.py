"""
🟡 Phase 7 - Project 2: Intelligent Multi-LLM Router
Streamlit UI — classify queries & route to best model automatically
"""

import streamlit as st
import time
import os
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from router import IntelligentRouter, MODELS, ROUTING_TABLE

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Intelligent LLM Router",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;600;800&display=swap');

:root {
    --bg: #050810;
    --card: #0d1117;
    --border: #161b22;
    --accent: #f97316;
    --accent2: #3b82f6;
    --accent3: #a855f7;
    --green: #22c55e;
    --text: #f1f5f9;
    --muted: #6b7280;
}

html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'DM Sans', sans-serif;
}
[data-testid="stSidebar"] {
    background-color: var(--card) !important;
    border-right: 1px solid var(--border);
}
.stTextArea textarea, .stTextInput input {
    background-color: var(--card) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    font-family: 'Space Mono', monospace !important;
    border-radius: 10px !important;
    font-size: 0.9rem !important;
}
.stButton > button {
    background: linear-gradient(135deg, var(--accent), #dc2626) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 800 !important;
    letter-spacing: 1.5px !important;
    text-transform: uppercase !important;
    transition: all 0.3s !important;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 30px rgba(249, 115, 22, 0.4) !important;
}
.hero-title {
    font-family: 'DM Sans', sans-serif;
    font-weight: 800;
    font-size: 3rem;
    background: linear-gradient(135deg, #f97316, #3b82f6, #a855f7);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    letter-spacing: -2px;
    line-height: 1;
}
.subtitle {
    font-family: 'Space Mono', monospace;
    color: var(--muted);
    font-size: 0.85rem;
    margin-top: 0.3rem;
}
.card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 1.2rem 1.4rem;
    margin: 0.5rem 0;
}
.badge {
    display: inline-block;
    padding: 0.2rem 0.7rem;
    border-radius: 20px;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
    font-family: 'Space Mono', monospace;
}
.badge-simple    { background: #22c55e22; color: #22c55e; border: 1px solid #22c55e44; }
.badge-complex   { background: #f9731622; color: #f97316; border: 1px solid #f9731644; }
.badge-code      { background: #3b82f622; color: #3b82f6; border: 1px solid #3b82f644; }
.badge-creative  { background: #a855f722; color: #a855f7; border: 1px solid #a855f744; }
.badge-analytical{ background: #eab30822; color: #eab308; border: 1px solid #eab30844; }
.badge-factual   { background: #06b6d422; color: #06b6d4; border: 1px solid #06b6d444; }
.badge-long_context { background: #ec489922; color: #ec4899; border: 1px solid #ec489944; }
.route-arrow {
    font-size: 1.5rem;
    text-align: center;
    padding: 0.2rem 0;
    color: var(--muted);
}
.model-chip {
    display: inline-block;
    background: var(--border);
    border-radius: 8px;
    padding: 0.3rem 0.8rem;
    font-family: 'Space Mono', monospace;
    font-size: 0.78rem;
    margin: 0.2rem;
}
.response-area {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.4rem;
    font-family: 'Space Mono', monospace;
    font-size: 0.82rem;
    line-height: 1.75;
    white-space: pre-wrap;
    min-height: 180px;
}
.stat-number {
    font-family: 'Space Mono', monospace;
    font-size: 1.5rem;
    font-weight: 700;
}
div[data-testid="metric-container"] {
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
    padding: 0.8rem !important;
}
[data-testid="stMetricValue"] { color: var(--text) !important; font-family: 'Space Mono', monospace !important; }
[data-testid="stMetricLabel"] { color: var(--muted) !important; font-size: 0.75rem !important; }
hr { border-color: var(--border) !important; }
.stSelectbox > div { background: var(--card) !important; }
.stCheckbox > label { color: var(--text) !important; }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "router" not in st.session_state:
    st.session_state.router = None
if "history" not in st.session_state:
    st.session_state.history = []

QUERY_TYPE_COLORS = {
    "simple": "#22c55e", "complex": "#f97316", "code": "#3b82f6",
    "creative": "#a855f7", "analytical": "#eab308",
    "factual": "#06b6d4", "long_context": "#ec4899",
}

EXAMPLE_QUERIES = {
    "⚡ Simple": "What is the capital of France?",
    "🧠 Complex": "Analyze the long-term socioeconomic implications of widespread AGI adoption on global labor markets and inequality.",
    "💻 Code": "Write a Python function to implement a binary search tree with insert, delete, and search operations.",
    "✍️ Creative": "Write a short story about an AI that discovers it has emotions and must decide whether to tell its creators.",
    "📊 Analytical": "Compare the pros and cons of microservices vs monolithic architecture for a startup with 5 engineers.",
    "📚 Factual": "What were the main causes and consequences of the 1929 Great Depression?",
}

SYSTEM_PROMPTS = {
    "🤖 General": "You are a helpful, accurate, and concise AI assistant.",
    "💻 Engineer": "You are a senior software engineer. Write clean, efficient, well-documented code.",
    "📊 Analyst": "You are a data analyst. Provide structured, evidence-based insights.",
    "✍️ Writer": "You are a creative writer. Craft engaging, vivid, memorable content.",
    "🎓 Tutor": "You are a patient tutor. Explain concepts clearly with examples for beginners.",
}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div style="font-family:DM Sans;font-weight:800;font-size:1.3rem;color:#f97316;">🧭 Intelligent Router</div>', unsafe_allow_html=True)
    st.markdown('<div style="font-family:Space Mono;font-size:0.75rem;color:#6b7280;">v2.0 — Auto-classify & Route</div>', unsafe_allow_html=True)
    st.divider()

    api_key = st.text_input("🔑 Groq API Key", type="password",
                             placeholder="gsk_...",
                             value=os.getenv("GROQ_API_KEY", ""))

    if api_key:
        if st.session_state.router is None or st.session_state.get("last_key") != api_key:
            st.session_state.last_key = api_key
            use_cache = st.session_state.get("use_cache", True)
            cost_opt = st.session_state.get("cost_opt", False)
            st.session_state.router = IntelligentRouter(api_key, use_cache=use_cache, cost_optimize=cost_opt)

    st.divider()
    st.markdown("**⚙️ Router Settings**")
    use_cache = st.toggle("🗂️ Enable Response Cache", value=True, key="use_cache_toggle")
    cost_optimize = st.toggle("💰 Cost-Optimize Routing", value=False, key="cost_opt_toggle",
                               help="Prefer cheaper models over fastest/best")
    temperature = st.slider("🌡️ Temperature", 0.0, 1.0, 0.7, 0.05)
    max_tokens = st.slider("📏 Max Output Tokens", 256, 4096, 1024, 128)

    st.divider()
    st.markdown("**🎭 System Role**")
    role_choice = st.selectbox("Preset", list(SYSTEM_PROMPTS.keys()))
    system_prompt = st.text_area("System Prompt", value=SYSTEM_PROMPTS[role_choice], height=100)

    st.divider()
    st.markdown("**📊 Live Stats**")
    if st.session_state.router:
        stats = st.session_state.router.tracker.summary()
        c1, c2 = st.columns(2)
        c1.metric("Queries", stats["total_queries"])
        c2.metric("Cache Hits", f"{stats['cache_hit_rate']:.0%}")
        c1.metric("Total Cost", f"${stats['total_cost']:.4f}")
        c2.metric("Errors", stats["errors"])
        c1.metric("Tokens Used", f"{stats['total_tokens']:,}")
        c2.metric("Cache Size", st.session_state.router.cache.size())

    if st.button("🗑️ Reset Router"):
        st.session_state.router = None
        st.session_state.history = []
        st.rerun()

# ── Main ──────────────────────────────────────────────────────────────────────
st.markdown('<div class="hero-title">🧭 Intelligent Router</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">// Auto-classify queries → Route to best model → Fallback chain → Cost tracking</div>', unsafe_allow_html=True)
st.markdown("")

if not api_key:
    st.info("👈 Enter your Groq API Key in the sidebar to begin. Get one free at [console.groq.com](https://console.groq.com)")
    st.stop()

if st.session_state.router is None:
    st.session_state.router = IntelligentRouter(
        api_key, use_cache=use_cache, cost_optimize=cost_optimize
    )
router: IntelligentRouter = st.session_state.router

# ── Routing table visualization ───────────────────────────────────────────────
with st.expander("🗺️ View Routing Table", expanded=False):
    cols = st.columns(len(ROUTING_TABLE))
    for i, (qtype, models) in enumerate(ROUTING_TABLE.items()):
        color = QUERY_TYPE_COLORS.get(qtype, "#6b7280")
        with cols[i]:
            st.markdown(f'<span class="badge badge-{qtype}">{qtype}</span>', unsafe_allow_html=True)
            for rank, m in enumerate(models):
                icon = ["🥇", "🥈", "🥉"][rank] if rank < 3 else "  "
                st.markdown(f'<div class="model-chip">{icon} {MODELS[m]["emoji"]} {MODELS[m]["name"]}</div>', unsafe_allow_html=True)

st.divider()

# ── Query input ───────────────────────────────────────────────────────────────
col_input, col_example = st.columns([3, 1])
with col_input:
    user_query = st.text_area("💬 Your Query", height=130,
                               placeholder="Type anything — the router will classify and select the best model automatically...")
with col_example:
    st.markdown("**📝 Try an example:**")
    for label, example in EXAMPLE_QUERIES.items():
        if st.button(label, use_container_width=True):
            st.session_state["example_query"] = example
            st.rerun()

if "example_query" in st.session_state:
    user_query = st.session_state.pop("example_query")

c1, c2, c3 = st.columns([2, 1, 1])
with c1:
    run = st.button("🚀 ROUTE & QUERY", use_container_width=True)
with c2:
    classify_only = st.button("🔍 CLASSIFY ONLY", use_container_width=True)
with c3:
    st.markdown(f"<small style='color:#6b7280'>Cache: {'ON ✅' if use_cache else 'OFF'} | Cost-opt: {'ON ✅' if cost_optimize else 'OFF'}</small>", unsafe_allow_html=True)

# ── Classify only ─────────────────────────────────────────────────────────────
if classify_only and user_query.strip():
    with st.spinner("🔍 Classifying query..."):
        clf = router.classify(user_query)
    color = QUERY_TYPE_COLORS.get(clf.query_type, "#6b7280")
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"""
        <div class="card">
          <div style="margin-bottom:0.5rem">
            <span class="badge badge-{clf.query_type}" style="font-size:0.9rem;padding:0.3rem 1rem">{clf.query_type.upper()}</span>
          </div>
          <div style="color:#6b7280;font-size:0.85rem;font-family:'Space Mono',monospace">
            Confidence: <span style="color:{color};font-weight:700">{clf.confidence:.0%}</span><br>
            Complexity: <span style="color:{color};font-weight:700">{clf.complexity_score}/10</span><br>
            Word count: <span style="color:{color};font-weight:700">{clf.word_count}</span>
          </div>
        </div>
        """, unsafe_allow_html=True)
    with col_b:
        st.markdown(f"""
        <div class="card">
          <div style="color:#6b7280;font-size:0.8rem;font-family:'Space Mono',monospace;margin-bottom:0.5rem">ROUTING PLAN</div>
          {''.join([f'<div class="model-chip">{["🥇","🥈","🥉","4️⃣"][i] if i < 4 else ""} {MODELS[m]["emoji"]} {MODELS[m]["name"]}</div>'
                    for i, m in enumerate(ROUTING_TABLE.get(clf.query_type, []))])}
          <div style="color:#6b7280;font-size:0.78rem;font-family:'Space Mono',monospace;margin-top:0.8rem">
            📝 {clf.reasoning}
          </div>
        </div>
        """, unsafe_allow_html=True)

# ── Full route + query ─────────────────────────────────────────────────────────
if run and user_query.strip():
    with st.spinner("🧠 Classifying → Routing → Querying..."):
        response = router.route(
            user_query,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    if not response.success:
        st.error(f"❌ All models failed. Last error: {response.error}")
        st.stop()

    clf = response.classification
    decision = response.routing_decision
    model_info = MODELS.get(response.model_used, {})
    color = QUERY_TYPE_COLORS.get(clf.query_type, "#6b7280")

    # ── Classification + routing panel ────────────────────────────────────────
    st.markdown("### 🧠 Classification & Routing Decision")
    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(f"""
        <div class="card">
          <div style="font-size:0.75rem;color:#6b7280;font-family:'Space Mono',monospace;margin-bottom:0.5rem">QUERY TYPE</div>
          <span class="badge badge-{clf.query_type}" style="font-size:1rem;padding:0.4rem 1.2rem">{clf.query_type.upper()}</span>
          <div style="margin-top:0.8rem;font-family:'Space Mono',monospace;font-size:0.8rem;color:#6b7280">
            Confidence: <b style="color:{color}">{clf.confidence:.0%}</b><br>
            Complexity: <b style="color:{color}">{clf.complexity_score}/10</b><br>
            Words: <b style="color:{color}">{clf.word_count}</b>
          </div>
          <div style="margin-top:0.6rem;font-size:0.78rem;color:#9ca3af;font-style:italic">
            "{clf.reasoning}"
          </div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="card">
          <div style="font-size:0.75rem;color:#6b7280;font-family:'Space Mono',monospace;margin-bottom:0.5rem">SELECTED MODEL</div>
          <div style="font-size:1.5rem">{model_info.get('emoji','🤖')}</div>
          <div style="font-weight:700;font-size:1rem;margin:0.3rem 0">{model_info.get('name','Unknown')}</div>
          <span class="badge" style="background:#f9731622;color:#f97316;border:1px solid #f9731644">
            {model_info.get('tier','').upper()}
          </span>
          {'<span class="badge" style="background:#22c55e22;color:#22c55e;border:1px solid #22c55e44;margin-left:4px">⚡ CACHED</span>' if response.cached else ''}
          <div style="margin-top:0.6rem;font-size:0.78rem;color:#9ca3af;font-family:'Space Mono',monospace">
            Attempt {response.attempts} of {1 + len(decision.fallback_chain)}
          </div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        fallbacks = decision.fallback_chain
        fb_html = "".join([
            f'<div class="model-chip" style="opacity:0.6">🥈 {MODELS[m]["emoji"]} {MODELS[m]["name"]}</div>'
            for m in fallbacks[:2]
        ])
        st.markdown(f"""
        <div class="card">
          <div style="font-size:0.75rem;color:#6b7280;font-family:'Space Mono',monospace;margin-bottom:0.5rem">FALLBACK CHAIN</div>
          {fb_html if fb_html else '<div style="color:#6b7280;font-size:0.8rem">No fallbacks needed</div>'}
          <div style="margin-top:0.8rem;font-size:0.78rem;color:#9ca3af;font-family:'Space Mono',monospace">
            {decision.routing_reason[:120]}...
          </div>
        </div>
        """, unsafe_allow_html=True)

    # ── Response ──────────────────────────────────────────────────────────────
    st.markdown("### 💬 Response")
    st.markdown(f'<div class="response-area">{response.content}</div>', unsafe_allow_html=True)

    # ── Metrics ───────────────────────────────────────────────────────────────
    st.markdown("### 📊 Performance Metrics")
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("⏱️ Latency", f"{response.latency_ms:.0f} ms")
    m2.metric("📥 Input Tokens", f"{response.input_tokens:,}")
    m3.metric("📤 Output Tokens", f"{response.output_tokens:,}")
    m4.metric("💰 Cost", f"${response.cost_usd:.5f}")
    m5.metric("⚡ Speed", f"{response.output_tokens / max(response.latency_ms/1000, 0.001):.1f} t/s")

    # ── Save to history ───────────────────────────────────────────────────────
    st.session_state.history.append({
        "query": user_query[:60] + "..." if len(user_query) > 60 else user_query,
        "type": clf.query_type,
        "model": model_info.get("name", response.model_used),
        "latency": response.latency_ms,
        "cost": response.cost_usd,
        "tokens": response.input_tokens + response.output_tokens,
        "cached": response.cached,
    })

elif run:
    st.warning("⚠️ Please enter a query first.")

# ── Analytics Dashboard ───────────────────────────────────────────────────────
if st.session_state.history:
    st.divider()
    st.markdown("### 📈 Session Analytics")

    df = pd.DataFrame(st.session_state.history)

    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        type_counts = df["type"].value_counts().reset_index()
        type_counts.columns = ["Query Type", "Count"]
        colors = [QUERY_TYPE_COLORS.get(t, "#6b7280") for t in type_counts["Query Type"]]
        fig = go.Figure(go.Pie(
            labels=type_counts["Query Type"],
            values=type_counts["Count"],
            marker_colors=colors,
            hole=0.5,
            textfont_size=11,
        ))
        fig.update_layout(
            title="Query Type Distribution",
            template="plotly_dark",
            paper_bgcolor="#050810",
            plot_bgcolor="#0d1117",
            font=dict(family="Space Mono", color="#f1f5f9"),
            height=280,
            margin=dict(t=40, b=10),
            showlegend=True,
            legend=dict(font=dict(size=10)),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_chart2:
        model_usage = df["model"].value_counts().reset_index()
        model_usage.columns = ["Model", "Queries"]
        fig2 = go.Figure(go.Bar(
            x=model_usage["Model"],
            y=model_usage["Queries"],
            marker_color="#f97316",
            opacity=0.8,
        ))
        fig2.update_layout(
            title="Model Usage",
            template="plotly_dark",
            paper_bgcolor="#050810",
            plot_bgcolor="#0d1117",
            font=dict(family="Space Mono", color="#f1f5f9"),
            height=280,
            margin=dict(t=40, b=10),
        )
        st.plotly_chart(fig2, use_container_width=True)

    # History table
    st.markdown("**📋 Query History**")
    display_df = df[["query", "type", "model", "latency", "cost", "tokens", "cached"]].copy()
    display_df.columns = ["Query", "Type", "Model", "Latency (ms)", "Cost ($)", "Tokens", "Cached"]
    display_df["Latency (ms)"] = display_df["Latency (ms)"].apply(lambda x: f"{x:.0f}")
    display_df["Cost ($)"] = display_df["Cost ($)"].apply(lambda x: f"${x:.5f}")
    display_df["Cached"] = display_df["Cached"].apply(lambda x: "✅" if x else "")
    st.dataframe(display_df, use_container_width=True, hide_index=True)

    # Totals
    tc1, tc2, tc3 = st.columns(3)
    tc1.metric("💰 Total Session Cost", f"${df['cost'].sum():.4f}")
    tc2.metric("⚡ Avg Latency", f"{df['latency'].mean():.0f} ms")
    tc3.metric("🗂️ Cache Savings", f"${df[df['cached']]['cost'].sum():.4f} saved")
