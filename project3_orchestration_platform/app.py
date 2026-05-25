"""
🔴 Phase 7 - Project 3: Production Multi-LLM Orchestration Platform
Streamlit UI — Full gateway with auth, routing, A/B testing, observability
"""

import streamlit as st
import os
import time
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
from orchestrator import OrchestrationGateway, MODELS

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LLM Orchestration Platform",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600;700&family=Manrope:wght@300;500;700;800&display=swap');

:root {
    --bg: #03050a;
    --surface: #080d14;
    --card: #0c1220;
    --border: #151f2e;
    --accent: #00d4ff;
    --accent2: #7c3aed;
    --green: #00ff88;
    --red: #ff4444;
    --orange: #ff8c00;
    --yellow: #ffd700;
    --text: #e8f4f8;
    --muted: #4a6070;
}

html, body, [data-testid="stAppViewContainer"] {
    background-color: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'Manrope', sans-serif;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #080d14 0%, #03050a 100%) !important;
    border-right: 1px solid var(--border) !important;
}
.stTabs [data-baseweb="tab-list"] {
    background: var(--surface) !important;
    border-radius: 10px !important;
    padding: 4px !important;
    gap: 4px !important;
    border: 1px solid var(--border) !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: var(--muted) !important;
    border-radius: 8px !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.5px !important;
    padding: 0.5rem 1rem !important;
}
.stTabs [aria-selected="true"] {
    background: var(--card) !important;
    color: var(--accent) !important;
    border: 1px solid var(--border) !important;
}
.stTextArea textarea, .stTextInput input {
    background-color: var(--card) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
    font-family: 'IBM Plex Mono', monospace !important;
    border-radius: 8px !important;
}
.stButton > button {
    background: linear-gradient(135deg, var(--accent), var(--accent2)) !important;
    color: #050a12 !important;
    font-weight: 800 !important;
    font-family: 'IBM Plex Mono', monospace !important;
    letter-spacing: 1px !important;
    border: none !important;
    border-radius: 8px !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    box-shadow: 0 0 20px rgba(0, 212, 255, 0.35) !important;
    transform: translateY(-1px) !important;
}
.kpi-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1rem 1.2rem;
    position: relative;
    overflow: hidden;
}
.kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, var(--accent), var(--accent2));
}
.kpi-value {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.8rem;
    font-weight: 700;
    color: var(--accent);
    line-height: 1.1;
}
.kpi-label {
    font-size: 0.72rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 1.5px;
    font-family: 'IBM Plex Mono', monospace;
    margin-top: 0.2rem;
}
.kpi-delta {
    font-size: 0.78rem;
    font-family: 'IBM Plex Mono', monospace;
    margin-top: 0.3rem;
}
.section-title {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 3px;
    margin-bottom: 0.8rem;
    border-left: 2px solid var(--accent);
    padding-left: 0.6rem;
}
.platform-title {
    font-family: 'Manrope', sans-serif;
    font-size: 2.5rem;
    font-weight: 800;
    color: var(--text);
    letter-spacing: -1.5px;
    line-height: 1;
}
.platform-title span {
    background: linear-gradient(90deg, var(--accent), var(--green));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.status-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    margin-right: 6px;
    animation: pulse 2s infinite;
}
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.4; }
}
.status-green { background: var(--green); box-shadow: 0 0 6px var(--green); }
.status-red { background: var(--red); box-shadow: 0 0 6px var(--red); }
.user-badge {
    display: inline-block;
    padding: 0.2rem 0.7rem;
    border-radius: 20px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
}
.tier-free { background: #4a607022; color: #4a6070; border: 1px solid #4a607044; }
.tier-pro { background: #00d4ff22; color: #00d4ff; border: 1px solid #00d4ff44; }
.tier-enterprise { background: #ffd70022; color: #ffd700; border: 1px solid #ffd70044; }
.response-panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent);
    border-radius: 0 10px 10px 0;
    padding: 1.2rem;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.82rem;
    line-height: 1.8;
    white-space: pre-wrap;
    min-height: 150px;
}
.meta-row {
    display: flex;
    gap: 1rem;
    flex-wrap: wrap;
    margin-top: 0.6rem;
}
.meta-chip {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 0.25rem 0.6rem;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.72rem;
    color: var(--muted);
}
.meta-chip b { color: var(--accent); }
div[data-testid="metric-container"] {
    background: var(--card) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
}
[data-testid="stMetricValue"] { font-family: 'IBM Plex Mono', monospace !important; color: var(--text) !important; }
[data-testid="stMetricLabel"] { color: var(--muted) !important; font-size: 0.7rem !important; letter-spacing: 1px !important; }
hr { border-color: var(--border) !important; }
.stSelectbox > div { background: var(--card) !important; }
.stSlider > div { color: var(--text) !important; }
.log-row {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.6rem 1rem;
    margin: 0.3rem 0;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.75rem;
}
.ab-panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.2rem;
}
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "gateway" not in st.session_state:
    st.session_state.gateway = None
if "current_user" not in st.session_state:
    st.session_state.current_user = "u_pro"

QUERY_COLORS = {
    "simple": "#22c55e", "complex": "#f97316", "code": "#3b82f6",
    "creative": "#a855f7", "analytical": "#eab308",
    "factual": "#06b6d4", "long_context": "#ec4899",
}
TIER_ICONS = {"free": "🆓", "pro": "⭐", "enterprise": "🏆"}

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="font-family:'IBM Plex Mono',monospace;font-weight:700;font-size:1.1rem;color:#00d4ff;letter-spacing:1px">
        🏭 ORCHESTRATION<br>PLATFORM
    </div>
    <div style="font-family:'IBM Plex Mono',monospace;font-size:0.65rem;color:#4a6070;margin-top:0.2rem">
        v3.0.0 — PRODUCTION GRADE
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    api_key = st.text_input("🔑 Groq API Key", type="password",
                             placeholder="gsk_...",
                             value=os.getenv("GROQ_API_KEY", ""))

    if api_key and (st.session_state.gateway is None or st.session_state.get("_key") != api_key):
        st.session_state._key = api_key
        st.session_state.gateway = OrchestrationGateway(api_key)

    st.divider()

    if st.session_state.gateway:
        gw: OrchestrationGateway = st.session_state.gateway

        st.markdown('<div class="section-title">Active User</div>', unsafe_allow_html=True)
        users = {uid: u for uid, u in gw.store.users.items()}
        user_options = {f"{TIER_ICONS[u.tier]} {u.username} ({u.tier})": uid for uid, u in users.items()}
        selected_label = st.selectbox("Switch User", list(user_options.keys()))
        st.session_state.current_user = user_options[selected_label]

        curr_user = users[st.session_state.current_user]
        spent = gw.store.user_costs.get(curr_user.user_id, 0.0)
        remaining_budget = gw.budget.remaining(curr_user)
        remaining_rpm = gw.rate_limiter.remaining(curr_user)

        st.markdown(f"""
        <div style="background:#0c1220;border:1px solid #151f2e;border-radius:10px;padding:0.8rem;margin:0.5rem 0;font-family:'IBM Plex Mono',monospace;font-size:0.75rem">
          <span class="user-badge tier-{curr_user.tier}">{curr_user.tier}</span>
          <div style="margin-top:0.6rem;color:#4a6070">
            Budget: <span style="color:#00d4ff">${spent:.4f}</span> / ${curr_user.monthly_budget:.2f}<br>
            Rate limit: <span style="color:#00d4ff">{remaining_rpm}</span>/{curr_user.rate_limit_rpm} rpm left<br>
            Cache: {'✅' if curr_user.feature_flags.get("cache") else '❌'} |
            Priority: {'✅' if curr_user.feature_flags.get("priority_routing") else '❌'}
          </div>
        </div>
        """, unsafe_allow_html=True)

        st.divider()
        st.markdown('<div class="section-title">Request Settings</div>', unsafe_allow_html=True)
        temperature = st.slider("🌡️ Temperature", 0.0, 1.0, 0.7, 0.05)
        max_tokens = st.slider("📏 Max Tokens", 128, 4096, 1024, 128)
        feature_tag = st.selectbox("🏷️ Feature Tag", ["default", "chat", "search", "summarize", "code", "analyze"])
        force_model = st.selectbox("🔒 Force Model (optional)",
                                   ["auto"] + list(MODELS.keys()),
                                   format_func=lambda x: x if x == "auto" else f"{MODELS[x]['emoji']} {MODELS[x]['name']}")

        st.divider()
        if st.button("♻️ Reset Platform"):
            st.session_state.gateway = None
            st.rerun()

# ── Main ──────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="platform-title">
  <span>LLM Orchestration</span> Platform
</div>
<div style="font-family:'IBM Plex Mono',monospace;color:#4a6070;font-size:0.75rem;margin-top:0.3rem;margin-bottom:1rem">
  <span class="status-dot status-green"></span>ALL SYSTEMS OPERATIONAL
  &nbsp;|&nbsp; AUTH · ROUTING · CACHING · A/B TESTING · OBSERVABILITY
</div>
""", unsafe_allow_html=True)

if not api_key:
    st.info("👈 Enter your Groq API Key to initialize the platform gateway.")
    st.stop()

gw: OrchestrationGateway = st.session_state.gateway

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_gateway, tab_users, tab_prompts, tab_ab, tab_obs = st.tabs([
    "🚀 Gateway", "👥 Users", "📝 Prompts", "🧪 A/B Tests", "📊 Observability"
])

# ════════════════════════════════════════════════════════════════════════════════
# TAB 1 — GATEWAY
# ════════════════════════════════════════════════════════════════════════════════
with tab_gateway:
    curr_user = gw.store.users[st.session_state.current_user]
    tier_color = {"free": "#4a6070", "pro": "#00d4ff", "enterprise": "#ffd700"}[curr_user.tier]

    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:1rem;margin-bottom:1rem">
      <span class="user-badge tier-{curr_user.tier}" style="font-size:0.85rem;padding:0.3rem 1rem">
        {TIER_ICONS[curr_user.tier]} {curr_user.username}
      </span>
      <span style="font-family:'IBM Plex Mono',monospace;font-size:0.75rem;color:#4a6070">
        {curr_user.user_id} · {curr_user.rate_limit_rpm} rpm · ${curr_user.monthly_budget:.2f} budget
      </span>
    </div>
    """, unsafe_allow_html=True)

    example_prompts = [
        "What is the capital of Japan?",
        "Write a Python quicksort implementation with time complexity analysis",
        "Analyze pros and cons of microservices vs monolithic architecture",
        "Write a haiku about machine learning",
        "Explain quantum entanglement to a 10-year-old",
    ]
    col_q, col_ex = st.columns([3, 1])
    with col_q:
        user_query = st.text_area("💬 Query", height=120,
                                   placeholder="Enter your query — the gateway handles everything automatically...")
    with col_ex:
        st.markdown("**Try examples:**")
        for ex in example_prompts:
            if st.button(ex[:35] + "…", use_container_width=True, key=f"ex_{hash(ex)}"):
                st.session_state._example = ex
                st.rerun()

    if "_example" in st.session_state:
        user_query = st.session_state.pop("_example")

    c1, c2 = st.columns([3, 1])
    with c1:
        send_btn = st.button("⚡ SEND TO GATEWAY", use_container_width=True)
    with c2:
        st.markdown(f"<small style='color:#4a6070;font-family:IBM Plex Mono'>Budget left: ${gw.budget.remaining(curr_user):.4f}</small>", unsafe_allow_html=True)

    if send_btn and user_query.strip():
        fm = None if force_model == "auto" else force_model
        with st.spinner("🏭 Processing through gateway..."):
            result = gw.process(
                user_id=st.session_state.current_user,
                query=user_query,
                feature=feature_tag,
                temperature=temperature,
                max_tokens=max_tokens,
                force_model=fm,
            )

        if not result.get("success"):
            st.error(f"❌ Gateway Error: {result.get('error')}")
        else:
            model_info = MODELS.get(result["model_used"], {})
            qtype = result.get("query_type", "simple")
            qcolor = QUERY_COLORS.get(qtype, "#4a6070")

            # Metadata strip
            st.markdown(f"""
            <div class="meta-row">
              <div class="meta-chip">🆔 <b>{result['request_id']}</b></div>
              <div class="meta-chip">🔎 <b style="color:{qcolor}">{qtype}</b></div>
              <div class="meta-chip">🤖 <b>{model_info.get('emoji','')} {model_info.get('name', result['model_used'])}</b></div>
              <div class="meta-chip">📝 Prompt <b>{result['prompt_version']}</b></div>
              <div class="meta-chip">🧪 Variant <b>{result['ab_variant']}</b></div>
              <div class="meta-chip">{"⚡ CACHED" if result['cached'] else f"⏱️ <b>{result.get('latency_ms',0):.0f}ms</b>"}</div>
              <div class="meta-chip">💰 <b>${result.get('cost_usd',0):.5f}</b></div>
              <div class="meta-chip">🛡️ RPM left: <b>{result.get('rate_limit_remaining','?')}</b></div>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("#### 💬 Response")
            st.markdown(f'<div class="response-panel">{result.get("content","")}</div>', unsafe_allow_html=True)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("⏱️ Latency", f"{result.get('latency_ms', 0):.0f} ms")
            c2.metric("📥 Input", f"{result.get('input_tokens', 0):,} tok")
            c3.metric("📤 Output", f"{result.get('output_tokens', 0):,} tok")
            c4.metric("💰 Cost", f"${result.get('cost_usd', 0):.5f}")

    elif send_btn:
        st.warning("Enter a query first.")

# ════════════════════════════════════════════════════════════════════════════════
# TAB 2 — USERS
# ════════════════════════════════════════════════════════════════════════════════
with tab_users:
    st.markdown('<div class="section-title">User Management</div>', unsafe_allow_html=True)

    # Create new user
    with st.expander("➕ Create New User"):
        col_n, col_t, col_btn = st.columns([2, 1, 1])
        new_name = col_n.text_input("Username", placeholder="john_doe")
        new_tier = col_t.selectbox("Tier", ["free", "pro", "enterprise"])
        with col_btn:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Create User"):
                if new_name:
                    u = gw.auth.create_user(new_name, new_tier)
                    st.success(f"✅ Created user {u.username} ({u.tier}) — ID: {u.user_id}")
                    st.rerun()

    # Users table
    st.markdown("#### 👥 All Users")
    user_rows = []
    for uid, u in gw.store.users.items():
        spent = gw.store.user_costs.get(uid, 0.0)
        user_rows.append({
            "User ID": uid,
            "Username": u.username,
            "Tier": f"{TIER_ICONS[u.tier]} {u.tier}",
            "Budget Spent": f"${spent:.4f}",
            "Budget Total": f"${u.monthly_budget:.2f}",
            "Budget %": f"{spent/u.monthly_budget*100:.1f}%",
            "Rate Limit": f"{u.rate_limit_rpm} rpm",
            "Cache": "✅" if u.feature_flags.get("cache") else "❌",
            "Priority": "✅" if u.feature_flags.get("priority_routing") else "❌",
        })
    st.dataframe(pd.DataFrame(user_rows), use_container_width=True, hide_index=True)

    # Rate limit windows
    st.markdown("#### 🚦 Current Rate Limit Windows")
    rl_rows = []
    for uid, times in gw.store.rate_limit_windows.items():
        u = gw.store.users.get(uid)
        if u:
            recent = len([t for t in times if time.time() - t < 60])
            rl_rows.append({
                "User": u.username,
                "Requests (last 60s)": recent,
                "Limit": u.rate_limit_rpm,
                "Remaining": max(0, u.rate_limit_rpm - recent),
                "Status": "🟢 OK" if recent < u.rate_limit_rpm else "🔴 LIMITED",
            })
    if rl_rows:
        st.dataframe(pd.DataFrame(rl_rows), use_container_width=True, hide_index=True)
    else:
        st.info("No rate limit activity yet.")

# ════════════════════════════════════════════════════════════════════════════════
# TAB 3 — PROMPTS
# ════════════════════════════════════════════════════════════════════════════════
with tab_prompts:
    st.markdown('<div class="section-title">Prompt Version Manager</div>', unsafe_allow_html=True)

    col_left, col_right = st.columns([1, 1])

    with col_left:
        st.markdown("#### 📋 Active Versions")
        for vid, pv in gw.store.prompt_versions.items():
            with st.expander(f"**{pv.version_id}** — {pv.name}"):
                st.markdown(f"**Description:** {pv.description}")
                st.markdown(f"**Created:** {pv.created_at[:19]}")
                st.code(pv.system_prompt, language="text")
                if st.button(f"Set as Active", key=f"activate_{vid}"):
                    st.success(f"✅ {pv.name} is active")

    with col_right:
        st.markdown("#### ➕ Create New Version")
        pv_name = st.text_input("Version Name", placeholder="Expert Mode v2")
        pv_desc = st.text_input("Description", placeholder="Brief description")
        pv_prompt = st.text_area("System Prompt", height=150,
                                  placeholder="You are a...")
        if st.button("💾 Save Prompt Version"):
            if pv_name and pv_prompt:
                new_pv = gw.prompt_mgr.create(pv_name, pv_prompt, pv_desc)
                st.success(f"✅ Created version {new_pv.version_id}: {new_pv.name}")
                st.rerun()
            else:
                st.warning("Name and prompt required.")

# ════════════════════════════════════════════════════════════════════════════════
# TAB 4 — A/B TESTING
# ════════════════════════════════════════════════════════════════════════════════
with tab_ab:
    st.markdown('<div class="section-title">A/B Test Manager</div>', unsafe_allow_html=True)

    for test_id, ab in gw.store.ab_tests.items():
        pv_a = gw.store.prompt_versions.get(ab.variant_a)
        pv_b = gw.store.prompt_versions.get(ab.variant_b)
        res = ab.results

        st.markdown(f"""
        <div class="ab-panel">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem">
            <div>
              <span style="font-family:'IBM Plex Mono',monospace;font-weight:700;font-size:1rem;color:#00d4ff">{ab.name}</span>
              <span style="margin-left:0.8rem;font-family:'IBM Plex Mono',monospace;font-size:0.7rem;color:#4a6070">{test_id}</span>
            </div>
            <span class="user-badge {'tier-pro' if ab.active else 'tier-free'}"">{'🟢 ACTIVE' if ab.active else '⚫ PAUSED'}</span>
          </div>
        </div>
        """, unsafe_allow_html=True)

        col_a, col_sep, col_b = st.columns([5, 1, 5])
        with col_a:
            st.markdown(f"**Variant A** ({ab.split*100:.0f}% traffic) — `{ab.variant_a}`")
            if pv_a:
                st.markdown(f"📝 *{pv_a.name}*")
                st.code(pv_a.system_prompt[:120] + "...", language="text")
            st.metric("Requests A", res["a_count"])
            st.metric("Avg Latency A", f"{res['a_latency']:.0f} ms" if res["a_count"] else "N/A")
            st.metric("Total Cost A", f"${res['a_cost']:.5f}")

        with col_sep:
            st.markdown("<div style='text-align:center;font-size:2rem;margin-top:3rem;color:#4a6070'>VS</div>", unsafe_allow_html=True)

        with col_b:
            st.markdown(f"**Variant B** ({(1-ab.split)*100:.0f}% traffic) — `{ab.variant_b}`")
            if pv_b:
                st.markdown(f"📝 *{pv_b.name}*")
                st.code(pv_b.system_prompt[:120] + "...", language="text")
            st.metric("Requests B", res["b_count"])
            st.metric("Avg Latency B", f"{res['b_latency']:.0f} ms" if res["b_count"] else "N/A")
            st.metric("Total Cost B", f"${res['b_cost']:.5f}")

        if res["a_count"] + res["b_count"] > 0:
            total = res["a_count"] + res["b_count"]
            fig = go.Figure(go.Bar(
                x=["Variant A", "Variant B"],
                y=[res["a_count"], res["b_count"]],
                marker_color=["#00d4ff", "#7c3aed"],
                text=[f"{res['a_count']/total*100:.1f}%", f"{res['b_count']/total*100:.1f}%"],
                textposition="outside",
            ))
            fig.update_layout(
                template="plotly_dark", paper_bgcolor="#03050a", plot_bgcolor="#0c1220",
                height=220, margin=dict(t=20, b=20),
                font=dict(family="IBM Plex Mono", color="#e8f4f8"),
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True)

    st.divider()
    st.markdown("#### ➕ Create New A/B Test")
    versions = {v.version_id: v.name for v in gw.store.prompt_versions.values()}
    ca, cb, cc = st.columns(3)
    ab_name = ca.text_input("Test Name", placeholder="New Feature Test")
    variant_a = cb.selectbox("Variant A (prompt)", list(versions.keys()),
                              format_func=lambda x: f"{x}: {versions[x]}")
    variant_b = cc.selectbox("Variant B (prompt)", list(versions.keys()),
                              format_func=lambda x: f"{x}: {versions[x]}", index=min(1, len(versions)-1))
    split = st.slider("Traffic split (A%)", 10, 90, 50, 10)
    if st.button("🧪 Create A/B Test"):
        if ab_name:
            import uuid
            new_ab = gw.store.ab_tests[f"ab_{uuid.uuid4().hex[:6]}"] = \
                __import__('orchestrator').ABTest(
                    f"ab_{uuid.uuid4().hex[:6]}", ab_name, variant_a, variant_b, split/100
                )
            st.success(f"✅ Created A/B test: {ab_name}")
            st.rerun()

# ════════════════════════════════════════════════════════════════════════════════
# TAB 5 — OBSERVABILITY
# ════════════════════════════════════════════════════════════════════════════════
with tab_obs:
    st.markdown('<div class="section-title">Observability Dashboard</div>', unsafe_allow_html=True)

    data = gw.obs.get_dashboard_data()

    if not data:
        st.info("📡 No data yet. Send some requests via the Gateway tab.")
    else:
        # ── KPI Row ────────────────────────────────────────────────────────────
        k1, k2, k3, k4, k5, k6 = st.columns(6)
        kpis = [
            (k1, "TOTAL REQUESTS", data["total_requests"], "", "#00d4ff"),
            (k2, "SUCCESS RATE", f"{data['success_rate']*100:.1f}%", "", "#00ff88"),
            (k3, "TOTAL COST", f"${data['total_cost']:.4f}", "", "#ffd700"),
            (k4, "AVG LATENCY", f"{data['avg_latency_ms']:.0f}ms", "", "#f97316"),
            (k5, "CACHE HIT RATE", f"{data['cache_hit_rate']*100:.1f}%", "", "#a855f7"),
            (k6, "TOTAL TOKENS", f"{data['total_tokens']:,}", "", "#06b6d4"),
        ]
        for col, label, val, delta, color in kpis:
            col.markdown(f"""
            <div class="kpi-card">
              <div class="kpi-value" style="color:{color}">{val}</div>
              <div class="kpi-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("")

        # ── Charts Row 1 ──────────────────────────────────────────────────────
        c1, c2, c3 = st.columns(3)

        with c1:
            if data.get("type_distribution"):
                types = data["type_distribution"]
                colors = [QUERY_COLORS.get(t, "#4a6070") for t in types.keys()]
                fig = go.Figure(go.Pie(
                    labels=list(types.keys()), values=list(types.values()),
                    marker_colors=colors, hole=0.55, textfont_size=10,
                ))
                fig.update_layout(
                    title="Query Types", template="plotly_dark",
                    paper_bgcolor="#03050a", height=260,
                    font=dict(family="IBM Plex Mono", color="#e8f4f8"),
                    margin=dict(t=40, b=10), showlegend=True,
                    legend=dict(font=dict(size=9)),
                )
                st.plotly_chart(fig, use_container_width=True)

        with c2:
            if data.get("model_stats"):
                ms = data["model_stats"]
                mnames = [MODELS[m]["name"] if m in MODELS else m for m in ms.keys()]
                mqueries = [v["queries"] for v in ms.values()]
                mcosts = [v["cost"] for v in ms.values()]
                fig2 = go.Figure()
                fig2.add_trace(go.Bar(name="Queries", x=mnames, y=mqueries,
                                       marker_color="#00d4ff", opacity=0.8))
                fig2.update_layout(
                    title="Model Usage", template="plotly_dark",
                    paper_bgcolor="#03050a", plot_bgcolor="#0c1220",
                    height=260, font=dict(family="IBM Plex Mono", color="#e8f4f8"),
                    margin=dict(t=40, b=10), showlegend=False,
                )
                st.plotly_chart(fig2, use_container_width=True)

        with c3:
            if data.get("user_costs"):
                uc = data["user_costs"]
                unames = [gw.store.users.get(uid, type('', (), {'username': uid})()).username for uid in uc.keys()]
                ucosts = list(uc.values())
                fig3 = go.Figure(go.Bar(
                    x=unames, y=ucosts, marker_color="#ffd700", opacity=0.85,
                    text=[f"${c:.5f}" for c in ucosts], textposition="outside",
                ))
                fig3.update_layout(
                    title="Cost per User", template="plotly_dark",
                    paper_bgcolor="#03050a", plot_bgcolor="#0c1220",
                    height=260, font=dict(family="IBM Plex Mono", color="#e8f4f8"),
                    margin=dict(t=40, b=10),
                )
                st.plotly_chart(fig3, use_container_width=True)

        # ── Model Stats Table ─────────────────────────────────────────────────
        if data.get("model_stats"):
            st.markdown("#### 🤖 Model Performance")
            ms_rows = []
            for model_id, stats in data["model_stats"].items():
                minfo = MODELS.get(model_id, {})
                avg_lat = stats["latency_sum"] / max(stats["queries"], 1)
                ms_rows.append({
                    "Model": f"{minfo.get('emoji','')} {minfo.get('name', model_id)}",
                    "Tier": minfo.get("tier", "?"),
                    "Queries": stats["queries"],
                    "Total Tokens": f"{stats['tokens']:,}",
                    "Total Cost": f"${stats['cost']:.5f}",
                    "Avg Latency": f"{avg_lat:.0f} ms",
                    "Cost/Query": f"${stats['cost']/max(stats['queries'],1):.5f}",
                })
            st.dataframe(pd.DataFrame(ms_rows), use_container_width=True, hide_index=True)

        # ── Recent Request Logs ────────────────────────────────────────────────
        if data.get("recent_logs"):
            st.markdown("#### 📜 Recent Request Logs")
            for log in data["recent_logs"][:8]:
                user = gw.store.users.get(log["user_id"])
                uname = user.username if user else log["user_id"]
                qcolor = QUERY_COLORS.get(log["query_type"], "#4a6070")
                minfo = MODELS.get(log["model_used"], {})
                status_icon = "✅" if log["success"] else "❌"
                cache_icon = "⚡CACHED" if log["cached"] else ""
                st.markdown(f"""
                <div class="log-row">
                  {status_icon} <b style="color:#00d4ff">{log['request_id']}</b>
                  &nbsp;|&nbsp; 👤 {uname}
                  &nbsp;|&nbsp; <span style="color:{qcolor}">{log['query_type']}</span>
                  &nbsp;|&nbsp; {minfo.get('emoji','')} {minfo.get('name', log['model_used'])}
                  &nbsp;|&nbsp; ⏱️ {log['latency_ms']:.0f}ms
                  &nbsp;|&nbsp; 💰 ${log['cost_usd']:.5f}
                  &nbsp;|&nbsp; 🧪 Variant {log['ab_variant']}
                  &nbsp;|&nbsp; {cache_icon}
                  <br>
                  <span style="color:#4a6070">"{log['query'][:80]}..."</span>
                </div>
                """, unsafe_allow_html=True)

        # Refresh button
        if st.button("🔄 Refresh Dashboard"):
            st.rerun()
