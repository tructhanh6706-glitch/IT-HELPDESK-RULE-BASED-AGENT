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
from core.knowledge_base import KnowledgeBase
from explanation.proof_tree import format_predicate
from parser.parser import MiniHornParser
from services.knowledge_base_service import load_knowledge_base
from services.query_service import QueryService
from services.ticket_history_store import TicketHistoryStore
from services.ticket_triage_service import TicketTriageService

HISTORY_STORE = TicketHistoryStore(ROOT / "data" / "ticket_history.sqlite3")

st.set_page_config(page_title="Helpdesk Agent", page_icon="🛠️", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
:root {--ink:#172b43;--muted:#66788c;--navy:#173b5e;--blue:#2457d6;--line:#dbe4ee;--surface:#fff;}
html,body,[class*="css"] {font-family:"Segoe UI",Inter,ui-sans-serif,system-ui,sans-serif;color:var(--ink);}
.stApp {background:#f4f7fb;}
.block-container {max-width:1440px;padding:1.55rem 2.5rem 3.5rem;}
.top-brand {display:flex;align-items:center;gap:.75rem;padding:.7rem .35rem 1.15rem;border-bottom:1px solid #e1e7ee;margin-bottom:1.25rem;}
.brand-lockup {display:flex;align-items:center;gap:.7rem;}
.brand-icon {width:36px;height:36px;display:grid;place-items:center;border-radius:8px;background:#2457d6;color:#fff;font-weight:750;font-size:.8rem;letter-spacing:.04em;}
.brand-name {font-size:.9rem;font-weight:700;color:#1d2939;line-height:1.1;}
.brand-subtitle {font-size:.62rem;color:#7b8796;letter-spacing:.1em;font-weight:650;margin-top:.22rem;}
.environment-pill {border:1px solid #dce4ec;border-radius:20px;padding:.3rem .65rem;color:#65758a;background:#fff;font-size:.68rem;font-weight:650;letter-spacing:.04em;}
.environment-pill:before {content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#2457d6;margin:0 .4rem .05rem 0;}
.hero {padding:1.8rem 2.25rem;background:#2457d6;border-radius:0 0 16px 16px;margin:0 0 1.7rem;box-shadow:0 10px 24px rgba(36,87,214,.12);}
.hero-kicker {display:block;margin-bottom:.65rem;color:#e0eaff;font-size:.64rem;font-weight:700;letter-spacing:.13em;}
.hero h1 {font-size:2.05rem;font-weight:750;letter-spacing:-.035em;color:#fff;margin:0 0 .5rem;}
.hero p {color:#eef3ff;margin:0;font-size:1rem;line-height:1.55;max-width:900px;}
div[data-testid="stSidebar"] {background:#fff;border-right:1px solid #dce4ed;}
section[data-testid="stSidebar"] {min-width:290px!important;}
div[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#65758a;}
div[data-testid="stSidebar"] [data-testid="stButton"] button {justify-content:flex-start;text-align:left;padding-left:.85rem;}
div[data-testid="stSidebar"] [data-testid="stButton"] button p {text-align:left;}
.workspace-nav {display:flex;align-items:center;justify-content:flex-start;gap:.8rem;width:100%;box-sizing:border-box;margin:.2rem 0;padding:.72rem .85rem;border:1px solid transparent;border-radius:9px;color:#36536f!important;text-decoration:none!important;font-size:.92rem;font-weight:500;line-height:1.35;transition:background .15s ease,border-color .15s ease,color .15s ease;}
.workspace-nav:hover {background:#f3f6fb;border-color:#e2eaf4;color:#194fba!important;}
.workspace-nav.active {background:#2457d6;border-color:#2457d6;color:#fff!important;font-weight:700;}
.workspace-nav .nav-icon {display:inline-flex;align-items:center;justify-content:flex-start;width:1.2rem;flex:0 0 1.2rem;color:inherit;font-size:1rem;}
.st-key-ticket_section [role="radiogroup"] {border:1px solid #dce4ed;border-radius:8px;background:#fff;padding:.3rem;}
h2,h3 {color:#1d3550;letter-spacing:-.025em;}
div[data-testid="stSubheader"] {padding-top:.15rem;font-weight:680;}
div[data-testid="stMetric"] {border:1px solid #d8e2ec;border-top:3px solid #2457d6;border-radius:14px;padding:16px 18px;background:#fff;min-height:112px;box-shadow:0 6px 18px rgba(35,68,106,.06);}
div[data-testid="stMetric"] label {color:#58718a;font-weight:650;font-size:.82rem;}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {color:#193653;font-weight:760;font-size:1.9rem;}
.strategy-card {height:100%;min-height:190px;padding:1.35rem 1.45rem;border:1px solid #d9e3ef;border-radius:12px;background:#fff;box-shadow:0 5px 16px rgba(28,58,91,.035);}
.strategy-card.fc,.strategy-card.bc {border-top:3px solid #2457d6;}
.strategy-card .eyebrow {font-size:.65rem;text-transform:uppercase;letter-spacing:.1em;font-weight:700;color:#718196;margin-bottom:.5rem;}
.strategy-card h3 {font-size:1.08rem;margin:0 0 .5rem;color:#27394b;}
.strategy-card p {line-height:1.6;color:#5f6f82;margin:0;font-size:.9rem;}
.status-card {height:100%;min-height:112px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start;gap:.4rem;padding:16px 18px;border:1px solid #2457d6;border-radius:14px;background:#2457d6;box-shadow:0 8px 20px rgba(36,87,214,.16);}
.status-label {font-weight:600;color:#fff;font-size:.82rem;}
.status-value {display:flex;align-items:center;gap:.55rem;color:#fff;font-size:1.9rem;font-weight:760;line-height:1.2;letter-spacing:-.025em;}
.status-dot {width:9px;height:9px;flex:0 0 9px;border-radius:50%;background:#fff;box-shadow:0 0 0 4px rgba(255,255,255,.17);}
.status-card.error {background:#b54742;border-color:#b54742;box-shadow:0 8px 20px rgba(181,71,66,.14);}
.status-card.error .status-dot {background:#fff;box-shadow:0 0 0 4px rgba(255,255,255,.17);}
.status-card.error .status-value {color:#fff;font-size:1.45rem;}
div[data-testid="stForm"] {background:#fff;border:1px solid #d9e3ef;border-radius:12px;padding:1.25rem 1.35rem;box-shadow:0 5px 16px rgba(28,58,91,.035);}
div[data-testid="stTextInput"] input,div[data-testid="stTextArea"] textarea,
div[data-testid="stSelectbox"] [data-baseweb="select"]>div,
div[data-testid="stMultiSelect"] [data-baseweb="select"]>div {border-radius:7px!important;border-color:#cfd8e3!important;background:#fff!important;}
div[data-testid="stTextInput"] label p,div[data-testid="stSelectbox"] label p {font-size:.82rem;font-weight:600;color:#34465a;}
div[data-testid="stCheckbox"] label p {color:#45566b;font-size:.87rem;}
div[data-testid="stCheckbox"] label p {white-space:normal;overflow:visible;line-height:1.45;}
div[data-testid="stButton"] button,div[data-testid="stDownloadButton"] button {border-radius:7px;border:1px solid #cbd5e1;background:#fff;color:#334155;font-weight:600;min-height:39px;}
div[data-testid="stButton"] button:hover,div[data-testid="stDownloadButton"] button:hover {border-color:#94a3b8;color:#1e3a5f;background:#f8fafc;}
div[data-testid="stButton"] button[kind="primaryFormSubmit"],div[data-testid="stButton"] button[kind="primary"] {background:#2457d6;border-color:#2457d6;color:#fff;box-shadow:none;}
div[data-testid="stButton"] button[kind="primaryFormSubmit"]:hover,div[data-testid="stButton"] button[kind="primary"]:hover {background:#1946bd;border-color:#1946bd;color:#fff;}
div[data-testid="stExpander"] {border:1px solid #d9e3ef;border-radius:10px;background:#fff;}
div[data-testid="stAlert"] {border-radius:8px;}
div[data-testid="stCaptionContainer"] p {color:#65758a!important;opacity:1;font-size:.79rem;}
.ticket-id-card {border:1px solid #dce4ed;border-radius:7px;background:#f7f9fb;padding:.42rem .7rem;min-height:2.55rem;}
.ticket-id-label {font-size:.64rem;color:#718096;letter-spacing:.06em;text-transform:uppercase;font-weight:700;}
.ticket-id-value {font-size:.94rem;font-weight:700;color:#183650;margin-top:.08rem;}
div[data-testid="stDataFrame"] {border:1px solid #e0e6ed;border-radius:8px;overflow:hidden;}
hr {border-color:#e7ecf2;}
@media (max-width:1100px) {.block-container {padding:1.2rem 1.35rem 2.5rem;}.block-container [data-testid="stHorizontalBlock"] {flex-wrap:wrap!important;gap:1rem!important;}.block-container [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {min-width:min(100%,220px)!important;flex:1 1 220px!important;}}
.st-key-ticket_section_nav [data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;gap:.45rem!important;}
.st-key-ticket_section_nav [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {min-width:0!important;flex:1 1 0!important;}
@media (max-width:700px) {section[data-testid="stSidebar"] {min-width:unset!important;}.block-container {padding:1rem 1rem 2rem;}.hero {padding:1.25rem 1.3rem;}.hero h1 {font-size:1.55rem;}.environment-pill {font-size:.6rem;}}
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


@st.cache_data
def predicate_definitions() -> dict[str, dict]:
    return {
        item.get("name"): item
        for item in read_kb_payloads()[0].get("predicates", [])
        if item.get("name")
    }


def load_working_knowledge_base(parser: MiniHornParser, exclude_predicates: set[str] | None = None):
    """Load base JSON plus only reusable facts that a user explicitly approved."""
    excluded = exclude_predicates or set()
    source_kb = load_knowledge_base(ROOT)
    kb = source_kb
    if excluded:
        kb = KnowledgeBase(source_kb.vocabulary)
        for rule in source_kb.rules:
            kb.add_rule(rule)
        for fact in source_kb.facts:
            if fact.name not in excluded:
                kb.add_fact(fact)
    for expression in HISTORY_STORE.list_facts():
        fact = parser.parse_fact(expression)
        if fact.name not in excluded:
            kb.add_fact(fact)
    return kb


OBSERVATION_CONTRADICTIONS = {
    "WifiAssociated": "WifiDisconnected",
    "WifiDisconnected": "WifiAssociated",
    "GatewayReachable": "GatewayUnreachable",
    "GatewayUnreachable": "GatewayReachable",
}


def ticket_fact_context(parser: MiniHornParser, observations: list[str], base_facts: list[str],
                        approved_facts: list[str], ticket_id: str, device_id: str) -> tuple[dict, list[dict]]:
    """Map proof leaves to their source and detect direct conflicts with existing KB facts."""
    def canonical(expressions: list[str]) -> set[str]:
        return {format_predicate(parser.parse_fact(expression)) for expression in expressions}

    current = canonical(observations)
    current.add(f"Ticket({ticket_id}, {device_id})")
    base = canonical(base_facts)
    approved = canonical(approved_facts)
    sources: dict[str, list[str]] = {}
    for expression in base | approved | current:
        labels = []
        if expression in base:
            labels.append("KB nền")
        if expression in approved:
            labels.append("fact đã duyệt dùng lại")
        if expression in current:
            labels.append("ticket hiện tại")
        sources[expression] = labels

    existing = base | approved
    conflicts = []
    for expression in canonical(observations):
        submitted = parser.parse_fact(expression)
        opposite_name = OBSERVATION_CONTRADICTIONS.get(submitted.name)
        if not opposite_name:
            continue
        for existing_expression in sorted(existing):
            prior = parser.parse_fact(existing_expression)
            if prior.name == opposite_name and prior.args == submitted.args:
                prior_sources = []
                if existing_expression in base:
                    prior_sources.append("KB nền")
                if existing_expression in approved:
                    prior_sources.append("facts đã duyệt dùng lại")
                conflicts.append({
                    "ticket_observation": expression,
                    "existing_fact": existing_expression,
                    "existing_sources": prior_sources,
                })
    return sources, conflicts


def render_fact_evidence(item: dict) -> None:
    facts = item.get("used_facts", [])
    if not facts:
        st.write("Facts: Không có")
        return
    st.markdown("**Facts và nguồn dữ liệu**")
    sources = item.get("fact_sources", {})
    for expression in facts:
        labels = sources.get(expression) or ["KB hiện tại"]
        st.markdown(f"- `{expression}` — {', '.join(labels)}")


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


PREDICATE_TITLES = {
    "SuspectGatewayIssue": "Nghi ngờ sự cố Gateway",
    "RequireGatewayInspection": "Cần kiểm tra Gateway",
    "SuspectDNSIssue": "Nghi ngờ sự cố DNS",
    "RequireDNSCheck": "Cần kiểm tra DNS",
    "SuspectWiFiIssue": "Nghi ngờ sự cố Wi-Fi",
    "RequireWiFiReconnect": "Cần kết nối lại Wi-Fi",
    "SuspectNetworkTimeoutIssue": "Nghi ngờ sự cố timeout mạng",
    "RequireNetworkStabilityCheck": "Cần kiểm tra độ ổn định mạng",
    "SuspectNetworkConfigurationIssue": "Nghi ngờ cấu hình mạng có mâu thuẫn",
    "NeedMoreGatewayData": "Cần bổ sung thông tin Gateway",
}
TEAM_TITLES = {
    "NetworkTeam": "Nhóm hỗ trợ mạng",
    "WirelessTeam": "Nhóm hỗ trợ Wi-Fi",
}
ACTION_DETAILS = {
    "RestartRouter": (
        "Khởi động lại router theo quy trình hỗ trợ của đơn vị, sau đó kiểm tra lại kết nối.",
    ),
    "CheckDNSSettings": (
        "Kiểm tra DNS server thiết bị đang dùng và thử phân giải lại tên miền.",
    ),
    "ReconnectWiFi": (
        "Kết nối lại thiết bị vào mạng Wi-Fi rồi kiểm tra trạng thái Internet.",
    ),
    "CheckNetworkStability": (
        "Kiểm tra độ ổn định đường truyền tới máy chủ bị timeout và theo dõi lại kết nối.",
    ),
    "CollectGatewayDiagnostics": (
        "Thu thập thông tin và kiểm tra lại trạng thái Gateway để làm rõ dữ liệu đang mâu thuẫn.",
    ),
    "CollectGatewayData": (
        "Bổ sung địa chỉ và thông tin Gateway vào ticket trước khi chẩn đoán tiếp.",
    ),
}
RULE_EXPLANATIONS = {
    "R01": "Không có Internet, Wi-Fi đã kết nối và Gateway không truy cập được; hệ thống suy ra giả thuyết sự cố Gateway.",
    "R02": "Khi có giả thuyết sự cố Gateway, hệ thống yêu cầu kiểm tra Gateway.",
    "R03": "Khi cần kiểm tra Gateway, hệ thống đề xuất khởi động lại router.",
    "R04": "Khi ticket có giả thuyết sự cố Gateway, hệ thống chuyển ticket cho nhóm hỗ trợ mạng.",
    "R05": "Không có Internet cùng với lỗi phân giải DNS tạo thành giả thuyết sự cố DNS.",
    "R06": "Khi có giả thuyết sự cố DNS, hệ thống yêu cầu kiểm tra cấu hình DNS.",
    "R07": "Khi cần kiểm tra DNS, hệ thống đề xuất kiểm tra cài đặt DNS.",
    "R08": "Khi ticket có giả thuyết sự cố DNS, hệ thống chuyển ticket cho nhóm hỗ trợ mạng.",
    "R09": "Không có Internet đồng thời Wi-Fi bị ngắt kết nối tạo thành giả thuyết sự cố Wi-Fi.",
    "R10": "Khi có giả thuyết sự cố Wi-Fi, hệ thống yêu cầu kết nối lại Wi-Fi.",
    "R11": "Khi cần kết nối lại Wi-Fi, hệ thống đề xuất thực hiện kết nối lại.",
    "R12": "Khi ticket có giả thuyết sự cố Wi-Fi, hệ thống chuyển ticket cho nhóm hỗ trợ Wi-Fi.",
    "R13": "Thiết bị bị timeout khi kết nối tới máy chủ và Gateway không truy cập được; hệ thống suy ra giả thuyết sự cố timeout mạng.",
    "R14": "Khi có giả thuyết sự cố timeout mạng, hệ thống yêu cầu kiểm tra độ ổn định mạng.",
    "R15": "Khi cần kiểm tra độ ổn định mạng, hệ thống đề xuất kiểm tra đường truyền.",
    "R16": "Cả GatewayReachable và GatewayUnreachable đều được ghi nhận; hệ thống đánh dấu dữ liệu có mâu thuẫn và nghi ngờ cấu hình mạng.",
    "R17": "Khi có giả thuyết cấu hình mạng mâu thuẫn, hệ thống đề xuất thu thập chẩn đoán Gateway.",
    "R18": "Ticket thiếu dữ liệu Gateway và thiết bị không có Internet; hệ thống xác định cần bổ sung thông tin Gateway.",
    "R19": "Khi thiếu dữ liệu Gateway, hệ thống đề xuất thu thập thông tin đó trước khi chẩn đoán tiếp.",
    "R20": "Khi ticket có giả thuyết cấu hình mạng mâu thuẫn, hệ thống chuyển ticket cho nhóm hỗ trợ mạng.",
}


def humanize_expression(expression: str) -> str:
    """Explain a grounded Horn literal using the vocabulary's descriptions."""
    import re

    match = re.fullmatch(r"\s*([A-Za-z][A-Za-z0-9_]*)\((.*)\)\s*", expression)
    if not match:
        return expression
    name, raw_args = match.groups()
    args = [part.strip().strip("\"'") for part in raw_args.split(",")]
    definition = predicate_definitions().get(name, {})
    argument_types = definition.get("argument_types", [])

    def readable_argument(index: int) -> tuple[str, bool]:
        if index >= len(args):
            return "", False
        value = args[index]
        kind = argument_types[index] if index < len(argument_types) else ""
        if value.startswith("?__p06_"):
            return {
                "DeviceID": "thiết bị đang xét", "HostID": "máy chủ đang xét",
                "TicketID": "ticket đang xét", "Team": "nhóm hỗ trợ đang xét",
                "Action": "hành động đang xét",
            }.get(kind, "đối tượng đang xét"), True
        if value.startswith("?"):
            return {
                "DeviceID": "thiết bị nào", "HostID": "máy chủ nào",
                "TicketID": "ticket nào", "Team": "nhóm nào", "Action": "hành động nào",
            }.get(kind, "giá trị nào"), True
        if kind == "Team":
            return TEAM_TITLES.get(value, value), False
        if kind == "Action":
            return action_title(value), False
        return value, False

    first, _ = readable_argument(0)
    second, second_variable = readable_argument(1)
    if name == "Recommend" and second_variable:
        return f"Cần đề xuất hành động nào cho thiết bị {first}?"
    if name == "Flag" and second_variable:
        return f"Ticket {first} được chuyển cho nhóm hỗ trợ nào?"
    if name == "Ticket" and second_variable:
        return f"Ticket {first} thuộc về thiết bị nào?"
    templates = {
        "NoInternet": f"Thiết bị {first} không truy cập được Internet.",
        "WifiAssociated": f"Thiết bị {first} đã kết nối với Wi-Fi.",
        "WifiDisconnected": f"Thiết bị {first} đang mất kết nối Wi-Fi.",
        "GatewayUnreachable": f"Thiết bị {first} không truy cập được Gateway.",
        "GatewayReachable": f"Thiết bị {first} truy cập được Gateway.",
        "DNSLookupFailed": f"Thiết bị {first} không phân giải được DNS.",
        "NetworkTimeout": f"Kết nối từ thiết bị {first} tới máy chủ {second or '(chưa rõ)'} bị timeout.",
        "HasValidIP": f"Thiết bị {first} được ghi nhận có địa chỉ IP hợp lệ.",
        "IPAssigned": f"Địa chỉ {second or '(chưa rõ)'} được ghi nhận đã gán cho thiết bị {first}.",
        "UsesDNS": f"Thiết bị {first} được ghi nhận đang dùng DNS server {second or '(chưa rõ)'}.",
        "MissingGatewayData": f"Ticket của thiết bị {first} đang thiếu thông tin Gateway.",
        "Ticket": f"Ticket {first} được ghi nhận cho thiết bị {args[1] if len(args) > 1 else '(chưa rõ)'}.",
        "SuspectGatewayIssue": f"Các dấu hiệu trên thiết bị {first} phù hợp với giả thuyết sự cố Gateway.",
        "RequireGatewayInspection": f"Cần kiểm tra Gateway của thiết bị {first}.",
        "SuspectDNSIssue": f"Các dấu hiệu trên thiết bị {first} phù hợp với giả thuyết sự cố DNS.",
        "RequireDNSCheck": f"Cần kiểm tra cấu hình DNS của thiết bị {first}.",
        "SuspectWiFiIssue": f"Các dấu hiệu trên thiết bị {first} phù hợp với giả thuyết sự cố Wi-Fi.",
        "RequireWiFiReconnect": f"Thiết bị {first} cần được kết nối lại Wi-Fi.",
        "SuspectNetworkTimeoutIssue": f"Các dấu hiệu trên thiết bị {first} phù hợp với giả thuyết sự cố timeout mạng.",
        "RequireNetworkStabilityCheck": f"Cần kiểm tra độ ổn định mạng của thiết bị {first}.",
        "SuspectNetworkConfigurationIssue": f"Dữ liệu Gateway của thiết bị {first} có mâu thuẫn; cần kiểm tra cấu hình mạng.",
        "NeedMoreGatewayData": f"Cần bổ sung thông tin Gateway cho thiết bị {first}.",
        "Recommend": f"Hệ thống đề xuất cho thiết bị {first}: {second or 'bước xử lý phù hợp'}.",
        "Flag": f"Ticket {first} được chuyển cho {second or 'nhóm hỗ trợ phù hợp'}.",
    }
    if name in templates:
        return templates[name]
    description = definition.get("description") or PREDICATE_TITLES.get(name) or name
    contexts = []
    for index, value in enumerate(args):
        kind = argument_types[index] if index < len(argument_types) else ""
        if kind == "DeviceID":
            contexts.append(f"thiết bị {value}")
        elif kind == "TicketID":
            contexts.append(f"ticket {value}")
        elif kind == "HostID":
            contexts.append(f"máy chủ {value}")
        elif kind == "IPAddressID":
            contexts.append(f"địa chỉ IP {value}")
        elif kind == "DNSServerID":
            contexts.append(f"DNS server {value}")
        elif kind == "Team":
            contexts.append(TEAM_TITLES.get(value, value))
        elif kind == "Action":
            contexts.append(action_title(value))
        else:
            contexts.append(value)
    if contexts:
        return f"{description} Đối tượng liên quan: {', '.join(contexts)}."
    return f"{description}."


def proof_rule_explanations(node: dict[str, Any]) -> list[str]:
    """Return plain-language rule reasons in premise-to-conclusion order."""
    ordered: list[str] = []
    seen: set[str] = set()

    def visit(current: dict[str, Any]) -> None:
        for child in current.get("children", []):
            visit(child)
        rule_id = current.get("rule_id")
        if rule_id and rule_id not in seen:
            seen.add(rule_id)
            ordered.append(RULE_EXPLANATIONS.get(rule_id, f"Hệ thống áp dụng luật {rule_id}."))

    if node:
        visit(node)
    return ordered


def render_rule_explanation(node: dict[str, Any], fact_sources: dict[str, list[str]] | None = None,
                            used_facts: list[str] | None = None) -> None:
    explanations = proof_rule_explanations(node)
    if explanations:
        st.markdown("**Vì sao hệ thống đưa ra kết quả này?**")
        for explanation in explanations:
            st.markdown(f"- {explanation}")
    else:
        st.info("Kết quả khớp trực tiếp với dữ liệu đã biết, không cần suy ra qua rule.")
    if fact_sources and used_facts:
        groups: dict[str, list[str]] = {}
        for expression in used_facts:
            for source in fact_sources.get(expression, ["KB hiện tại"]):
                groups.setdefault(source, []).append(humanize_expression(expression))
        source_labels = {
            "ticket hiện tại": "Dấu hiệu ticket này",
            "KB nền": "Tri thức nền",
            "fact đã duyệt dùng lại": "Facts đã duyệt dùng lại",
        }
        st.caption("Nguồn bằng chứng: " + " · ".join(
            f"{source_labels.get(source, source)}: {', '.join(expressions)}"
            for source, expressions in groups.items()
        ))


def action_title(action: str) -> str:
    return {
        "RestartRouter": "Khởi động lại router",
        "CheckDNSSettings": "Kiểm tra cài đặt DNS",
        "ReconnectWiFi": "Kết nối lại Wi-Fi",
        "CheckNetworkStability": "Kiểm tra độ ổn định mạng",
        "CollectGatewayDiagnostics": "Thu thập chẩn đoán Gateway",
        "CollectGatewayData": "Bổ sung dữ liệu Gateway",
    }.get(action, action)


def render_ticket_explanation(result: dict[str, Any]) -> None:
    """Render a readable overview of a saved or newly analyzed ticket."""
    status_text = {
        "TRIAGED": "Đã tìm thấy kết luận, giả thuyết hoặc bước xử lý được luật hỗ trợ.",
        "NEEDS_INFORMATION": "Ticket còn thiếu dữ liệu cần thiết để suy luận tiếp.",
        "UNCLASSIFIED": "Với dữ liệu hiện có, chưa có luật nào phân loại được ticket.",
        "INCOMPLETE": "Suy luận dừng do chạm giới hạn tài nguyên; kết quả có thể chưa đầy đủ.",
    }.get(result.get("status"), "Đây là kết quả suy luận trên Knowledge Base hiện tại.")
    st.markdown("#### Diễn giải dễ hiểu")
    st.write(f"Ticket {result.get('ticket_id')} của thiết bị {result.get('device_id')}: {status_text}")
    observations = result.get("submitted_observations", result.get("observations", []))
    if observations:
        st.markdown("**Dấu hiệu đã nhập**")
        for expression in observations:
            st.markdown(f"- {humanize_expression(expression)}")
    if result.get("diagnoses"):
        st.markdown("**Các giả thuyết / thông tin cần bổ sung**")
        for diagnosis in result["diagnoses"]:
            name = diagnosis.get("predicate", "")
            title = PREDICATE_TITLES.get(name, name)
            device_id = result.get("device_id", "")
            conclusion = humanize_expression(f"{name}({device_id})")
            if diagnosis.get("hypothesis"):
                st.markdown(
                    f"- **{title}:** {conclusion} Đây là giả thuyết theo dữ liệu hiện có, "
                    "không phải nguyên nhân đã xác nhận."
                )
            else:
                st.markdown(f"- **{title}:** {conclusion}")
            render_rule_explanation(
                diagnosis.get("proof_tree", {}), diagnosis.get("fact_sources"),
                diagnosis.get("used_facts"),
            )
    if result.get("assignments"):
        for assignment in result["assignments"]:
            team = assignment.get("value", "")
            st.write(
                f"Ticket được chuyển cho **{TEAM_TITLES.get(team, team)}** ({team}) "
                "vì các triệu chứng và rule phân loại phù hợp."
            )
            render_rule_explanation(
                assignment.get("proof_tree", {}), assignment.get("fact_sources"),
                assignment.get("used_facts"),
            )
    if result.get("recommendations"):
        st.markdown("**Hướng xử lý được đề xuất**")
        for recommendation in result["recommendations"]:
            action = recommendation.get("value", "")
            details = ACTION_DETAILS.get(action, ("Trao đổi với nhóm hỗ trợ để chọn bước xử lý phù hợp.",))[0]
            st.markdown(f"- **{action_title(action)}:** {details}")
            for reason in proof_rule_explanations(recommendation.get("proof_tree", {})):
                st.caption(reason)
    st.caption("Kết quả là suy luận theo dữ liệu đã nhập và Knowledge Base hiện tại; khuyến nghị chưa được thực thi.")


def explain_trace_event(event: dict[str, Any]) -> str:
    event_type = event.get("event", "EVENT")
    outcome = event.get("outcome", "")
    event_text = {
        "RULE_CANDIDATE": "Hệ thống đang thử một luật để xem liệu luật đó có thể chứng minh mục tiêu hay không.",
        "FACT_CANDIDATE": "Hệ thống đang so khớp mục tiêu với các facts đã biết.",
        "FACT_MATCH": "Tìm thấy fact phù hợp với mục tiêu.",
        "RULE_APPLIED": "Điều kiện của luật được thỏa mãn và hệ thống suy ra kết luận mới.",
        "FACT_DERIVED": "Các điều kiện của luật đã được chứng minh và kết luận mới được thêm vào tập facts.",
        "RULE_BRANCH": "Hệ thống đã kiểm tra một nhánh luật để chứng minh mục tiêu.",
        "rule_attempt": "Hệ thống đã thử luật này với các dữ liệu hiện tại.",
        "backtrack": "Nhánh vừa thử không đủ bằng chứng, nên hệ thống quay lại thử hướng khác.",
        "answer": "Hệ thống tìm được một câu trả lời cho truy vấn.",
        "finished": "Đã kết thúc lượt tìm kiếm cho truy vấn này.",
        "RULE_REJECTED": "Luật này không áp dụng được với các facts hiện có.",
        "LOOP_DETECTED": "Nhánh suy luận quay lại mục tiêu đã xét nên được dừng để tránh lặp vô hạn.",
        "SEARCH_BOUND_REACHED": "Tìm kiếm chạm giới hạn đã đặt nên kết quả của nhánh chưa xác định.",
    }.get(event_type, "Đây là một bước trong quá trình tìm chứng minh.")
    outcome_text = {
        "MATCH": "Có fact khớp.",
        "HEAD_MATCH": "Phần kết luận của luật khớp mục tiêu; hệ thống sẽ kiểm tra các điều kiện của luật.",
        "NO_MATCH": "Fact hoặc luật đang xét không khớp mục tiêu.",
        "DERIVED": "Đã suy ra kết luận từ các điều kiện của luật.",
        "FAILED": "Không chứng minh được đầy đủ điều kiện của luật với dữ liệu hiện có.",
        "PRUNED": "Đã dừng nhánh lặp để tránh suy luận vô hạn.",
        "PROVED": "Mục tiêu đã được chứng minh.",
        "UNKNOWN": "Không tìm thấy chứng minh trong Knowledge Base hiện tại; điều này không có nghĩa mục tiêu sai.",
    }.get(outcome, "")
    goal = humanize_expression(event.get("goal", "")) if event.get("goal") else ""
    rule_id = event.get("rule_id")
    rule_text = RULE_EXPLANATIONS.get(rule_id, "") if rule_id else ""
    parts = [part for part in (goal, event_text, outcome_text, rule_text) if part]
    return " ".join(parts)


METRIC_EXPLANATIONS = {
    "time_ms": "Thời gian xử lý truy vấn, tính bằng mili giây.",
    "steps": "Số bước kiểm tra goals/facts/rules trong lượt suy luận.",
    "loop_pruned": "Số nhánh lặp đã dừng để tránh vòng lặp vô hạn.",
    "rule_activations": "Số lần luật được áp dụng hoặc thử áp dụng; cách đếm khác nhau giữa FC và BC.",
    "attempted_unifications": "Số lần so khớp logic giữa mục tiêu và fact/đầu luật.",
    "derived_facts": "Số facts mới suy ra được; thường bằng 0 với BC vì BC chỉ tìm chứng minh cho query.",
    "peak_tracemalloc_bytes": "Bộ nhớ Python được tracemalloc theo dõi ở mức cao nhất, không phải RAM toàn tiến trình.",
}


def render_metric_explanations() -> None:
    st.caption("Giải nghĩa metrics: " + " ".join(
        f"{name}: {description}" for name, description in METRIC_EXPLANATIONS.items()
    ))


def humanize_substitution(substitution: dict[str, str]) -> str:
    if not substitution:
        return "Không có biến cần thay thế."
    parts = []
    for variable, value in substitution.items():
        if variable.endswith("action"):
            readable_value = action_title(value)
        elif variable.endswith("team"):
            readable_value = TEAM_TITLES.get(value, value)
        else:
            readable_value = value
        parts.append(f"{variable} tương ứng với {readable_value}")
    return "; ".join(parts) + "."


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

area_options = ["Dashboard", "Smart Ticket Triage", "Inference Playground", "Inference Replay & Explanation"]
area_labels = {
    "Dashboard": "Dashboard",
    "Smart Ticket Triage": "Smart Ticket Triage",
    "Inference Playground": "Inference Playground",
    "Inference Replay & Explanation": "Inference Replay & Explanation",
}
area_routes = {
    "Dashboard": "dashboard",
    "Smart Ticket Triage": "triage",
    "Inference Playground": "playground",
    "Inference Replay & Explanation": "replay",
}
area_symbols = {
    "Dashboard": "▦",
    "Smart Ticket Triage": "◉",
    "Inference Playground": "⌘",
    "Inference Replay & Explanation": "↻",
}
if "main_area" not in st.session_state or st.session_state.main_area not in area_options:
    st.session_state.main_area = "Dashboard"
with st.sidebar:
    st.markdown("""
    <div class="top-brand">
      <div class="brand-icon">IT</div>
      <div><div class="brand-name">Helpdesk Agent</div>
        <div class="brand-subtitle">RULE-BASED SUPPORT</div></div>
    </div>
    """, unsafe_allow_html=True)
    st.caption("WORKSPACE")
    for destination in area_options:
        is_active = st.session_state.main_area == destination
        if st.button(
            f"{area_symbols[destination]}　{area_labels[destination]}",
            key=f"workspace_nav_{area_routes[destination]}",
            type="primary" if is_active else "secondary",
            width="stretch",
        ):
            st.session_state.main_area = destination
            st.rerun()
    area = st.session_state.main_area
    st.divider()
    st.markdown('<div class="environment-pill">LOCAL WORKSPACE</div>', unsafe_allow_html=True)

page_headers = {
    "Dashboard": ("Dashboard", "Tình trạng Knowledge Base và hoạt động suy luận trong phiên hiện tại."),
    "Smart Ticket Triage": ("Smart Ticket Triage", "Phân tích ticket, xem lịch sử và quản lý facts đã duyệt."),
    "Inference Playground": ("Inference Playground", "Chạy câu hỏi trên tri thức nền và facts đã được duyệt dùng lại."),
    "Inference Replay & Explanation": ("Replay suy luận", "Theo dõi từng bước tìm kiếm, bằng chứng và proof tree."),
}
page_title, page_description = page_headers[area]
st.markdown(
    f'<div class="hero"><div class="hero-kicker">IT SERVICE OPERATIONS</div>'
    f'<h1>{page_title}</h1><p>{page_description}</p></div>',
    unsafe_allow_html=True,
)
ticket_section = None
if area == "Smart Ticket Triage":
    ticket_sections = ["Phân tích ticket", "Lịch sử", "Duyệt fact"]
    if "ticket_section" not in st.session_state or st.session_state.ticket_section not in ticket_sections:
        st.session_state.ticket_section = ticket_sections[0]
    with st.container(key="ticket_section_nav"):
        section_columns = st.columns(3, gap="small")
        for section, column in zip(ticket_sections, section_columns):
            with column:
                if st.button(
                    section,
                    key=f"ticket_section_{section}",
                    type="primary" if st.session_state.ticket_section == section else "secondary",
                    width="stretch",
                ):
                    st.session_state.ticket_section = section
                    st.rerun()
    ticket_section = st.session_state.ticket_section


if area == "Dashboard":
    status_text = "Sẵn sàng · Knowledge Base đã tải" if not kb_load_error else f"Lỗi tải Knowledge Base: {kb_load_error}"
    st.markdown("### Tổng quan hệ thống")
    st.caption("Tình trạng Knowledge Base và hoạt động suy luận trong phiên hiện tại.")
    cols = st.columns([1, 1, 1, 1, 1], gap="medium")
    cols[0].metric("Predicates", len(predicate_data.get("predicates", [])))
    persisted_facts = HISTORY_STORE.list_facts()
    total_facts = len(set(fact_data.get("facts", [])) | set(persisted_facts))
    cols[1].metric("Facts", total_facts)
    cols[2].metric("Rules", len(rule_data.get("rules", [])))
    cols[3].metric("Ticket đã xử lý", HISTORY_STORE.count_tickets())
    status_class = "error" if kb_load_error else "ready"
    status_label = "CẦN KIỂM TRA" if kb_load_error else "ONLINE"
    cols[4].markdown(
        f'<div class="status-card {status_class}"><div class="status-label">Trạng thái hệ thống</div>'
        f'<div class="status-value"><span class="status-dot"></span>{status_label}</div></div>',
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
          <p><strong>Nói đơn giản:</strong> lấy các dấu hiệu đã biết, áp luật để tìm mọi kết luận có thể suy ra.</p>
        </div>
        """, unsafe_allow_html=True)
    with bc:
        st.markdown("""
        <div class="strategy-card bc">
          <div class="eyebrow">Goal-driven · SLD</div>
          <h3>Backward Chaining</h3>
          <p>Bắt đầu từ query, lần ngược qua rules rồi chứng minh từng premise. Hợp khi cần kiểm tra một mục tiêu cụ thể; trace cho thấy nhánh suy luận và backtrack.</p>
          <p><strong>Nói đơn giản:</strong> bắt đầu từ câu hỏi, rồi kiểm tra cần những dấu hiệu nào để chứng minh câu trả lời.</p>
        </div>
        """, unsafe_allow_html=True)


elif area == "Smart Ticket Triage" and ticket_section == "Phân tích ticket":
    st.caption("Nhập dữ liệu ticket, chọn observation đã xác nhận và chiến lược suy luận.")
    st.caption("Ticket và observation tự lưu vào lịch sử. Observation cũ chỉ vào KB dùng chung sau khi được duyệt.")
    ticket_id_preview = HISTORY_STORE.next_ticket_id()
    parser, observation_definitions, _ = make_parser()
    unary_observations = [p for p in observation_definitions if p.get("arity") == 1]
    multi_observations = [p for p in observation_definitions if p.get("arity", 0) > 1]
    with st.form("ticket_triage_form", border=True):
        a, b, c = st.columns([1, 1, 1])
        a.markdown(
            f'<div class="ticket-id-card"><div class="ticket-id-label">Ticket ID · tự cấp</div>'
            f'<div class="ticket-id-value">{ticket_id_preview}</div></div>',
            unsafe_allow_html=True,
        )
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
                    arg_titles = {
                        "HostID": "Máy chủ đích",
                        "IPAddressID": "Địa chỉ IP",
                        "DNSServerID": "DNS server",
                    }
                    multi_values[name] = [
                        fields[i].text_input(
                            f"{name} · {arg_titles.get(arg_type, arg_type)} ({arg_type})",
                            key=f"triage_{name}_{i}",
                        ).strip()
                        for i, arg_type in enumerate(arg_types)
                    ]
        submitted = st.form_submit_button("Phân tích ticket", type="primary", width="stretch")
    rerun_after_save = False
    if submitted:
        st.session_state.triage_result = None
        if not device_id.strip():
            st.error("Cần nhập Device ID.")
        else:
            history_record_id = None
            try:
                device_id = device_id.strip()
                expressions = [f"{name}({device_id})" for name in selected_unary]
                for name, values in multi_values.items():
                    if values and all(values):
                        expressions.append(f"{name}({device_id}, {', '.join(values)})")
                    elif any(values):
                        raise ValueError(f"Vui lòng điền đủ giá trị cho observation {name}.")
                observations = [parser.parse_fact(expr) for expr in expressions]
                ticket_id, history_record_id = HISTORY_STORE.reserve_ticket_id(device_id, strategy)
                saved_fact_expressions = [
                    expression for expression in HISTORY_STORE.list_facts()
                    if parser.parse_fact(expression).name != "Ticket"
                ]
                base_fact_expressions = read_kb_payloads()[1].get("facts", [])
                kb = load_working_knowledge_base(parser, exclude_predicates={"Ticket"})
                triage = TicketTriageService(kb, {p["name"] for p in observation_definitions})
                result = triage.triage(ticket_id, device_id, observations, strategy=strategy)
                submitted_observations = [format_predicate(item) for item in observations]
                fact_sources, knowledge_conflicts = ticket_fact_context(
                    parser, submitted_observations, base_fact_expressions,
                    saved_fact_expressions, ticket_id, device_id,
                )
                for collection_name in ("assignments", "recommendations", "diagnoses"):
                    for item in result.get(collection_name, []):
                        item["fact_sources"] = {
                            expression: fact_sources.get(expression, ["KB hiện tại"])
                            for expression in item.get("used_facts", [])
                        }
                result["submitted_observations"] = submitted_observations
                result["saved_kb_facts_loaded"] = len(saved_fact_expressions)
                result["knowledge_conflicts"] = knowledge_conflicts
                result["history_record_id"] = history_record_id
                HISTORY_STORE.complete_ticket(history_record_id, result, submitted_observations)
                st.session_state.triage_result = result
                st.session_state.replay_step = 0
                rerun_after_save = True
            except Exception as exc:
                if history_record_id is not None:
                    HISTORY_STORE.fail_ticket(history_record_id, str(exc))
                st.error(str(exc))
    if rerun_after_save:
        st.rerun()
    result = st.session_state.triage_result
    if result:
        st.divider()
        labels = {"TRIAGED": ("success", "Đã phân loại"), "NEEDS_INFORMATION": ("warning", "Cần thêm thông tin"), "UNCLASSIFIED": ("info", "Chưa khớp luật hiện có"), "INCOMPLETE": ("error", "Suy luận chưa hoàn tất")}
        kind, message = labels.get(result["status"], ("info", result["status"]))
        getattr(st, kind)(f"{message} · {result['ticket_id']} · {result['device_id']} · {result['strategy'].title()} Chaining")
        status_explanations = {
            "TRIAGED": "Đã có kết quả mà các luật trong Knowledge Base hỗ trợ; các mục dưới đây gồm giả thuyết và hướng xử lý.",
            "NEEDS_INFORMATION": "Chưa đủ dữ liệu Gateway; cần bổ sung thông tin trước khi chẩn đoán tiếp.",
            "UNCLASSIFIED": "Các dấu hiệu đã nhập chưa khớp luật hiện có; đây không đồng nghĩa thiết bị chắc chắn không có lỗi.",
            "INCOMPLETE": "Quá trình suy luận chạm giới hạn nên kết quả có thể chưa đầy đủ.",
        }
        st.caption(status_explanations.get(result["status"], "Kết quả được suy ra từ dữ liệu và luật hiện có."))
        metrics = st.columns(3)
        metrics[0].metric("Đội hỗ trợ", len(result["assignments"]))
        metrics[1].metric("Chẩn đoán", len(result["diagnoses"]))
        metrics[2].metric("Đề xuất", len(result["recommendations"]))
        st.markdown("#### Dấu hiệu đã ghi nhận")
        if result["submitted_observations"]:
            for expression in result["submitted_observations"]:
                st.markdown(f"- {humanize_expression(expression)}")
        else:
            st.info("Chưa có observation nào được xác nhận.")
        if result.get("knowledge_conflicts"):
            st.warning(
                "Có observation trong ticket mâu thuẫn với facts đã có. KB giữ cả hai fact "
                "và không tự chọn fact nào đúng; nguồn của từng fact được ghi trong phần bằng chứng kỹ thuật."
            )
        for conflict in result.get("knowledge_conflicts", []):
            sources = ", ".join(conflict["existing_sources"])
            st.warning(
                f"{conflict['ticket_observation']} (ticket hiện tại) ↔ "
                f"{conflict['existing_fact']} ({sources})"
            )
        st.caption(f"Đã lưu ticket #{result['history_record_id']} vào lịch sử. Suy luận dùng {result['saved_kb_facts_loaded']} fact(s) đã được duyệt trong kho facts dùng lại; observation cũ chưa duyệt không được nạp.")
        st.info("Kết quả là giả thuyết và bước xử lý do luật suy ra; hãy đối chiếu tình trạng thực tế trước khi thực hiện khuyến nghị.")
        left, right = st.columns(2)
        with left:
            st.markdown("#### Nhóm phụ trách")
            if not result["assignments"]: st.caption("Chưa có rule phân loại.")
            for item in result["assignments"]:
                team = item["value"]
                with st.expander(f"{TEAM_TITLES.get(team, team)} · {team}", expanded=True):
                    st.write(f"Ticket {result['ticket_id']} được chuyển cho nhóm này vì các triệu chứng và luật phân loại phù hợp.")
                    render_rule_explanation(item["proof_tree"], item.get("fact_sources"), item.get("used_facts"))
                    with st.expander("Bằng chứng kỹ thuật"):
                        st.write("Rule IDs: " + (", ".join(item["used_rules"]) or "Không có"))
                        render_fact_evidence(item)
                        st.caption("Proof tree bắt đầu từ kết luận, đi xuống các điều kiện; các nút lá là facts làm bằng chứng.")
                        proof_tree_view(item["proof_tree"])
        with right:
            st.markdown("#### Hành động đề xuất")
            if not result["recommendations"]: st.caption("Knowledge Base chưa chứng minh được hành động.")
            for item in result["recommendations"]:
                action = item["value"]
                guidance = ACTION_DETAILS.get(action, ("Nhờ nhóm hỗ trợ xác định bước phù hợp.",))[0]
                with st.expander(f"{action_title(action)} · {action}", expanded=True):
                    st.write(guidance)
                    render_rule_explanation(item["proof_tree"], item.get("fact_sources"), item.get("used_facts"))
                    with st.expander("Bằng chứng kỹ thuật"):
                        st.write("Rule IDs: " + (", ".join(item["used_rules"]) or "Không có"))
                        render_fact_evidence(item)
                        st.caption("Proof tree bắt đầu từ kết luận, đi xuống các điều kiện; các nút lá là facts làm bằng chứng.")
                        proof_tree_view(item["proof_tree"])
        st.markdown("#### Chẩn đoán và thông tin cần bổ sung")
        if not result["diagnoses"]: st.caption("Không suy ra được chẩn đoán cụ thể từ các facts đã nhập.")
        for item in result["diagnoses"]:
            predicate_name = item["predicate"]
            title = PREDICATE_TITLES.get(predicate_name, predicate_name)
            name = f"{title} · {predicate_name}"
            with st.expander(name):
                st.write(humanize_expression(f"{predicate_name}({result['device_id']})"))
                if item["hypothesis"]:
                    st.info("Đây là giả thuyết được hỗ trợ bởi dữ liệu hiện có, chưa phải nguyên nhân đã xác nhận.")
                render_rule_explanation(item["proof_tree"], item.get("fact_sources"), item.get("used_facts"))
                with st.expander("Bằng chứng kỹ thuật"):
                    st.write("Rule IDs: " + (", ".join(item["used_rules"]) or "Fact trực tiếp"))
                    render_fact_evidence(item)
                    st.caption("Proof tree bắt đầu từ kết luận, đi xuống các điều kiện; các nút lá là facts làm bằng chứng.")
                    proof_tree_view(item["proof_tree"])
        with st.expander("Metrics và trạng thái từng truy vấn"):
            render_metric_explanations()
            st.json(result["execution"])
            st.json(result.get("query_results", []))
        st.download_button("Tải kết quả triage (JSON)", json.dumps(result, ensure_ascii=False, indent=2), file_name=f"{result['ticket_id']}_triage.json", mime="application/json", width="stretch")


elif area == "Inference Playground":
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
            service = QueryService(load_working_knowledge_base(parser))
            result = service.execute_query(query, method, "GUI-PLAYGROUND")
            st.session_state.playground_result = result
            st.session_state.replay_step = 0
        except Exception as exc:
            st.error(str(exc))
    result = st.session_state.playground_result
    if result:
        status_col, time_col, answer_col = st.columns(3)
        status_labels = {"PROVED": "Đã chứng minh", "UNKNOWN": "Chưa đủ bằng chứng", "TIMEOUT": "Chưa hoàn tất", "OUT_OF_MEMORY": "Thiếu bộ nhớ"}
        status_col.metric("Kết quả", status_labels.get(result["status"], result["status"]))
        time_col.metric("Thời gian suy luận", f"{result['execution']['time_ms']} ms")
        answer_col.metric("Số đáp án", len(result.get("answers", [])))
        st.markdown(f"**Truy vấn cần kiểm tra:** `{result['query']}` · **Chiến lược:** {result['strategy'].upper()}")
        st.write("**Ý nghĩa câu hỏi:** " + humanize_expression(result["query"]))
        if result["status"] == "TIMEOUT":
            st.warning("Suy luận đã chạm giới hạn thời gian/bước tìm kiếm nên chưa thể kết luận. Đây không phải kết quả FALSE.")
        elif result["status"] == "PROVED":
            for i, answer in enumerate(result["answers"], 1):
                answer_goal = answer["proof_tree"].get("goal", result["query"])
                with st.expander(f"Câu trả lời {i}: {humanize_expression(answer_goal)}", expanded=True):
                    st.markdown("**Diễn giải câu trả lời**")
                    st.write(humanize_substitution(answer["substitution"]))
                    render_rule_explanation(answer["proof_tree"])
                    with st.expander("Chi tiết chuyên môn: facts, rules và proof tree"):
                        st.caption("Proof tree đọc từ kết luận ở trên xuống các điều kiện; các lá là facts dùng làm bằng chứng.")
                        st.write("Substitution (giá trị của biến):", answer["substitution"] or "Không có biến cần thay thế")
                        st.write("Facts được dùng:", answer["used_facts"] or "Không có")
                        st.write("Rule IDs được dùng:", answer["used_rules"] or "Không có")
                        proof_tree_view(answer["proof_tree"])
        elif result["status"] == "UNKNOWN":
            st.info("Knowledge Base hiện chưa có đủ facts/rules để chứng minh câu hỏi. Điều này không có nghĩa câu trả lời sai; hãy kiểm tra dữ liệu đầu vào hoặc bổ sung facts rồi thử lại.")
        else:
            st.warning("Quá trình suy luận chưa hoàn tất; chưa thể kết luận đúng hay sai từ kết quả này.")
        with st.expander("Metrics suy luận"):
            render_metric_explanations()
            st.json(result["execution"]["metrics"])


elif area == "Smart Ticket Triage" and ticket_section == "Lịch sử":
    st.caption("Lịch sử giữ nguyên ticket, observation và kết quả để tra cứu. Nội dung lịch sử không tự được dùng trong suy luận mới.")
    history_records = HISTORY_STORE.recent_tickets()
    if not history_records:
        st.info("Chưa có ticket nào được lưu. Hãy phân tích ticket ở mục Smart Ticket Triage.")
    else:
        st.dataframe(
            [
                {
                    "Thời gian (UTC)": record["created_at"],
                    "Ticket ID": record["ticket_id"],
                    "Device ID": record["device_id"],
                    "Chiến lược": record["strategy"].upper(),
                    "Trạng thái": record["status"],
                    "Dấu hiệu đã nhập": "; ".join(humanize_expression(item) for item in record["observations"]) or "—",
                }
                for record in history_records
            ],
            hide_index=True,
            width="stretch",
        )
        by_id = {record["id"]: record for record in history_records}
        selected_record_id = st.selectbox(
            "Xem kết quả đã lưu",
            options=list(by_id),
            format_func=lambda record_id: (
                f"#{record_id} · {by_id[record_id]['ticket_id']} · "
                f"{by_id[record_id]['device_id']} · {by_id[record_id]['created_at']}"
            ),
        )
        selected_record = by_id[selected_record_id]
        render_ticket_explanation(selected_record["result"])
        with st.expander("Dữ liệu kỹ thuật đầy đủ (JSON)"):
            st.json(selected_record["result"])
        st.download_button(
            "Tải kết quả ticket (JSON)",
            json.dumps(selected_record["result"], ensure_ascii=False, indent=2),
            file_name=f"{selected_record['ticket_id']}_history_{selected_record_id}.json",
            mime="application/json",
        )


elif area == "Smart Ticket Triage" and ticket_section == "Duyệt fact":
    st.markdown("### Duyệt observation từ ticket")
    st.caption(
        "Observation được lưu tự động trong lịch sử ticket. Chỉ những mục bạn duyệt ở đây mới được "
        "đưa vào kho facts dùng lại và nạp cho các ticket/query tiếp theo."
    )
    pending_observations = HISTORY_STORE.pending_ticket_observations()
    if not pending_observations:
        st.success("Không có observation nào đang chờ duyệt.")
    else:
        for index, candidate in enumerate(pending_observations):
            fact_col, source_col, action_col = st.columns([5, 2, 1.6], vertical_alignment="center")
            fact_col.markdown(f"**{humanize_expression(candidate['expression'])}**")
            fact_col.caption(f"Fact: `{candidate['expression']}`")
            source_tickets = candidate["sources"]
            source_col.write(
                f"{candidate['device_id']} · "
                + ", ".join(dict.fromkeys(source["ticket_id"] for source in source_tickets))
            )
            source_col.caption(f"Gần nhất: {source_tickets[-1]['created_at']}")
            if action_col.button(
                "Duyệt dùng chung",
                key=f"approve_observation_{index}_{candidate['expression']}",
                type="primary",
                width="stretch",
            ):
                try:
                    HISTORY_STORE.approve_ticket_observation(
                        candidate["expression"], source_tickets[-1]["ticket_id"]
                    )
                    st.toast("Đã duyệt. Fact sẽ được dùng trong các lần suy luận tiếp theo.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))
            st.divider()

    st.markdown("### Facts đã duyệt dùng lại")
    approved_facts = HISTORY_STORE.list_managed_facts()
    if not approved_facts:
        st.info("Chưa có facts bổ sung nào được duyệt. KB nền của dự án vẫn được nạp như bình thường.")
    for index, fact in enumerate(approved_facts):
        fact_col, source_col, action_col = st.columns([5, 2, 1.6], vertical_alignment="center")
        fact_col.markdown(f"**{humanize_expression(fact['expression'])}**")
        fact_col.caption(f"Fact: `{fact['expression']}`")
        source = "Nhập thủ công" if fact["source_ticket_id"] == "MANUAL" else f"Duyệt từ {fact['source_ticket_id']}"
        source_col.write(source)
        source_col.caption(fact["created_at"])
        if action_col.button("Gỡ khỏi KB", key=f"remove_managed_fact_{index}", width="stretch"):
            HISTORY_STORE.remove_managed_fact(fact["expression"])
            st.rerun()

    with st.expander("Thêm fact đã kiểm chứng bằng cú pháp mini-Horn"):
        st.caption("Dành cho người quản lý tri thức. Chỉ thêm observation đã được kiểm tra; không nhập chẩn đoán suy ra làm fact nền.")
        parser, observation_definitions, _ = make_parser()
        with st.form("manual_fact_form", border=True):
            expression = st.text_input(
                "Observation fact",
                placeholder="DNSLookupFailed(PC06)",
                help="Ví dụ: NoInternet(PC01), GatewayUnreachable(PC01).",
            ).strip()
            add_manual = st.form_submit_button("Lưu vào kho facts dùng lại", type="primary")
        if add_manual:
            try:
                parsed_fact = parser.parse_fact(expression)
                observation_names = {item["name"] for item in observation_definitions}
                if not parsed_fact.is_ground:
                    raise ValueError("Fact cần có giá trị cụ thể, không được chứa biến.")
                if parsed_fact.name not in observation_names:
                    raise ValueError("Chỉ được thêm predicate thuộc nhóm Observation.")
                HISTORY_STORE.add_manual_fact(format_predicate(parsed_fact))
                st.success("Đã lưu fact vào kho dùng lại.")
                st.rerun()
            except Exception as exc:
                st.error(f"Không thể lưu fact: {exc}")

    with st.expander("Facts nền trong Knowledge Base của dự án"):
        st.caption("Các facts nền này được quản lý trong file dự án, tách biệt với facts bổ sung đã duyệt ở trên.")
        st.write(fact_data.get("facts", []))


@st.fragment(run_every=1)
def render_replay(replay: dict) -> None:
    events = replay.get("trace", [])
    answers = replay.get("answers", [])
    replay_status = {"PROVED": "Đã chứng minh", "UNKNOWN": "Chưa đủ bằng chứng", "TIMEOUT": "Chưa hoàn tất", "OUT_OF_MEMORY": "Thiếu bộ nhớ"}
    st.markdown(f"**Query:** `{replay['query']}` · **Thuật toán:** {replay['strategy'].upper()} · **Kết quả:** {replay_status.get(replay['status'], replay['status'])}")
    st.write("**Câu hỏi đang được kiểm tra:** " + humanize_expression(replay["query"]))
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
    st.markdown("### Diễn giải bước suy luận")
    st.write(explain_trace_event(current))
    with st.expander("Nội dung kỹ thuật của sự kiện"):
        st.markdown(event_summary(current))
    detail_left, detail_right = st.columns(2)
    with detail_left:
        st.markdown("#### Facts và rules của sự kiện")
        st.caption("Các mã rule/fact và thế biến là dữ liệu để kiểm tra lại chính xác nhánh suy luận.")
        st.json({key: current.get(key) for key in ("candidate", "rule_id", "substitution", "used_facts", "used_rules", "reason") if key in current} or {"chi_tiet": "Event không có trường facts/rules riêng."})
    with detail_right:
        st.markdown("#### Proof Tree")
        st.caption("Cây bắt đầu từ mục tiêu cần chứng minh; nhánh là các điều kiện của luật và nút lá là facts.")
        matched = [answer for answer in answers if (not current.get("substitution") or answer.get("substitution") == current.get("substitution"))]
        if matched:
            proof_tree_view(matched[0].get("proof_tree", {}))
        elif answers:
            proof_tree_view(answers[0].get("proof_tree", {}))
        else:
            st.caption("Không có proof tree cho kết quả hoặc nhánh hiện tại.")
    with st.expander(f"Diễn giải toàn bộ quá trình ({len(events)} bước)", expanded=False):
        for i, event in enumerate(events):
            marker = "▶" if i == st.session_state.replay_step else "·"
            st.markdown(f"{marker} **{i + 1}.** {explain_trace_event(event)}")
    with st.expander("Trace kỹ thuật đầy đủ (JSON)", expanded=False):
        st.json(events)
    if answers:
        with st.expander("Substitutions và bằng chứng của các đáp án"):
            for answer in answers:
                st.markdown("**Câu trả lời:** " + humanize_expression(answer.get("proof_tree", {}).get("goal", replay["query"])))
                st.write("**Ý nghĩa thế biến:**", humanize_substitution(answer.get("substitution", {})))
                with st.expander("Dữ liệu kỹ thuật và proof tree"):
                    st.write("θ:", answer.get("substitution", {}))
                    st.write("Facts:", answer.get("used_facts", []))
                    st.write("Rules:", answer.get("used_rules", []))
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
    for record in HISTORY_STORE.recent_tickets():
        for query_result in record["result"].get("query_results", []):
            label = (
                f"Lịch sử #{record['id']} · {record['ticket_id']} · "
                f"{query_result['query_id']} · {query_result['query']}"
            )
            replay_sources[label] = query_result
    if not replay_sources:
        st.info("Chạy một ticket hoặc query trước. Replay sẽ lấy trace và proof tree trực tiếp từ kết quả đó.")
    else:
        label = st.selectbox("Nguồn suy luận", list(replay_sources))
        render_replay(replay_sources[label])
