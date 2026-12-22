import os
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

from modules.extractor import extract_and_clean, find_potential_duplicates
from modules.graph_engine import build_network, compute_analytics, render_pyvis_html
from modules.ai_analyst import generate_intelligence_brief

load_dotenv()
from modules.db_store import (
    load_firs_from_db,
    upsert_firs,
    load_aliases_from_db,
    save_alias_to_db,
)

st.set_page_config(
    page_title="NEXUS | Criminal Network Analysis",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- SESSION STATE INITIALIZATION ---
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "show_login_page" not in st.session_state:
    st.session_state.show_login_page = False
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "Dashboard"
if "raw_df" not in st.session_state:
    st.session_state.raw_df = load_firs_from_db()
if "alias_map" not in st.session_state:
    st.session_state.alias_map = load_aliases_from_db()

# --- CUSTOM FUTURISTIC COMMAND CENTER CSS ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800&family=Inter:wght@400;500;600;700&display=swap');

.stApp {
    background: radial-gradient(circle at 20% 15%, #0D1E3A 0%, #040814 55%, #02040A 100%);
    color: #F8FAFC;
    font-family: 'Inter', sans-serif;
}

/* Hide default Streamlit header/footer */
header[data-testid="stHeader"] {background: transparent;}
footer {visibility: hidden;}

/* Metallic Gold Typography & Accents */
.gold-title {
    font-family: 'Orbitron', sans-serif;
    background: linear-gradient(135deg, #FDE047 0%, #F59E0B 50%, #B45309 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 800;
    letter-spacing: 2px;
}

/* Glassmorphic Panels with Glowing Sky-Blue Borders */
.glass-card {
    background: rgba(11, 20, 38, 0.72);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(56, 189, 248, 0.35);
    box-shadow: 0 0 20px rgba(56, 189, 248, 0.12), inset 0 0 12px rgba(56, 189, 248, 0.05);
    border-radius: 14px;
    padding: 20px;
    margin-bottom: 16px;
    transition: all 0.25s ease;
}
.glass-card:hover {
    border-color: #38BDF8;
    box-shadow: 0 0 28px rgba(56, 189, 248, 0.28);
}

/* Stat Cards */
.stat-card {
    background: linear-gradient(145deg, rgba(13, 28, 54, 0.85), rgba(6, 12, 26, 0.9));
    border: 1px solid rgba(56, 189, 248, 0.45);
    border-radius: 14px;
    padding: 18px 22px;
    text-align: center;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.4);
}
.stat-value {
    font-family: 'Orbitron', sans-serif;
    font-size: 2.1rem;
    font-weight: 800;
    color: #38BDF8;
    text-shadow: 0 0 14px rgba(56, 189, 248, 0.55);
}
.stat-label {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    color: #CBD5E1;
    margin-top: 4px;
}

/* Buttons: Metallic Gold Primary & Sky-Blue Nav */
div.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #FACC15 0%, #D97706 100%);
    color: #040814;
    font-weight: 700;
    border: none;
    border-radius: 8px;
    box-shadow: 0 0 16px rgba(245, 158, 11, 0.45);
}
div.stButton > button[kind="secondary"] {
    background: rgba(11, 20, 38, 0.85);
    color: #E2E8F0;
    border: 1px solid rgba(56, 189, 248, 0.4);
    border-radius: 8px;
}
div.stButton > button[kind="secondary"]:hover {
    border-color: #FACC15;
    color: #FDE047;
}
</style>
""", unsafe_allow_html=True)

# --- SEPARATE AGENT LOGIN PAGE ---
def render_login_page():
    col1, col2, col3 = st.columns([1, 1.3, 1])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("""
        <div class="glass-card" style="text-align:center; padding: 34px;">
            <div style="font-size:2.4rem;">🛡️</div>
            <h1 class="gold-title" style="margin-bottom:4px;">NEXUS COMMAND</h1>
            <p style="color:#94A3B8; font-size:0.9rem;">AUTHORIZED INVESTIGATION SUPPORT PORTAL</p>
        </div>
        """, unsafe_allow_html=True)

        with st.form("agent_login_form"):
            badge_id = st.text_input("Analyst Badge ID")
            passcode = st.text_input("Security Clearance Key", type="password")
            submitted = st.form_submit_button("AUTHENTICATE SESSION", type="primary", use_container_width=True)
            if submitted:
                valid_id = os.getenv("NEXUS_BADGE_ID", "NX-8841-IND")
                valid_key = os.getenv("NEXUS_PASSCODE", "nexus2026")

                if badge_id.strip() == valid_id and passcode == valid_key:
                    st.session_state.authenticated = True
                    st.session_state.badge_id = badge_id.strip()
                    st.rerun()
                else:
                    st.error("Invalid Badge ID or Security Clearance Key. Access Denied.")                    


if not st.session_state.authenticated:
    render_login_page()
    st.stop()

# --- TOP HEADER & HORIZONTAL NAVIGATION ---
hdr_left, hdr_nav, hdr_right = st.columns([1.8, 5.2, 1.3])
with hdr_left:
    st.markdown('<div class="gold-title" style="font-size:1.55rem; padding-top:4px;">⬡ NEXUS</div>', unsafe_allow_html=True)

NAV_ITEMS = ["Dashboard", "Data Ingestion", "Entity Extraction", "Network Graph", "Analytics & Evidence", "AI Insights"]
with hdr_nav:
    nav_cols = st.columns(len(NAV_ITEMS))
    for idx, label in enumerate(NAV_ITEMS):
        btn_type = "primary" if st.session_state.active_tab == label else "secondary"
        if nav_cols[idx].button(label, key=f"nav_{label}", type=btn_type, use_container_width=True):
            st.session_state.active_tab = label
            st.rerun()

with hdr_right:
    user_label = st.session_state.get("badge_id", "NX-8841")
    if st.button(f"🟢 {user_label} (Logout)", key="logout_btn", type="secondary", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.pop("badge_id", None)
        st.session_state.active_tab = "Dashboard"
        st.rerun()

st.markdown("<hr style='border-color: rgba(56, 189, 248, 0.25); margin: 8px 0 18px 0;'>", unsafe_allow_html=True)

# --- SHARED DATA PIPELINE EXECUTION ---
raw_df = st.session_state.raw_df.copy()
entities_df = extract_and_clean(raw_df)

if st.session_state.alias_map and not entities_df.empty:
    entities_df["entity"] = entities_df["entity"].replace(st.session_state.alias_map)

graph = build_network(entities_df)
analytics_df = compute_analytics(graph)

st.caption(
    f"DEBUG → raw_df: {len(raw_df)} rows | "
    f"entities_df: {len(entities_df)} rows | "
    f"aliases: {len(st.session_state.alias_map)}"
)

# ==============================================================================
# VIEW 1: FUTURISTIC COMMAND CENTER DASHBOARD
# ==============================================================================
if st.session_state.active_tab == "Dashboard":
    hero_left, hero_right = st.columns([1.35, 1])

    with hero_left:
        st.markdown("""
        <div class="glass-card" style="padding: 28px;">
            <span style="color:#38BDF8; font-weight:600; letter-spacing:1.5px; font-size:0.8rem;">AI-POWERED INVESTIGATION SUPPORT SYSTEM</span>
            <h1 class="gold-title" style="font-size:2.3rem; margin: 8px 0 12px 0;">CRIMINAL NETWORK INTELLIGENCE</h1>
            <p style="color:#CBD5E1; font-size:1.02rem; line-height:1.6;">
                Ingest raw FIR logs, extract entities with spaCy NLP, resolve duplicate aliases, map multi-hop relationships in NetworkX, and generate evidence-cited Gemini briefings.
            </p>
        </div>
        """, unsafe_allow_html=True)
        # 3 Dynamic Statistics Cards
        s1, s2, s3 = st.columns(3)
        with s1:
            st.markdown(f'<div class="stat-card"><div class="stat-value">{len(raw_df)}</div><div class="stat-label">FIR Records</div></div>', unsafe_allow_html=True)
        with s2:
            st.markdown(f'<div class="stat-card"><div class="stat-value">{graph.number_of_nodes()}</div><div class="stat-label">Extracted Entities</div></div>', unsafe_allow_html=True)
        with s3:
            st.markdown(f'<div class="stat-card"><div class="stat-value" style="color:#FACC15;">{graph.number_of_edges()}</div><div class="stat-label">Network Links</div></div>', unsafe_allow_html=True)

    with hero_right:
        # Illuminated Network Globe & Right-Side Network Overview Panel
        st.markdown("""
        <div class="glass-card" style="text-align:center; padding: 16px;">
            <div style="color:#38BDF8; font-size:0.8rem; letter-spacing:1.4px; margin-bottom:8px;">GLOBAL THREAT TOPOLOGY & ACTIVE HUBS</div>
            <svg viewBox="0 0 360 220" width="100%" height="205">
                <defs>
                    <radialGradient id="globeGlow" cx="50%" cy="50%" r="50%">
                        <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.35"/>
                        <stop offset="70%" stop-color="#0284C7" stop-opacity="0.1"/>
                        <stop offset="100%" stop-color="#040814" stop-opacity="0"/>
                    </radialGradient>
                </defs>
                <circle cx="180" cy="110" r="98" fill="url(#globeGlow)" stroke="#38BDF8" stroke-width="1.2" stroke-dasharray="4 3"/>
                <ellipse cx="180" cy="110" rx="98" ry="36" fill="none" stroke="#38BDF8" stroke-opacity="0.35"/>
                <ellipse cx="180" cy="110" rx="46" ry="98" fill="none" stroke="#38BDF8" stroke-opacity="0.35"/>
                <line x1="125" y1="80" x2="225" y2="95" stroke="#FACC15" stroke-width="2"/>
                <line x1="225" y1="95" x2="185" y2="152" stroke="#38BDF8" stroke-width="2"/>
                <line x1="125" y1="80" x2="185" y2="152" stroke="#38BDF8" stroke-width="1.6"/>
                <circle cx="125" cy="80" r="7" fill="#FACC15"/><text x="72" y="68" fill="#FDE047" font-size="11" font-weight="bold">Vikram Rao</text>
                <circle cx="225" cy="95" r="7" fill="#38BDF8"/><text x="236" y="98" fill="#E0F2FE" font-size="11">Harbor Logistics</text>
                <circle cx="185" cy="152" r="6" fill="#34D399"/><text x="196" y="156" fill="#D1FAE5" font-size="11">Pier 9 Warehouse</text>
            </svg>
        </div>
        """, unsafe_allow_html=True)

    # Six Investigation Workspace Cards
    st.markdown("<h3 class='gold-title' style='font-size:1.2rem; margin: 14px 0 10px 0;'>SIX-STAGE INVESTIGATION WORKSPACE</h3>", unsafe_allow_html=True)
    workspaces = [
        ("01 · DATA INGESTION", "Upload CSV FIR logs, validate schemas, and preview raw case narratives.", "Data Ingestion"),
        ("02 · ENTITY EXTRACTION", "Run spaCy NLP to tag Suspects, Organizations, and Locations automatically.", "Entity Extraction"),
        ("03 · ENTITY RESOLUTION", "Review fuzzy alias matches (e.g., Vikram Rao vs V. Rao) with human approval.", "Entity Extraction"),
        ("04 · INTERACTIVE NETWORK", "Explore dynamic PyVis relationship graphs color-coded by entity category.", "Network Graph"),
        ("05 · ANALYTICS & EVIDENCE", "Rank central brokers via NetworkX and trace every link back to source FIRs.", "Analytics & Evidence"),
        ("06 · GEMINI AI BRIEFINGS", "Synthesize network patterns into structured, citation-backed intelligence reports.", "AI Insights"),
    ]
    r1_cols = st.columns(3)
    for i in range(3):
        title, desc, target = workspaces[i]
        with r1_cols[i]:
            st.markdown(f'<div class="glass-card"><div style="color:#FACC15; font-weight:700; font-size:0.9rem;">{title}</div><p style="color:#CBD5E1; font-size:0.86rem; margin-top:6px;">{desc}</p></div>', unsafe_allow_html=True)
            if st.button(f"Open {target} →", key=f"ws_btn_{i}", use_container_width=True):
                st.session_state.active_tab = target
                st.rerun()

    r2_cols = st.columns(3)
    for i in range(3, 6):
        title, desc, target = workspaces[i]
        with r2_cols[i - 3]:
            st.markdown(f'<div class="glass-card"><div style="color:#FACC15; font-weight:700; font-size:0.9rem;">{title}</div><p style="color:#CBD5E1; font-size:0.86rem; margin-top:6px;">{desc}</p></div>', unsafe_allow_html=True)
            if st.button(f"Open {target} →", key=f"ws_btn_{i}", use_container_width=True):
                st.session_state.active_tab = target
                st.rerun()

# ==============================================================================
# VIEW 2: DATA INGESTION (CSV UPLOAD & PREVIEW)
# ==============================================================================
# ==============================================================================
# VIEW 2: DATA INGESTION (CSV UPLOAD & PREVIEW)
# ==============================================================================
elif st.session_state.active_tab == "Data Ingestion":
    st.markdown('<h2 class="gold-title">STAGE 1 · FIR & CASE RECORD INGESTION</h2>', unsafe_allow_html=True)
    uploaded = st.file_uploader(
        "Upload Investigation CSV (Required columns: record_id, date, location, officer, narrative)",
        type=["csv"],
    )
    if uploaded is not None:
        df_new = pd.read_csv(uploaded)
        df_new.columns = df_new.columns.str.strip().str.lower()
        st.write("Columns:", list(df_new.columns))
        st.write("Rows loaded:", len(df_new))

        required = {"record_id", "date", "location", "narrative"}
        if required.issubset(df_new.columns):
            upload_sig = f"{uploaded.name}:{uploaded.size}:{len(df_new)}"
            if st.session_state.get("last_uploaded_sig") != upload_sig:
                upsert_firs(df_new)
                st.session_state.last_uploaded_sig = upload_sig
                st.session_state.raw_df = load_firs_from_db()
                st.session_state.pop("entities_df", None)
                st.session_state.pop("analytics_df", None)
                st.success(f"Uploaded {len(df_new)} records.")
                st.rerun()
        else:
            st.error(f"CSV is missing required columns: {required - set(df_new.columns)}")

    st.dataframe(st.session_state.raw_df, use_container_width=True)

# ==============================================================================
# VIEW 3: ENTITY EXTRACTION & HUMAN-IN-THE-LOOP RESOLUTION
# ==============================================================================
elif st.session_state.active_tab == "Entity Extraction":
    st.markdown('<h2 class="gold-title">STAGES 2 & 3 · NLP EXTRACTION & ENTITY RESOLUTION</h2>', unsafe_allow_html=True)
    col_ext, col_res = st.columns([1.4, 1])

    with col_ext:
        st.subheader("Extracted & Standardized Entities")
        st.dataframe(entities_df[["record_id", "date", "entity", "type", "source_location"]], use_container_width=True)

    with col_res:
        st.subheader("Human-Verified Alias Resolution")
        candidates = find_potential_duplicates(entities_df)
        if candidates.empty:
            st.info("No unresolved duplicate aliases detected.")
        else:
            for idx, row in candidates.iterrows():
                st.markdown(f"""
                <div class="glass-card">
                    <b>Possible Match ({row['Similarity']})</b><br>
                    <span style="color:#38BDF8;">{row['Entity A']}</span> ↔ <span style="color:#FACC15;">{row['Entity B']}</span><br>
                    <small style="color:#94A3B8;">{row['Reason']}</small>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"Merge '{row['Entity B']}' → '{row['Entity A']}'", key=f"merge_{idx}", type="primary"):
                    save_alias_to_db(row["Entity B"], row["Entity A"])
                    st.session_state.alias_map[row["Entity B"]] = row["Entity A"]
                    st.rerun()

# ==============================================================================
# VIEW 4: INTERACTIVE PYVIS NETWORK GRAPH (TIME-AWARE)
# ==============================================================================
elif st.session_state.active_tab == "Network Graph":
    st.markdown('<h2 class="gold-title">STAGES 4 & 5 · TIME-AWARE RELATIONSHIP NETWORK</h2>', unsafe_allow_html=True)
    all_dates = sorted(entities_df["date"].unique().tolist())
    if len(all_dates) > 1:
        selected_range = st.select_slider("Filter Investigation Timeline", options=all_dates, value=(all_dates[0], all_dates[-1]))
        time_filtered = entities_df[(entities_df["date"] >= selected_range[0]) & (entities_df["date"] <= selected_range[1])]
    else:
        time_filtered = entities_df

    time_graph = build_network(time_filtered)
    st.caption("🔵 Sky Blue = Person  |  🟡 Gold = Organization  |  🟢 Emerald = Location  (Hover over nodes/lines for FIR evidence IDs)")
    html_graph = render_pyvis_html(time_graph)
    components.html(html_graph, height=540, scrolling=False)

# ==============================================================================
# VIEW 5: NETWORK ANALYTICS & EVIDENCE TRACEABILITY
# ==============================================================================
elif st.session_state.active_tab == "Analytics & Evidence":
    st.markdown('<h2 class="gold-title">NETWORK CENTRALITY & EVIDENCE EXPLORER</h2>', unsafe_allow_html=True)
    st.dataframe(analytics_df, use_container_width=True)

    st.subheader("Source Record Traceability")
    selected_entity = st.selectbox("Inspect all source FIR records linked to an entity:", options=sorted(entities_df["entity"].unique()))
    matched_records = entities_df[entities_df["entity"] == selected_entity][["record_id", "date", "source_location", "narrative"]].drop_duplicates()
    for _, rec in matched_records.iterrows():
        st.markdown(f"""
        <div class="glass-card">
            <span style="color:#FACC15; font-weight:700;">{rec['record_id']}</span> · <span style="color:#38BDF8;">{rec['date']}</span> · {rec['source_location']}
            <p style="margin-top:6px; color:#E2E8F0;">{rec['narrative']}</p>
        </div>
        """, unsafe_allow_html=True)

# ==============================================================================
# VIEW 6: GEMINI AI INTELLIGENCE BRIEFINGS
# ==============================================================================
elif st.session_state.active_tab == "AI Insights":
    st.markdown('<h2 class="gold-title">STAGE 6 · GEMINI AI INTELLIGENCE SYNTHESIS</h2>', unsafe_allow_html=True)
    api_key = st.text_input("Gemini API Key (or set GEMINI_API_KEY in .env)", value=os.getenv("GEMINI_API_KEY", ""), type="password")
    focus = st.selectbox("Analysis Focus", ["Entire Network"] + sorted(entities_df["entity"].unique().tolist()))

    if st.button("Generate Intelligence Briefing", type="primary"):
        with st.spinner("Synthesizing network topology and FIR citations with Gemini..."):
            scope_df = entities_df if focus == "Entire Network" else entities_df[entities_df["entity"] == focus]
            brief = generate_intelligence_brief(api_key, analytics_df, scope_df, focus)
            st.markdown(f'<div class="glass-card">{brief}</div>', unsafe_allow_html=True)

# --- FOOTER ---
st.markdown("""
<div style="text-align:center; color:#64748B; font-size:0.8rem; margin-top:36px; padding:12px;">
    NEXUS Investigation Support Prototype · Built with Python, Pandas, spaCy, NetworkX, PyVis, Gemini API & Streamlit
</div>
""", unsafe_allow_html=True)
