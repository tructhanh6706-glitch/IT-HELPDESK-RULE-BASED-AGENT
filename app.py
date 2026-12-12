"""Streamlit interface for the explainable IT helpdesk rule engine."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import streamlit as st

ROOT = Path(__file__).resolve().parent
SOURCE_ROOT = ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from core.vocabulary import Vocabulary
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base
from services.query_service import QueryService
from services.ticket_triage_service import TicketTriageService


st.set_page_config(page_title="IT Helpdesk Rule Agent", page_icon="🛠️", layout="wide")
st.markdown("""
<style>
:root { --ink:#193653; --muted:#5f7185; --blue:#2457d6; --line:#d8e2ec; }
html, body, [class*="css"] {font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; color:var(--ink);}
.stApp {background:linear-gradient(180deg,#f2f6fc 0,#f8faff 260px,#f8faff 100%);}
.block-container {max-width:1320px;padding-top:1.8rem;padding-bottom:4rem;}
.hero {position:relative;isolation:isolate;overflow:hidden;padding:1.9rem 2.15rem;border:1px solid #2857ae;border-left:5px solid #123782;border-radius:20px;
  background:linear-gradient(118deg,#173d82 0%,#2457d6 58%,#3678dc 100%);color:#fff;
  box-shadow:0 14px 34px rgba(28,70,145,.18);margin:0 0 1.3rem;}
.hero:before {content:"RULE-BASED SUPPORT  /  KNOWLEDGE SYSTEM";display:block;margin-bottom:.7rem;color:#dbe7ff;font-size:.68rem;font-weight:750;letter-spacing:.14em;}
.hero:after {content:"";position:absolute;z-index:-1;width:250px;height:250px;border-radius:50%;right:5%;top:-150px;background:rgba(255,255,255,.13);box-shadow:0 0 0 30px rgba(255,255,255,.035),0 0 0 65px rgba(255,255,255,.025);}
.hero h1 {font-size:2.2rem;font-weight:760;letter-spacing:-.045em;color:#fff;margin:0 0 .45rem;text-shadow:0 1px 1px rgba(12,39,103,.16);}
.hero p {color:#edf3ff;margin:0;font-size:1rem;line-height:1.55;max-width:760px;}
h2,h3 {color:#2c3d52;letter-spacing:-.025em;}
div[data-testid="stSubheader"] {padding-top:.2rem;}
div[data-testid="stMetric"] {border:1px solid #d8e2ec;border-top:3px solid #6e93bf;border-radius:15px;padding:16px 18px;background:rgba(255,255,255,.94);
  box-shadow:0 6px 18px rgba(35,68,106,.06);min-height:112px;transition:transform .16s ease,box-shadow .16s ease;}
div[data-testid="stMetric"]:hover {transform:translateY(-2px);box-shadow:0 10px 24px rgba(35,68,106,.10);}
div[data-testid="stMetric"] label {color:#58718a;font-weight:650;}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {color:#193653;font-weight:760;font-size:1.9rem;}
div[data-testid="stSegmentedControl"] {margin:.15rem 0 1.25rem;width:100%;max-width:none;}
div[data-testid="stSegmentedControl"] > div {width:100%;max-width:none;}
div[role="radiogroup"]:has([role="radio"]) {gap:.4rem!important;padding:.35rem!important;background:#fff!important;
  border:1px solid #cfdae8!important;border-radius:11px!important;width:100%!important;display:grid!important;
  grid-template-columns:repeat(4,minmax(0,1fr))!important;}
div[role="radiogroup"] [role="radio"] {border:1px solid transparent!important;border-radius:7px!important;padding:.58rem 1rem!important;
  background:transparent!important;color:#405b78!important;font-weight:680!important;min-height:42px;width:100%;justify-content:center;transition:all .16s ease;}
div[role="radiogroup"] [role="radio"]:hover {background:#f8fbff!important;color:#244e7b!important;}
div[role="radiogroup"] [role="radio"][aria-checked="true"],
div[role="radiogroup"] [role="radio"][data-selected="true"] {background:#2457d6!important;border-color:#2457d6!important;
  color:#fff!important;box-shadow:0 2px 7px rgba(42,65,85,.12)!important;}
.strategy-card {height:100%;min-height:190px;padding:1.4rem 1.5rem;border:1px solid #d7e1ec;border-radius:16px;background:linear-gradient(145deg,#fff,#f9fbfe);
  box-shadow:0 7px 20px rgba(35,68,106,.055);transition:transform .18s ease,box-shadow .18s ease;}
.strategy-card:hover {transform:translateY(-3px);box-shadow:0 12px 25px rgba(35,68,106,.10);}
.strategy-card.fc {border-top:3px solid #5d86b5;}
.strategy-card.bc {border-top:3px solid #8aa6c8;}
.strategy-card .eyebrow {font-size:.69rem;text-transform:uppercase;letter-spacing:.11em;font-weight:750;color:#496b91;margin-bottom:.55rem;}
.strategy-card h3 {font-size:1.16rem;margin:0 0 .55rem;color:#2a4055;}
.strategy-card p {line-height:1.65;color:#53677b;margin:0;}
.status-card {height:100%;min-height:112px;display:flex;align-items:center;gap:.8rem;padding:1rem 1.15rem;border:1px solid #d7e7dd;border-radius:15px;
  background:linear-gradient(145deg,#fff,#f3faf6);box-shadow:0 6px 18px rgba(35,68,106,.05);}
.status-card.error {border-color:#f0d6d6;background:linear-gradient(145deg,#fff,#fff6f5);}
.status-dot {width:11px;height:11px;flex:0 0 11px;border-radius:50%;background:#22a06b;box-shadow:0 0 0 5px rgba(34,160,107,.12);}
.status-card.error .status-dot {background:#d92d20;box-shadow:0 0 0 5px rgba(217,45,32,.10);}
.status-label {font-weight:750;color:#24543e;font-size:.96rem;}
.status-card.error .status-label {color:#8f2924;}
.status-detail {color:#64778a;font-size:.8rem;margin-top:.2rem;}
div[data-testid="stRadio"] [role="radiogroup"] {gap:.4rem;}
div[data-testid="stForm"] {background:rgba(255,255,255,.94);border:1px solid #dfe7f0;border-radius:18px;padding:1.35rem 1.4rem;box-shadow:0 8px 24px rgba(35,68,106,.045);}
div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea,
div[data-testid="stSelectbox"] [data-baseweb="select"] > div,
div[data-testid="stMultiSelect"] [data-baseweb="select"] > div {border-radius:10px!important;border-color:#cbd8e9!important;background:#fff!important;}
div[data-testid="stCheckbox"] label p {color:#45566b;}
div[data-testid="stButton"] button, div[data-testid="stDownloadButton"] button {border-radius:10px;border:1px solid #cedbe2;background:#fff;color:#354e64;font-weight:650;min-height:42px;transition:all .16s ease;}
div[data-testid="stButton"] button:hover, div[data-testid="stDownloadButton"] button:hover {border-color:#8aa9ce;color:#244f7f;background:#f0f5fb;}
div[data-testid="stButton"] button[kind="primaryFormSubmit"], div[data-testid="stButton"] button[kind="primary"] {background:linear-gradient(110deg,#2457d6,#3478dc);border-color:#2457d6;color:#fff;box-shadow:0 4px 10px rgba(36,87,214,.15);}
div[data-testid="stButton"] button[kind="primaryFormSubmit"]:hover, div[data-testid="stButton"] button[kind="primary"]:hover {background:#1946bd;border-color:#1946bd;color:#fff;box-shadow:0 6px 14px rgba(36,87,214,.22);}
div[data-testid="stExpander"] {border:1px solid #dfe6ec;border-radius:13px;background:rgba(255,255,255,.92);transition:border-color .16s ease,box-shadow .16s ease;}
div[data-testid="stExpander"]:hover {border-color:#c8d6e7;box-shadow:0 4px 14px rgba(35,68,106,.045);}
div[data-testid="stAlert"] {border-radius:12px;}
div[data-testid="stCaptionContainer"] p {color:#536b83!important;opacity:1;}
hr {border-color:#e8edf1;}
@media (max-width:700px) {
  .block-container {padding:1rem 1rem 2.5rem;}
  .hero {padding:1.35rem 1.25rem;border-radius:16px;}
  .hero h1 {font-size:1.7rem;}
  .hero:after {right:-25%;}
  div[role="radiogroup"]:has([role="radio"]) {grid-template-columns:repeat(2,minmax(0,1fr))!important;}
}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def read_kb_payloads() -> tuple[dict, dict, dict]:
    base = ROOT / "data" / "knowledge_base"
    return tuple(json.loads((base / name).read_text(encoding="utf-8")) for name in
                 ("predicates.json", "facts.json", "rules.json"))


def make_parser() -> tuple[MiniHornParser, list[dict], list[dict]]:
    vocabulary_payload, _, _ = read_kb_payloads()
    vocabulary = Vocabulary.from_json(ROOT / "data" / "knowledge_base" / "predicates.json")
    observations = [p for p in vocabulary_payload.get("predicates", []) if p.get("category") == "Observation"]
    return MiniHornParser(vocabulary.as_dict()), observations, vocabulary_payload.get("predicates", [])


def proof_tree_view(node: dict[str, Any]) -> None:
    """Render the actual proof tree as an expandable, readable tree."""
    if not node:
        st.caption("Không có proof tree cho kết quả này.")
        return
    source = node.get("source", "RULE" if node.get("rule_id") else "FACT")
    label = node.get("goal", "(goal)")
    if node.get("rule_id"):
        label += f"  ← {node['rule_id']}"
    if node.get("substitution"):
        label += f"  θ={node['substitution']}"
    if source == "FACT":
        st.markdown(f"- **{label}** · fact")
        return
    with st.expander(label, expanded=True):
        for child in node.get("children", []):
            proof_tree_view(child)


def event_summary(event: dict[str, Any]) -> str:
    fields = [f"**{event.get('event', 'EVENT')}**"]
    for key, label in (("goal", "Goal"), ("outcome", "Kết quả"), ("rule_id", "Rule"),
                       ("candidate", "Candidate"), ("reason", "Lý do"), ("message", "Chi tiết")):
        if event.get(key) is not None:
            fields.append(f"{label}: `{event[key]}`")
    if event.get("substitution"):
        fields.append(f"θ: `{json.dumps(event['substitution'], ensure_ascii=False)}`")
    if event.get("used_facts"):
        fields.append("Facts: " + ", ".join(f"`{fact}`" for fact in event["used_facts"]))
    if event.get("used_rules"):
        fields.append("Rules: " + ", ".join(f"`{rule}`" for rule in event["used_rules"]))
    return "  ·  ".join(fields)


if "triage_count" not in st.session_state:
    st.session_state.triage_count = 0
if "triage_result" not in st.session_state:
    st.session_state.triage_result = None
if "playground_result" not in st.session_state:
    st.session_state.playground_result = None
if "replay_step" not in st.session_state:
    st.session_state.replay_step = 0
if "replay_playing" not in st.session_state:
    st.session_state.replay_playing = False

try:
    predicate_data, fact_data, rule_data = read_kb_payloads()
    kb_load_error = None
except Exception as exc:  # surface a useful system state in Dashboard
    predicate_data, fact_data, rule_data = {}, {}, {}
    kb_load_error = str(exc)

st.markdown("""
<div class="hero"><h1>IT Helpdesk Rule-Based Agent</h1>
<p>Chẩn đoán ticket có căn cứ, truy vấn logic Horn và phát lại quá trình suy luận.</p></div>
""", unsafe_allow_html=True)

area = st.segmented_control(
    "Khu vực chức năng",
    ["Dashboard", "Smart Ticket Triage", "Inference Playground", "Inference Replay & Explanation"],
    default="Dashboard",
    label_visibility="collapsed",
    width="stretch",
    key="main_area",
) or "Dashboard"


if area == "Dashboard":
    st.subheader("Tổng quan hệ thống")
    st.caption("Tình trạng Knowledge Base và hoạt động suy luận trong phiên hiện tại.")
    status_text = "Sẵn sàng · Knowledge Base đã tải" if not kb_load_error else f"Lỗi tải Knowledge Base: {kb_load_error}"
    cols = st.columns([1, 1, 1, 1, 1.3], gap="medium")
    cols[0].metric("Predicates", len(predicate_data.get("predicates", [])))
    cols[1].metric("Facts", len(fact_data.get("facts", [])))
    cols[2].metric("Rules", len(rule_data.get("rules", [])))
    cols[3].metric("Ticket đã xử lý", st.session_state.triage_count)
    status_class = "error" if kb_load_error else "ready"
    status_label = "Cần kiểm tra" if kb_load_error else "Đang hoạt động"
    status_detail = "Knowledge Base chưa tải" if kb_load_error else "Knowledge Base sẵn sàng"
    cols[4].markdown(
        f'<div class="status-card {status_class}"><span class="status-dot"></span>'
        f'<div><div class="status-label">{status_label}</div><div class="status-detail">{status_detail}</div></div></div>',
        unsafe_allow_html=True,
    )
    if kb_load_error:
        st.error(status_text)
    st.markdown("### Bộ máy suy luận")
    fc, bc = st.columns(2)
    with fc:
        st.markdown("""
        <div class="strategy-card fc">
          <div class="eyebrow">Data-driven · FC</div>
          <h3>Forward Chaining</h3>
          <p>Bắt đầu từ các facts đã biết, lần lượt kích hoạt rules để suy ra facts mới đến điểm cố định. Hợp khi muốn tìm nhiều kết luận từ cùng một tập dữ liệu.</p>
        </div>
        """, unsafe_allow_html=True)
    with bc:
        st.markdown("""
        <div class="strategy-card bc">
          <div class="eyebrow">Goal-driven · SLD</div>
          <h3>Backward Chaining</h3>
          <p>Bắt đầu từ query, lần ngược qua rules rồi chứng minh từng premise. Hợp khi cần kiểm tra một mục tiêu cụ thể; trace cho thấy nhánh suy luận và backtrack.</p>
        </div>
        """, unsafe_allow_html=True)


elif area == "Smart Ticket Triage":
    st.subheader("Smart Ticket Triage")
    st.caption("Nhập dữ liệu ticket, chọn observation đã xác nhận và chiến lược suy luận.")
    parser, observation_definitions, _ = make_parser()
    unary_observations = [p for p in observation_definitions if p.get("arity") == 1]
    multi_observations = [p for p in observation_definitions if p.get("arity", 0) > 1]
    with st.form("ticket_triage_form", border=True):
        a, b, c = st.columns([1, 1, 1])
        ticket_id = a.text_input("Ticket ID", value="T100", placeholder="T100")
        device_id = b.text_input("Device ID", value="PC01", placeholder="PC01")
        strategy = c.selectbox("Chiến lược", ["backward", "forward"], format_func=lambda x: "Backward Chaining (SLD)" if x == "backward" else "Forward Chaining")
        st.markdown("#### Triệu chứng / observations")
        st.caption("Chỉ chọn dấu hiệu đã xác nhận. Không chọn một fact nghĩa là chưa biết, không phải phủ định.")
        symptom_columns = st.columns(2)
        selected_unary = []
        for i, definition in enumerate(unary_observations):
            name = definition["name"]
            label = f"{name} — {definition.get('description', '')}"
            if symptom_columns[i % 2].checkbox(label, key=f"triage_{name}"):
                selected_unary.append(name)
        multi_values = {}
        if multi_observations:
            with st.expander("Observation có nhiều tham số"):
                for definition in multi_observations:
                    name = definition["name"]
                    arg_types = definition.get("argument_types", [])[1:]
                    fields = st.columns(max(1, len(arg_types)))
                    multi_values[name] = [fields[i].text_input(f"{name} · {arg_type}", key=f"triage_{name}_{i}").strip() for i, arg_type in enumerate(arg_types)]
        submitted = st.form_submit_button("Phân tích ticket", type="primary", width="stretch")
    if submitted:
        st.session_state.triage_result = None
        if not ticket_id.strip() or not device_id.strip():
            st.error("Cần nhập Ticket ID và Device ID.")
        else:
            try:
                expressions = [f"{name}({device_id.strip()})" for name in selected_unary]
                for name, values in multi_values.items():
                    if values and all(values):
                        expressions.append(f"{name}({device_id.strip()}, {', '.join(values)})")
                    elif any(values):
                        raise ValueError(f"Vui lòng điền đủ giá trị cho observation {name}.")
                observations = [parser.parse_fact(expr) for expr in expressions]
                kb = load_knowledge_base(ROOT)
                triage = TicketTriageService(kb, {p["name"] for p in observation_definitions})
                result = triage.triage(ticket_id.strip(), device_id.strip(), observations, strategy=strategy)
                st.session_state.triage_result = result
                st.session_state.triage_count += 1
                st.session_state.replay_step = 0
            except Exception as exc:
                st.error(str(exc))
    result = st.session_state.triage_result
    if result:
        st.divider()
        labels = {"TRIAGED": ("success", "Đã phân loại"), "NEEDS_INFORMATION": ("warning", "Cần thêm thông tin"), "UNCLASSIFIED": ("info", "Chưa khớp luật hiện có"), "INCOMPLETE": ("error", "Suy luận chưa hoàn tất")}
        kind, message = labels.get(result["status"], ("info", result["status"]))
        getattr(st, kind)(f"{message} · {result['ticket_id']} · {result['device_id']} · {result['strategy'].title()} Chaining")
        metrics = st.columns(3)
        metrics[0].metric("Đội hỗ trợ", len(result["assignments"]))
        metrics[1].metric("Chẩn đoán", len(result["diagnoses"]))
        metrics[2].metric("Đề xuất", len(result["recommendations"]))
        st.write("**Observations:** " + (" · ".join(f"`{x}`" for x in result["observations"]) or "Chưa nhập"))
        left, right = st.columns(2)
        with left:
            st.markdown("#### Nhóm phụ trách")
            if not result["assignments"]: st.caption("Chưa có rule phân loại.")
            for item in result["assignments"]:
                with st.expander(f"{item['value']}", expanded=True):
                    st.write("Rules: " + (", ".join(item["used_rules"]) or "Không có"))
                    st.write("Facts: " + (", ".join(item["used_facts"]) or "Không có"))
                    proof_tree_view(item["proof_tree"])
        with right:
            st.markdown("#### Hành động đề xuất")
            if not result["recommendations"]: st.caption("Knowledge Base chưa chứng minh được hành động.")
            for item in result["recommendations"]:
                with st.expander(item["value"], expanded=True):
                    st.write("Rules: " + (", ".join(item["used_rules"]) or "Không có"))
                    st.write("Facts: " + (", ".join(item["used_facts"]) or "Không có"))
                    proof_tree_view(item["proof_tree"])
        st.markdown("#### Chẩn đoán và thông tin cần bổ sung")
        if not result["diagnoses"]: st.caption("Không suy ra được chẩn đoán cụ thể từ các facts đã nhập.")
        for item in result["diagnoses"]:
            name = f"Giả thuyết: {item['predicate']}" if item["hypothesis"] else item["predicate"]
            with st.expander(name):
                st.write("Rules: " + (", ".join(item["used_rules"]) or "Fact trực tiếp"))
                st.write("Facts: " + (", ".join(item["used_facts"]) or "Không có"))
                proof_tree_view(item["proof_tree"])
        with st.expander("Metrics và trạng thái từng truy vấn"):
            st.json(result["execution"])
            st.json(result.get("query_results", []))
        st.download_button("Tải kết quả triage (JSON)", json.dumps(result, ensure_ascii=False, indent=2), file_name=f"{result['ticket_id']}_triage.json", mime="application/json", width="stretch")


elif area == "Inference Playground":
    st.subheader("Inference Playground")
    st.caption("Chạy trực tiếp truy vấn Horn; cú pháp biến theo đề án, ví dụ `Recommend(PC10, ?action)`. ")
    parser, _, predicates = make_parser()
    with st.form("playground_form", border=True):
        query_text = st.text_input("Query", value="Recommend(PC10, ?action)")
        method = st.radio("Thuật toán", ["forward", "backward"], horizontal=True, format_func=lambda x: "Forward Chaining" if x == "forward" else "Backward Chaining (SLD)")
        run_query = st.form_submit_button("Chạy truy vấn", type="primary")
    if run_query:
        st.session_state.playground_result = None
        try:
            query = parser.parse_query(query_text.strip())
            service = st.session_state.get("playground_query_service")
            if service is None:
                service = QueryService(load_knowledge_base(ROOT))
                st.session_state.playground_query_service = service
            result = service.execute_query(query, method, "GUI-PLAYGROUND")
            st.session_state.playground_result = result
            st.session_state.replay_step = 0
        except Exception as exc:
            st.error(str(exc))
    result = st.session_state.playground_result
    if result:
        status_col, time_col, answer_col = st.columns(3)
        status_col.metric("Trạng thái", result["status"])
        time_col.metric("Thời gian suy luận", f"{result['execution']['time_ms']} ms")
        answer_col.metric("Số substitution", len(result.get("answers", [])))
        st.markdown(f"**Query:** `{result['query']}` · **Chiến lược:** {result['strategy'].upper()}")
        if result["status"] == "TIMEOUT": st.warning(result.get("error", {}).get("message", "Inference đạt giới hạn."))
        elif result["status"] == "PROVED":
            for i, answer in enumerate(result["answers"], 1):
                with st.expander(f"Substitution {i}: {answer['substitution'] or '∅'}", expanded=True):
                    st.write("Facts: " + (", ".join(answer["used_facts"]) or "Không có"))
                    st.write("Rules: " + (", ".join(answer["used_rules"]) or "Không có"))
                    proof_tree_view(answer["proof_tree"])
        else: st.info("UNKNOWN · Không có chứng minh trong Knowledge Base hiện tại.")
        with st.expander("Metrics suy luận"): st.json(result["execution"]["metrics"])


@st.fragment(run_every=1)
def render_replay(replay: dict) -> None:
    events = replay.get("trace", [])
    answers = replay.get("answers", [])
    st.markdown(f"**Query:** `{replay['query']}` · **Thuật toán:** {replay['strategy'].upper()} · **Kết quả:** {replay['status']}")
    if not events:
        st.info("Kết quả này không có event trace được ghi nhận; không có bước replay để hiển thị.")
        return
    st.session_state.replay_step = min(max(st.session_state.replay_step, 0), len(events) - 1)
    step = st.session_state.replay_step
    play_col, prev_col, next_col, restart_col = st.columns([1, 1, 1, 1])
    if prev_col.button("◀ Previous", disabled=step <= 0, width="stretch"):
        st.session_state.replay_playing = False
        st.session_state.replay_step = max(0, step - 1)
    if next_col.button("Next ▶", disabled=step >= len(events) - 1, width="stretch"):
        st.session_state.replay_playing = False
        st.session_state.replay_step = min(len(events) - 1, step + 1)
    if restart_col.button("↺ Restart", width="stretch"):
        st.session_state.replay_playing = False
        st.session_state.replay_step = 0
    if play_col.button("Ⅱ Pause" if st.session_state.replay_playing else "▶ Play", width="stretch"):
        st.session_state.replay_playing = not st.session_state.replay_playing
    if st.session_state.replay_playing:
        if st.session_state.replay_step < len(events) - 1:
            st.session_state.replay_step += 1
        else:
            st.session_state.replay_playing = False
    step = st.session_state.replay_step
    st.progress((step + 1) / len(events), text=f"Bước {step + 1}/{len(events)}")
    current = events[st.session_state.replay_step]
    st.markdown("### Sự kiện hiện tại")
    st.markdown(event_summary(current))
    detail_left, detail_right = st.columns(2)
    with detail_left:
        st.markdown("#### Facts và rules của sự kiện")
        st.json({key: current.get(key) for key in ("candidate", "rule_id", "substitution", "used_facts", "used_rules", "reason") if key in current} or {"chi_tiet": "Event không có trường facts/rules riêng."})
    with detail_right:
        st.markdown("#### Proof Tree")
        matched = [answer for answer in answers if (not current.get("substitution") or answer.get("substitution") == current.get("substitution"))]
        if matched:
            proof_tree_view(matched[0].get("proof_tree", {}))
        elif answers:
            proof_tree_view(answers[0].get("proof_tree", {}))
        else:
            st.caption("Không có proof tree cho kết quả hoặc nhánh hiện tại.")
    with st.expander("Toàn bộ trace", expanded=True):
        for i, event in enumerate(events):
            marker = "▶" if i == st.session_state.replay_step else "·"
            st.markdown(f"{marker} **{i + 1}.** {event_summary(event)}")
    if answers:
        with st.expander("Substitutions và bằng chứng của các đáp án"):
            for answer in answers:
                st.write("**θ:**", answer.get("substitution", {}))
                st.write("**Facts:**", answer.get("used_facts", []))
                st.write("**Rules:**", answer.get("used_rules", []))
                proof_tree_view(answer.get("proof_tree", {}))


if area == "Inference Replay & Explanation":
    st.subheader("Inference Replay & Explanation")
    replay_sources = {}
    triage_result = st.session_state.triage_result
    if triage_result:
        for query_result in triage_result.get("query_results", []):
            label = f"Ticket {triage_result['ticket_id']} · {query_result['query_id']} · {query_result['query']}"
            replay_sources[label] = query_result
    playground_result = st.session_state.playground_result
    if playground_result:
        label = f"Playground · {playground_result['query_id']} · {playground_result['query']}"
        replay_sources[label] = playground_result
    if not replay_sources:
        st.info("Chạy một ticket hoặc query trước. Replay sẽ lấy trace và proof tree trực tiếp từ kết quả đó.")
    else:
        label = st.selectbox("Nguồn suy luận", list(replay_sources))
        render_replay(replay_sources[label])
