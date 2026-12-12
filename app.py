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
from explanation.proof_tree import format_predicate
from parser.parser import MiniHornParser
from services.app_state_store import AppStateStore
from services.knowledge_base_service import load_knowledge_base
from services.query_service import QueryService
from services.ticket_triage_service import TicketTriageService

APP_STATE = AppStateStore(ROOT / "data" / "app_state" / "helpdesk.sqlite3")

st.set_page_config(
    page_title="IT Helpdesk Rule Agent", page_icon="🛠️", layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown("""
<style>
:root { --ink:#193653; --muted:#5f7185; --blue:#2457d6; --line:#d8e2ec; }
html, body, [class*="css"] {font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; color:var(--ink);}
.stApp {background:#f8faff;}
.block-container {max-width:1320px;padding-top:1.6rem;padding-bottom:3.5rem;}
.hero {position:relative;overflow:hidden;padding:1.55rem 2rem;border:1px solid #2457d6;border-left:5px solid #2457d6;border-radius:16px;
  background:#2457d6!important;background-image:none!important;color:#fff;
  box-shadow:0 10px 26px rgba(36,87,214,.2);margin:0 0 1.05rem;}
.hero:before {content:"RULE-BASED SUPPORT  /  KNOWLEDGE SYSTEM";display:block;margin-bottom:.55rem;color:#dbe7ff;font-size:.68rem;font-weight:750;letter-spacing:.13em;}
.hero:after {display:none;}
.hero h1 {font-size:2.05rem;font-weight:760;letter-spacing:-.04em;color:#fff;margin:0 0 .35rem;text-shadow:0 1px 1px rgba(12,39,103,.16);}
.hero p {color:#edf3ff;margin:0;font-size:1rem;}
h2,h3 {color:#2c3d52;letter-spacing:-.02em;}
div[data-testid="stMetric"] {border:1px solid #d8e2ec;border-top:3px solid #6e93bf;border-radius:13px;padding:15px 17px;background:#fff;
  box-shadow:0 5px 16px rgba(35,68,106,.055);min-height:112px;}
div[data-testid="stMetric"] label {color:#58718a;font-weight:650;}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {color:#193653;font-weight:760;font-size:1.9rem;}
.system-status-card {display:flex;align-items:center;gap:13px;box-sizing:border-box;min-height:112px;padding:15px 17px;
  border:1px solid #dcefe5;border-radius:13px;background:#f4fbf7;box-shadow:0 5px 16px rgba(35,68,106,.045);}
.system-status-card.error {border-color:#f2dfe5;background:#fff7f9;}
.system-status-dot {flex:0 0 10px;width:10px;height:10px;border-radius:50%;background:#20a879;box-shadow:0 0 0 5px #e0f3e9;}
.system-status-card.error .system-status-dot {background:#d95778;box-shadow:0 0 0 5px #fde8ee;}
.system-status-title {color:#285b48;font-size:.9rem;font-weight:750;line-height:1.35;}
.system-status-card.error .system-status-title {color:#9b4059;}
.system-status-subtitle {margin-top:4px;color:#658071;font-size:.72rem;line-height:1.4;}
.system-status-card.error .system-status-subtitle {color:#987380;}
div[data-testid="stSegmentedControl"] {margin:.15rem 0 1.25rem;width:100%;max-width:none;}
div[data-testid="stSegmentedControl"] > div {width:100%;max-width:none;}
div[data-testid="stSegmentedControl"] [role="radiogroup"] {gap:.4rem!important;padding:.35rem!important;background:#fff!important;
  border:1px solid #cfdae8!important;border-radius:11px!important;width:100%!important;display:grid!important;
  grid-auto-flow:column!important;grid-auto-columns:minmax(0,1fr)!important;}
div[data-testid="stSegmentedControl"] [role="radio"] {border:1px solid transparent!important;border-radius:7px!important;padding:.58rem 1rem!important;
  background:transparent!important;color:#405b78!important;font-weight:680!important;min-height:42px;width:100%;justify-content:center;transition:all .16s ease;}
div[data-testid="stSegmentedControl"] [role="radio"]:hover {background:#f8fbff!important;color:#244e7b!important;}
div[data-testid="stSegmentedControl"] [role="radio"][aria-checked="true"],
div[data-testid="stSegmentedControl"] [role="radio"][data-selected="true"] {background:#2457d6!important;border-color:#2457d6!important;
  color:#fff!important;box-shadow:0 2px 7px rgba(42,65,85,.12)!important;}
div.st-key-triage_nav {padding:.35rem!important;background:#fff;border:1px solid #d2deec;border-radius:12px;}
div.st-key-triage_nav [data-testid="stButton"] button {min-height:44px;border-radius:8px;border-color:transparent;}
div.st-key-triage_nav [data-testid="stButton"] button[kind="secondary"] {background:transparent;color:#47617e;box-shadow:none;}
div.st-key-triage_nav [data-testid="stButton"] button[kind="secondary"]:hover {background:#dce7f5;border-color:#dce7f5;color:#244f86;}
div.st-key-triage_nav [data-testid="stButton"] button[kind="primary"] {background:#2457d6;border-color:#2457d6;color:#fff;box-shadow:0 2px 7px rgba(42,65,85,.14);}
section[data-testid="stSidebar"] {border-right:1px solid #e1e8f2;background:#fff;}
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:1.1rem;}
.sidebar-brand {display:flex;align-items:center;gap:.75rem;padding:.25rem .4rem 1.15rem;margin-bottom:.55rem;border-bottom:1px solid #edf1f7;}
.sidebar-brand-mark {display:grid;place-items:center;width:40px;height:40px;border-radius:11px;background:#2457d6;color:#fff;font-weight:800;font-size:.9rem;}
.sidebar-brand-name {font-size:1rem;font-weight:760;color:#193653;line-height:1.25;}
.sidebar-brand-sub {margin-top:.18rem;color:#72849a;font-size:.62rem;font-weight:750;letter-spacing:.1em;}
section[data-testid="stSidebar"] [data-testid="stButton"] button {justify-content:flex-start!important;text-align:left!important;padding:.58rem .8rem!important;}
section[data-testid="stSidebar"] [data-testid="stButton"] button > div {width:100%;justify-content:flex-start!important;}
section[data-testid="stSidebar"] [data-testid="stButton"] button p {width:100%;text-align:left!important;}
section[data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"] {background:transparent;border-color:transparent;color:#415a75;box-shadow:none;}
section[data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"]:hover {background:#f3f7fd;border-color:#e8eef7;color:#244f86;}
section[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"] {background:#eaf1ff;border-color:#dce7ff;color:#2457d6;box-shadow:none;}
.strategy-card {height:100%;min-height:190px;padding:1.3rem 1.4rem;border:1px solid #d7e1ec;border-radius:14px;background:#fff;
  box-shadow:0 5px 16px rgba(35,68,106,.045);}
.strategy-card.fc {border-top:3px solid #5d86b5;}
.strategy-card.bc {border-top:3px solid #8aa6c8;}
.strategy-card .eyebrow {font-size:.69rem;text-transform:uppercase;letter-spacing:.11em;font-weight:750;color:#496b91;margin-bottom:.55rem;}
.fact-count-card {display:flex;width:100%!important;max-width:none;box-sizing:border-box;height:186px;flex-direction:column;justify-content:center;gap:.45rem;padding:1rem 1.1rem;border:1px solid #d8e2ec;border-radius:12px;background:#fff;}
.fact-count-item {display:flex;align-items:center;justify-content:space-between;gap:.5rem;color:#52677e;font-size:.82rem;line-height:1.1;}
.fact-count-item.total {padding-bottom:.45rem;border-bottom:1px solid #e7edf5;color:#193653;font-weight:700;}
.fact-count-value {color:#193653;font-size:1rem;font-weight:760;}
.strategy-card h3 {font-size:1.16rem;margin:0 0 .55rem;color:#2a4055;}
.strategy-card p {line-height:1.65;color:#53677b;margin:0;}
div[data-testid="stRadio"] [role="radiogroup"] {gap:.4rem;}
div[data-testid="stForm"] {background:rgba(255,255,255,.88);border:1px solid #e5eaf0;border-radius:20px;padding:1.25rem 1.3rem;}
div[data-testid="stForm"]:has(input[placeholder="DNSLookupFailed(PC06)"]) {height:186px;box-sizing:border-box;}
div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea,
div[data-testid="stSelectbox"] [data-baseweb="select"] > div,
div[data-testid="stMultiSelect"] [data-baseweb="select"] > div {border-radius:10px!important;border-color:#cbd8e9!important;background:#fff!important;}
div[data-testid="stCheckbox"] label p {color:#45566b;}
div[data-testid="stButton"] button, div[data-testid="stDownloadButton"] button {border-radius:8px;border:1px solid #cedbe2;background:#fff;color:#354e64;font-weight:650;min-height:40px;transition:all .16s ease;}
div[data-testid="stButton"] button:hover, div[data-testid="stDownloadButton"] button:hover {border-color:#8aa9ce;color:#244f7f;background:#f0f5fb;}
div[data-testid="stDownloadButton"] button {background:#2457d6;border-color:#2457d6;color:#fff;}
div[data-testid="stDownloadButton"] button:hover {background:#1946bd;border-color:#1946bd;color:#fff;}
div[data-testid="stButton"] button[kind="primaryFormSubmit"], div[data-testid="stButton"] button[kind="primary"] {background:#2457d6;border-color:#2457d6;color:#fff;}
div[data-testid="stButton"] button[kind="primaryFormSubmit"]:hover, div[data-testid="stButton"] button[kind="primary"]:hover {background:#1946bd;border-color:#1946bd;color:#fff;}
div[data-testid="stExpander"] {border:1px solid #dfe6ec;border-radius:12px;background:rgba(255,255,255,.9);}
div[data-testid="stAlert"] {border-radius:10px;}
div[data-testid="stCaptionContainer"] p {color:#536b83!important;opacity:1;}
hr {border-color:#e8edf1;}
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


def load_kb_with_user_facts(parser: MiniHornParser):
    """Load the source KB plus durable facts added from the GUI."""
    kb = load_knowledge_base(ROOT)
    for expression in APP_STATE.list_facts():
        kb.add_fact(parser.parse_fact(expression))
    return kb


def make_ticket_triage_service(
    parser: MiniHornParser, observation_definitions: list[dict]
) -> TicketTriageService:
    """Create an isolated ticket KB seeded with reusable GUI facts."""
    kb = load_kb_with_user_facts(parser)
    return TicketTriageService(kb, {item["name"] for item in observation_definitions})


def render_triage_result(result: dict[str, Any], key_prefix: str) -> None:
    labels = {
        "TRIAGED": ("success", "Đã phân loại"),
        "NEEDS_INFORMATION": ("warning", "Cần thêm thông tin"),
        "UNCLASSIFIED": ("info", "Chưa khớp luật hiện có"),
        "INCOMPLETE": ("error", "Suy luận chưa hoàn tất"),
    }
    kind, message = labels.get(result["status"], ("info", result["status"]))
    getattr(st, kind)(
        f"{message} · {result['ticket_id']} · {result['device_id']} · "
        f"{result['strategy'].title()} Chaining"
    )
    metrics = st.columns(3)
    metrics[0].metric("Đội hỗ trợ", len(result["assignments"]))
    metrics[1].metric("Chẩn đoán", len(result["diagnoses"]))
    metrics[2].metric("Đề xuất", len(result["recommendations"]))
    with st.container(border=True):
        st.markdown("**Triệu chứng ghi nhận**")
        observations = result.get("observations", [])
        if observations:
            st.markdown("\n".join(f"- `{item}`" for item in observations))
        else:
            st.caption("Chưa ghi nhận triệu chứng.")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Nhóm phụ trách")
        if not result["assignments"]:
            st.caption("Chưa có rule phân loại.")
        for item in result["assignments"]:
            with st.expander(item["value"], expanded=True):
                st.write("Rules: " + (", ".join(item["used_rules"]) or "Không có"))
                st.write("Facts: " + (", ".join(item["used_facts"]) or "Không có"))
                proof_tree_view(item["proof_tree"])
    with right:
        st.markdown("#### Hành động đề xuất")
        if not result["recommendations"]:
            st.caption("Knowledge Base chưa chứng minh được hành động.")
        for item in result["recommendations"]:
            with st.expander(item["value"], expanded=True):
                st.write("Rules: " + (", ".join(item["used_rules"]) or "Không có"))
                st.write("Facts: " + (", ".join(item["used_facts"]) or "Không có"))
                proof_tree_view(item["proof_tree"])
    st.markdown("#### Chẩn đoán và thông tin cần bổ sung")
    if not result["diagnoses"]:
        st.caption("Không suy ra được chẩn đoán cụ thể từ các facts đã nhập.")
    for item in result["diagnoses"]:
        heading = f"Giả thuyết: {item['predicate']}" if item["hypothesis"] else item["predicate"]
        with st.expander(heading):
            st.write("Rules: " + (", ".join(item["used_rules"]) or "Fact trực tiếp"))
            st.write("Facts: " + (", ".join(item["used_facts"]) or "Không có"))
            proof_tree_view(item["proof_tree"])
    with st.expander("Metrics và trạng thái từng truy vấn"):
        st.json(result["execution"])
        st.json(result.get("query_results", []))
    _, download_col = st.columns([5, 1])
    with download_col:
        st.download_button(
            "Tải xuống kết quả",
            json.dumps(result, ensure_ascii=False, indent=2),
            file_name=f"{result['ticket_id']}_triage.json",
            mime="application/json",
            width="stretch",
            key=f"{key_prefix}_download",
        )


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

main_areas = [
    ("Dashboard", ":material/dashboard:"),
    ("Smart Ticket Triage", ":material/support_agent:"),
    ("Inference Playground", ":material/account_tree:"),
    ("Inference Replay & Explanation", ":material/history:"),
]
if st.session_state.get("main_area") not in {label for label, _ in main_areas}:
    st.session_state.main_area = "Dashboard"
with st.sidebar:
    st.markdown(
        "<div class='sidebar-brand'><div class='sidebar-brand-mark'>IT</div>"
        "<div><div class='sidebar-brand-name'>Helpdesk Agent</div>"
        "<div class='sidebar-brand-sub'>RULE-BASED SUPPORT</div></div></div>",
        unsafe_allow_html=True,
    )
    st.caption("WORKSPACE")
    for label, icon in main_areas:
        if st.button(
            label,
            key=f"main_nav_{label.lower().replace(' ', '_').replace('&', 'and')}",
            icon=icon,
            type="primary" if st.session_state.main_area == label else "secondary",
            width="stretch",
        ):
            st.session_state.main_area = label
            st.rerun()
area = st.session_state.main_area
area_descriptions = {
    "Dashboard": "Tình trạng Knowledge Base và hoạt động suy luận trong phiên hiện tại.",
    "Smart Ticket Triage": "Phân tích ticket, xem lịch sử và quản lý facts dùng lại.",
    "Inference Playground": "Chạy trực tiếp truy vấn Horn bằng Forward Chaining hoặc Backward Chaining.",
    "Inference Replay & Explanation": "Theo dõi từng bước suy luận, facts và rules làm căn cứ cho kết quả.",
}
st.markdown(
    f'<div class="hero"><h1>{area}</h1><p>{area_descriptions[area]}</p></div>',
    unsafe_allow_html=True,
)


if area == "Dashboard":
    st.subheader("Tổng quan hệ thống")
    st.caption("Tình trạng Knowledge Base và hoạt động suy luận trong phiên hiện tại.")
    status_text = f"Lỗi tải Knowledge Base: {kb_load_error}" if kb_load_error else None
    cols = st.columns(5)
    cols[0].metric("Predicates", len(predicate_data.get("predicates", [])))
    current_facts = set(fact_data.get("facts", [])) | set(APP_STATE.list_facts())
    cols[1].metric("Facts", len(current_facts))
    cols[2].metric("Rules", len(rule_data.get("rules", [])))
    cols[3].metric("Ticket đã xử lý", APP_STATE.ticket_run_count())
    system_status_class = "error" if kb_load_error else "online"
    system_status_title = "Có lỗi hệ thống" if kb_load_error else "Đang hoạt động"
    system_status_subtitle = "Knowledge Base chưa sẵn sàng" if kb_load_error else "Knowledge Base sẵn sàng"
    cols[4].markdown(
        f"<div class='system-status-card {system_status_class}'>"
        "<span class='system-status-dot'></span><div>"
        f"<div class='system-status-title'>{system_status_title}</div>"
        f"<div class='system-status-subtitle'>{system_status_subtitle}</div>"
        "</div></div>",
        unsafe_allow_html=True,
    )
    if status_text:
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
    parser, observation_definitions, _ = make_parser()
    unary_observations = [p for p in observation_definitions if p.get("arity") == 1]
    multi_observations = [p for p in observation_definitions if p.get("arity", 0) > 1]
    triage_sections = ["Phân tích ticket", "Lịch sử", "Quản trị KB"]
    if st.session_state.get("triage_section_selected") not in triage_sections:
        st.session_state.triage_section_selected = triage_sections[0]
    with st.container(key="triage_nav"):
        triage_columns = st.columns(3, gap="small")
        for index, section in enumerate(triage_sections):
            if triage_columns[index].button(
                section,
                key=f"triage_nav_{index}",
                type="primary" if st.session_state.triage_section_selected == section else "secondary",
                width="stretch",
            ):
                st.session_state.triage_section_selected = section
                st.rerun()
    triage_section = st.session_state.triage_section_selected
    if triage_section == "Phân tích ticket":
        st.caption("Nhập dữ liệu ticket, chọn observation đã xác nhận và chiến lược suy luận.")
        with st.form("ticket_triage_form", border=True):
            a, b, c = st.columns([1, 1, 1])
            a.text_input("Ticket ID (tự động cấp)", value=APP_STATE.next_ticket_id(), disabled=True)
            device_id = b.text_input("Device ID", value="PC01", placeholder="PC01")
            strategy = c.selectbox(
                "Chiến lược", ["backward", "forward"],
                format_func=lambda x: "Backward Chaining (SLD)" if x == "backward" else "Forward Chaining",
            )
            st.markdown("#### Triệu chứng")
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
                        multi_values[name] = [
                            fields[i].text_input(f"{name} · {arg_type}", key=f"triage_{name}_{i}").strip()
                            for i, arg_type in enumerate(arg_types)
                        ]
            submitted = st.form_submit_button("Phân tích ticket", type="primary", width="stretch")
        if submitted:
            st.session_state.triage_result = None
            if not device_id.strip():
                st.error("Cần nhập Device ID.")
            else:
                reserved_run_id = None
                try:
                    expressions = [f"{name}({device_id.strip()})" for name in selected_unary]
                    for name, values in multi_values.items():
                        if values and all(values):
                            expressions.append(f"{name}({device_id.strip()}, {', '.join(values)})")
                        elif any(values):
                            raise ValueError(f"Vui lòng điền đủ giá trị cho observation {name}.")
                    observations = [parser.parse_fact(expr) for expr in expressions]
                    ticket_id, reserved_run_id = APP_STATE.reserve_ticket_id(
                        device_id.strip(), strategy
                    )
                    triage = make_ticket_triage_service(parser, observation_definitions)
                    result = triage.triage(
                        ticket_id, device_id.strip(), observations, strategy=strategy
                    )
                    APP_STATE.complete_ticket(
                        reserved_run_id, result, [format_predicate(item) for item in observations]
                    )
                    st.session_state.triage_result = result
                    st.session_state.replay_step = 0
                    st.success(f"Đã phân tích và tự lưu ticket {ticket_id} cùng triệu chứng vào Lịch sử.")
                except Exception as exc:
                    if reserved_run_id is not None:
                        APP_STATE.fail_ticket(reserved_run_id, str(exc))
                    st.error(str(exc))
        if st.session_state.triage_result:
            render_triage_result(st.session_state.triage_result, "latest_triage")

    elif triage_section == "Lịch sử":
        history = APP_STATE.list_ticket_runs()
        if not history:
            st.info("Chưa có ticket nào trong lịch sử.")
        else:
            labels = {
                item["run_id"]: (
                    f"#{item['run_id']} · {item['ticket_id']} · {item['device_id']} · "
                    f"{item['strategy'].upper()} · {item['status']} · {item['created_at']}"
                )
                for item in history
            }
            history_select, rerun_button, reuse_button = st.columns(
                [5, 1.6, 1.5], vertical_alignment="bottom"
            )
            selected_run_id = history_select.selectbox(
                "Ticket đã lưu", list(labels), format_func=lambda run_id: labels[run_id],
                key="ticket_history_selection", width="stretch",
            )
            rerun_clicked = rerun_button.button(
                "Chạy lại ticket", type="primary", key="rerun_saved_ticket", width="stretch"
            )
            reuse_clicked = reuse_button.button(
                "Dùng kết quả", key="reuse_saved_result", width="stretch",
                help="Đưa kết quả đã lưu sang khu vực Inference Replay & Explanation.",
            )
            stored = APP_STATE.get_ticket_run(selected_run_id)
            if stored:
                st.caption(f"Ngày lưu: {stored['created_at']} · Trạng thái: {stored['status']}")
                if stored["status"] == "FAILED":
                    st.error(f"Ticket xử lý thất bại: {stored['result'].get('error', 'Không rõ nguyên nhân.')}")
                elif stored["status"] == "PROCESSING":
                    st.info("Ticket đang được xử lý.")
                elif rerun_clicked:
                    try:
                        observations = [parser.parse_fact(item) for item in stored["observations"]]
                        triage = make_ticket_triage_service(parser, observation_definitions)
                        rerun_result = triage.triage(
                            stored["ticket_id"], stored["device_id"], observations,
                            strategy=stored["strategy"],
                        )
                        APP_STATE.save_ticket_run(rerun_result)
                        st.session_state.triage_result = rerun_result
                        st.session_state.replay_step = 0
                        st.success("Đã chạy lại và lưu thành một bản ghi lịch sử mới.")
                        render_triage_result(rerun_result, f"rerun_{selected_run_id}")
                    except Exception as exc:
                        st.error(str(exc))
                elif reuse_clicked:
                    st.session_state.triage_result = stored["result"]
                    st.session_state.replay_step = 0
                    st.success("Đã chọn kết quả. Mở khu vực Inference Replay & Explanation để xem lại.")
                    render_triage_result(stored["result"], f"history_{selected_run_id}")
                else:
                    render_triage_result(stored["result"], f"history_{selected_run_id}")

    elif triage_section == "Quản trị KB":
        kb_interface = st.segmented_control(
            "Giao diện Knowledge Base", ["KB người dùng", "KB Admin"],
            default="KB người dùng", label_visibility="collapsed", width="stretch",
            key="kb_interface_mode",
        )
        if kb_interface == "KB người dùng":
            st.caption(
                "Gửi fact để quản trị viên xem xét. Triệu chứng ticket cũng tự động xuất hiện trong danh sách này."
            )
            fact_form_col, fact_count_col = st.columns([3.5, 1], gap="large", vertical_alignment="center")
            with fact_form_col:
                with st.form("reusable_fact_form", border=True):
                    fact_expression = st.text_input(
                        "Fact ground", placeholder="DNSLookupFailed(PC06)",
                        help="Nhập predicate có sẵn trong vocabulary, chỉ dùng constants, không dùng biến.",
                    )
                    add_fact_submitted = st.form_submit_button("Lưu fact", type="primary")
            if add_fact_submitted:
                try:
                    fact = parser.parse_fact(fact_expression.strip())
                    if not fact.is_ground:
                        raise ValueError("Fact phải ground, không được chứa biến.")
                    canonical_fact = format_predicate(fact)
                    was_added = APP_STATE.submit_fact(canonical_fact)
                    if was_added:
                        st.success(f"Đã gửi fact để chờ duyệt: {canonical_fact}. Fact chưa được dùng trong suy luận.")
                    else:
                        st.info(f"Fact này đã được gửi hoặc đã tồn tại với trạng thái khác: {canonical_fact}")
                except Exception as exc:
                    st.error(str(exc))
            with fact_count_col:
                fact_counts = APP_STATE.fact_status_counts()
                st.markdown(
                    "<div class='fact-count-card'>"
                    f"<div class='fact-count-item total'><span>Tổng đã gửi</span><span class='fact-count-value'>{fact_counts['total']}</span></div>"
                    f"<div class='fact-count-item'><span>Được duyệt</span><span class='fact-count-value'>{fact_counts['approved']}</span></div>"
                    f"<div class='fact-count-item'><span>Chờ duyệt</span><span class='fact-count-value'>{fact_counts['pending']}</span></div>"
                    f"<div class='fact-count-item'><span>Bị từ chối</span><span class='fact-count-value'>{fact_counts['rejected']}</span></div>"
                    "</div>",
                    unsafe_allow_html=True,
                )
            submitted_facts = APP_STATE.list_submitted_facts()
            if submitted_facts:
                status_labels = {"PENDING": "Chờ duyệt", "APPROVED": "Được duyệt", "REJECTED": "Bị từ chối"}
                st.markdown("#### Danh sách Facts đã gửi")
                st.dataframe(
                    [{
                        "Fact": item["fact"],
                        "Nguồn": ", ".join(item["source_ticket_ids"]) or "Nhập thủ công",
                        "Gửi lúc": item["created_at"],
                        "Trạng thái": status_labels.get(item["status"], item["status"]),
                        "Lý do từ chối": item["rejection_reason"],
                    } for item in submitted_facts],
                    use_container_width=True, hide_index=True,
                )
            else:
                st.info("Chưa có fact nào được gửi.")
        else:
            st.caption("Duyệt facts gửi bởi người dùng và observations thu thập từ ticket trước khi đưa vào KB dùng chung.")
            review_notice = st.session_state.pop("fact_review_notice", None)
            if review_notice:
                st.success(review_notice)
            pending_facts = APP_STATE.list_pending_facts()
            if pending_facts:
                st.markdown("#### Facts chờ duyệt")
                reject_target = st.session_state.get("kb_reject_target")
                for index, item in enumerate(pending_facts):
                    fact_col, source_col, approve_col, reject_col = st.columns(
                        [4, 2.1, 1, 1], vertical_alignment="center"
                    )
                    fact_col.markdown(f"`{item['fact']}`")
                    sources = item["source_ticket_ids"]
                    source_col.caption("Nguồn: " + (", ".join(sources) if sources else "Nhập thủ công"))
                    if approve_col.button(
                        "Duyệt", type="primary", key=f"approve_fact_{index}", width="stretch"
                    ):
                        if APP_STATE.approve_fact(item["fact"]):
                            st.session_state.fact_review_notice = f"Đã duyệt fact {item['fact']}; fact sẽ được dùng trong suy luận tiếp theo."
                            st.session_state.pop("kb_reject_target", None)
                            st.rerun()
                    if reject_col.button(
                        "Từ chối", key=f"reject_fact_{index}", width="stretch"
                    ):
                        st.session_state.kb_reject_target = item["fact"]
                        st.rerun()
                    if reject_target == item["fact"]:
                        reason = st.text_area(
                            "Nguyên nhân từ chối", key=f"reject_reason_{index}",
                            placeholder="Nêu lý do fact không phù hợp hoặc chưa đủ căn cứ.",
                        )
                        confirm_col, cancel_col = st.columns([1, 1])
                        if confirm_col.button("Xác nhận từ chối", key=f"confirm_reject_{index}"):
                            try:
                                if APP_STATE.reject_fact(item["fact"], reason):
                                    st.session_state.fact_review_notice = f"Đã từ chối fact {item['fact']}."
                                    st.session_state.pop("kb_reject_target", None)
                                    st.rerun()
                            except ValueError as exc:
                                st.error(str(exc))
                        if cancel_col.button("Hủy", key=f"cancel_reject_{index}"):
                            st.session_state.pop("kb_reject_target", None)
                            st.rerun()
                    st.divider()
            else:
                st.info("Chưa có fact nào chờ duyệt.")

            managed_facts = APP_STATE.list_managed_facts()
            if managed_facts:
                st.markdown("#### Facts đã duyệt và đang dùng")
                with st.container(border=True):
                    fact_header, source_header, action_header = st.columns([5, 2.1, 1])
                    fact_header.markdown("**Fact**")
                    source_header.markdown("**Nguồn**")
                    action_header.markdown("**Thao tác**")
                    st.divider()
                    for index, item in enumerate(managed_facts):
                        fact_col, source_col, remove_col = st.columns(
                            [5, 2.1, 1], vertical_alignment="center"
                        )
                        fact_col.markdown(f"`{item['fact']}`")
                        source_col.caption(", ".join(item["source_ticket_ids"]) or "Nhập thủ công")
                        if remove_col.button("Xóa", key=f"remove_approved_fact_{index}", width="stretch"):
                            if APP_STATE.remove_managed_fact(item["fact"]):
                                st.session_state.fact_review_notice = f"Đã xóa fact {item['fact']} khỏi KB dùng chung."
                                st.rerun()
                        if index < len(managed_facts) - 1:
                            st.divider()

            rejected_facts = APP_STATE.list_rejected_facts()
            if rejected_facts:
                with st.expander("Facts đã bị từ chối"):
                    st.dataframe(
                        [{"Fact": item["fact"], "Nguồn": ", ".join(item["source_ticket_ids"]) or "Nhập thủ công",
                          "Gửi lúc": item["created_at"], "Nguyên nhân từ chối": item["rejection_reason"]}
                         for item in rejected_facts],
                        use_container_width=True, hide_index=True,
                    )


elif area == "Inference Playground":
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
                service = QueryService(load_kb_with_user_facts(parser))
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
