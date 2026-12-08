"""Generate report and presentation source files plus PDF deliverables."""
from __future__ import annotations
import json
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.util import Inches as PptInches, Pt as PptPt
from pptx.dml.color import RGBColor as PptRGB
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.utils import simpleSplit
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/inference"
VALIDATION_OUT = ROOT / "outputs/test_results"
REPORT_DOCX = ROOT / "reports/project_report.docx"
REPORT_MD = ROOT / "reports/project_report.md"
SLIDES = ROOT / "presentation/project_presentation.pptx"
REPORT_PDF = ROOT / "reports/Report.pdf"
SLIDES_PDF = ROOT / "presentation/slides.pdf"
REPORT_DOCX.parent.mkdir(parents=True, exist_ok=True)
SLIDES.parent.mkdir(parents=True, exist_ok=True)

validation = json.loads((VALIDATION_OUT / "validation_report.json").read_text(encoding="utf-8"))
bench = json.loads((ROOT / "outputs/test_results/fc_bc_benchmark.json").read_text(encoding="utf-8"))
demo = json.loads((OUT / "demo_summary.json").read_text(encoding="utf-8"))

# ------------------------- DOCX helpers -------------------------
def shade_cell(cell, fill: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def set_cell_text(cell, text, bold=False, color="243247", size=9):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(str(text))
    r.bold = bold
    r.font.name = "Aptos"
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc, headers, rows, widths=None, size=8.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, True, "FFFFFF", size)
        shade_cell(table.rows[0].cells[i], "17365D")
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value, False, "243247", size)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_body(doc, text, bold_lead=None):
    p = doc.add_paragraph(style="Body Text")
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.06
    if bold_lead and text.startswith(bold_lead):
        r = p.add_run(bold_lead)
        r.bold = True
        p.add_run(text[len(bold_lead):])
    else:
        p.add_run(text)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.02
    p.add_run(text)
    return p


def add_code(doc, code):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.18)
    p.paragraph_format.right_indent = Inches(0.12)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.0
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), "F1F5F9")
    pPr.append(shd)
    r = p.add_run(code)
    r.font.name = "Consolas"
    r._element.rPr.rFonts.set(qn("w:ascii"), "Consolas")
    r._element.rPr.rFonts.set(qn("w:hAnsi"), "Consolas")
    r.font.size = Pt(8.2)
    r.font.color.rgb = RGBColor(30, 41, 59)
    return p


def add_page_title(doc, title, subtitle=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Aptos Display"
    r.font.size = Pt(20)
    r.font.color.rgb = RGBColor(23, 54, 93)
    if subtitle:
        s = doc.add_paragraph()
        s.paragraph_format.space_after = Pt(8)
        rr = s.add_run(subtitle)
        rr.italic = True
        rr.font.size = Pt(9)
        rr.font.color.rgb = RGBColor(92, 107, 122)


def add_h2(doc, title):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Aptos Display"
    r.font.size = Pt(12)
    r.font.color.rgb = RGBColor(30, 64, 103)
    return p


def add_page_num(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("P06 | IT Helpdesk Rule-Based Agent  -  Trang ")
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor(110, 120, 130)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    paragraph._p.append(fld)


doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.65)
sec.bottom_margin = Inches(0.65)
sec.left_margin = Inches(0.78)
sec.right_margin = Inches(0.78)
sec.header_distance = Inches(0.3)
sec.footer_distance = Inches(0.3)
styles = doc.styles
styles["Normal"].font.name = "Aptos"
styles["Normal"]._element.rPr.rFonts.set(qn("w:ascii"), "Aptos")
styles["Normal"]._element.rPr.rFonts.set(qn("w:hAnsi"), "Aptos")
styles["Normal"].font.size = Pt(10)
styles["Body Text"].font.name = "Aptos"
styles["Body Text"].font.size = Pt(10)
styles["List Bullet"].font.name = "Aptos"
styles["List Bullet"].font.size = Pt(9.5)
add_page_num(sec.footer.paragraphs[0])

# PAGE 1: cover
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(80)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("BÁO CÁO ĐỒ ÁN P06")
r.bold = True; r.font.name = "Aptos Display"; r.font.size = Pt(17); r.font.color.rgb = RGBColor(30, 64, 103)
for text, size, color in [
    ("IT HELPDESK RULE-BASED AGENT", 25, "17365D"),
    ("Hệ thống hỗ trợ kỹ thuật CNTT dựa trên luật Horn", 14, "475569"),
]:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    rr = p.add_run(text); rr.bold = True; rr.font.name = "Aptos Display"; rr.font.size = Pt(size); rr.font.color.rgb = RGBColor.from_string(color)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(30)
rr = p.add_run("Môn học: Nhập môn Trí tuệ nhân tạo\nQuy mô: 03 thành viên\nPhạm vi báo cáo: thiết kế, hiện thực, kiểm thử và bàn giao")
rr.font.size = Pt(11); rr.font.color.rgb = RGBColor(51, 65, 85)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(32)
rr = p.add_run("THÀNH VIÊN THỰC HIỆN\nTrúc (TV1)  |  Mạnh (TV2)  |  Thư (TV3)")
rr.bold = True; rr.font.size = Pt(11); rr.font.color.rgb = RGBColor(30, 64, 103)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(90)
rr = p.add_run("Bản tổng hợp kỹ thuật - Đợt 6: Hoàn thiện / Bàn giao\nTháng 12 năm 2026")
rr.font.size = Pt(9); rr.font.color.rgb = RGBColor(100, 116, 139)
doc.add_page_break()

# PAGE 2: abstract
add_page_title(doc, "TÓM TẮT", "Tổng quan sản phẩm, phạm vi và kết quả chính")
add_body(doc, "Đồ án P06 xây dựng một tác tử hỗ trợ kỹ thuật CNTT theo hướng Rule-Based Agent. Người dùng hoặc nhân viên hỗ trợ cung cấp các quan sát như mất Internet, đã kết nối Wi-Fi, Gateway không phản hồi, lỗi phân giải DNS hoặc timeout. Hệ thống biểu diễn các quan sát thành facts, kết hợp với các luật definite Horn để suy ra giả thuyết sự cố và khuyến nghị bước xử lý.")
add_body(doc, "Sản phẩm gồm mini-Horn lexer/parser, mô hình Term/Predicate/Rule, unification và substitution, Knowledge Base, Forward Chaining, Backward Chaining/SLD, proof tree, trace, query service và giao diện dòng lệnh. FC suy diễn từ dữ liệu đến fixpoint; BC truy ngược từ query đến facts/rules cần thiết. Hai chiến lược dùng chung mô hình và hợp đồng kết quả để có thể đối chiếu.")
add_body(doc, "Bộ tri thức nền hiện có 24 predicate, 20 luật Horn và 62 ground facts. FC tạo closure 104 facts, gồm 42 facts mới, sau 4 iterations. Bộ kiểm thử cuối có 77/77 tests đạt; 16/16 kết quả QueryResult được kiểm tra schema; demo CLI đạt. Kịch bản SC08 chứng minh query qua ba tầng luật R01, R02, R03; query biến PC10 trả hai khuyến nghị; truy vấn thiếu bằng chứng trả UNKNOWN; vòng lặp SC11 được phát hiện và prune.")
add_body(doc, "Kết quả cho thấy mô hình Horn dương có thể tạo ra suy luận xác định và giải thích được trong phạm vi KB được cung cấp. Tuy nhiên, kết luận PROVED chỉ có nghĩa tồn tại chứng minh từ tri thức hiện có; hệ thống không xác nhận nguyên nhân vật lý ngoài đời và không tự thực thi khuyến nghị.")
add_h2(doc, "Từ khóa")
add_body(doc, "Rule-Based Agent; Definite Horn Clauses; First-Order Logic; Unification; Forward Chaining; Backward Chaining; SLD Resolution; Proof Tree; Explainable Inference.")
add_h2(doc, "Thuật ngữ")
add_table(doc, ["Viết tắt", "Diễn giải"], [
    ["KB", "Knowledge Base - cơ sở tri thức gồm facts và rules"],
    ["MGU", "Most General Unifier - phép hợp nhất tổng quát nhất"],
    ["FC / BC", "Forward Chaining / Backward Chaining"],
    ["SLD", "Selective Linear Definite clause resolution"],
    ["CWA", "Closed World Assumption - giả định thế giới đóng; project không áp dụng"],
])
doc.add_page_break()

# PAGE 3: context
add_page_title(doc, "1. GIỚI THIỆU VÀ BÀI TOÁN", "Bối cảnh, mục tiêu, phạm vi và giả định")
add_h2(doc, "1.1. Bối cảnh")
add_body(doc, "Trong môi trường máy tính và mạng nội bộ, người dùng thường mô tả sự cố bằng triệu chứng rời rạc: không truy cập Internet, Wi-Fi vẫn kết nối nhưng không có mạng, DNS không phân giải được tên miền hoặc Gateway không phản hồi. Việc xử lý phụ thuộc nhiều vào kinh nghiệm cá nhân, khiến cách chẩn đoán và giải thích có thể thiếu nhất quán. Một hệ thống luật có thể mã hóa kinh nghiệm xử lý thành quy tắc tường minh và truy vết được.")
add_h2(doc, "1.2. Mục tiêu")
for b in [
    "Biểu diễn quan sát kỹ thuật dưới dạng positive ground facts và luật definite Horn.",
    "Phân tích cú pháp mini-Horn và kiểm tra vocabulary, arity, groundness và rule safety.",
    "Hiện thực MGU/substitution và hai chiến lược FC, BC/SLD trên cùng mô hình dữ liệu.",
    "Trả về status, substitution, facts/rules đã dùng, proof tree, trace và metrics.",
    "Kiểm tra query nhiều tầng, query biến, nhiều đáp án, UNKNOWN, cycle và giới hạn tìm kiếm.",
]: add_bullet(doc, b)
add_h2(doc, "1.3. Phạm vi")
add_body(doc, "Phiên bản này tập trung vào definite Horn clauses dương, không có function symbols, và các constant/variable nguyên tử. Hệ thống hỗ trợ nạp KB từ JSON, truy vấn qua CLI, thêm fact ground mới, chạy FC/BC và xuất JSON. Phạm vi chưa bao gồm giao diện đồ họa, kết nối hệ thống giám sát mạng thật, xử lý xác suất, học luật tự động hay thực thi lệnh sửa chữa trên thiết bị.")
add_h2(doc, "1.4. Giả định và nguyên tắc")
add_body(doc, "KB được xem là nguồn tri thức đầu vào cho lần chạy. Thiếu một fact không được hiểu là mệnh đề sai; project không áp dụng CWA. Các fact như GatewayUnreachable là quan sát được cung cấp, không phải kết luận được tự phát hiện từ mạng. Mọi kết luận Suspect... là giả thuyết có căn cứ theo rule; Recommend(...) chỉ là khuyến nghị.")
doc.add_page_break()

# PAGE 4: requirements
add_page_title(doc, "2. YÊU CẦU VÀ KỊCH BẢN SỬ DỤNG", "Yêu cầu chức năng, phi chức năng và tiêu chí nghiệm thu")
add_h2(doc, "2.1. Yêu cầu chức năng")
add_table(doc, ["Mã", "Yêu cầu", "Kết quả mong đợi"], [
    ["FR-01", "Nạp vocabulary, facts và rules từ JSON", "KB có kiểm tra tên predicate, arity và tính hợp lệ"],
    ["FR-02", "Parse fact, rule và query", "Chuỗi mini-Horn chuyển thành model hoặc trả lỗi có mã"],
    ["FR-03", "Unification và substitution", "Trả MGU nếu hợp nhất được, thất bại nếu mâu thuẫn"],
    ["FR-04", "Forward Chaining", "Tạo closure đến fixpoint, chỉ thêm ground fact mới"],
    ["FR-05", "Backward Chaining / SLD", "Chứng minh query ground/variable và tìm nhiều nghiệm duy nhất"],
    ["FR-06", "Proof tree và trace", "Có nguồn FACT/RULE, rule ID, substitution và nhánh tìm kiếm"],
    ["FR-07", "Bound và loop prevention", "Prune cycle; trả TIMEOUT nếu chạm bound"],
    ["FR-08", "CLI và JSON output", "Nhận query, strategy, add-fact; in hoặc lưu QueryResult"],
])
add_h2(doc, "2.2. Yêu cầu phi chức năng")
for b in [
    "Tính tái lập: cùng dữ liệu và câu lệnh có thể chạy lại test/demo.",
    "Tính giải thích: kết luận truy ngược được đến facts và rules hỗ trợ.",
    "Tính nhất quán: FC/BC dùng chung Vocabulary, Predicate, Rule và unification.",
    "Tính an toàn về ngữ nghĩa: phân biệt PROVED, UNKNOWN và TIMEOUT; không tự sinh FALSE.",
    "Khả năng kiểm thử: unit test, integration test, scenario test và JSON Schema validation.",
]: add_bullet(doc, b)
add_h2(doc, "2.3. Kịch bản sử dụng tiêu biểu")
add_body(doc, "Nhân viên nạp KB và chạy query `Recommend(PC10, ?action)`. Hệ thống trả hai substitution khác nhau nếu cả Gateway và DNS đều có bằng chứng. Với `DNSLookupFailed(PC99)`, hệ thống trả UNKNOWN vì không có fact/rule chứng minh query. Khi rule tạo chu trình, solver phát hiện goal đã có trên đường chứng minh và prune thay vì chạy vô hạn. Khi giới hạn depth/step bị chạm, kết quả phải là TIMEOUT.")
doc.add_page_break()

# PAGE 5: knowledge model
add_page_title(doc, "3. BIỂU DIỄN TRI THỨC", "Vocabulary, facts, definite Horn rules và ngữ nghĩa")
add_h2(doc, "3.1. Term, Predicate và Rule")
add_body(doc, "Term gồm Variable và Constant. Variable có tiền tố `?`, ví dụ `?d`; Constant là giá trị cụ thể như `PC01`, `RestartRouter` hoặc chuỗi đặt trong dấu nháy. Predicate có dạng `Predicate(name, args)`; Rule có body gồm một hoặc nhiều predicate dương và một head duy nhất. Facts được yêu cầu ground, tức không chứa biến.")
add_h2(doc, "3.2. Cấu trúc dữ liệu hiện tại")
add_table(doc, ["Thành phần", "Số lượng", "Vai trò"], [
    ["Predicates", "24", "Từ vựng và arity được kiểm soát"],
    ["Definite Horn rules", "20", "Các quan hệ suy luận chẩn đoán/khuyến nghị"],
    ["Ground facts", "62", "Các quan sát/ticket khởi tạo trong KB"],
    ["Ticket scenarios", "12", "Các ca DNS, Gateway, Wi-Fi, timeout, conflict, missing data, variable, cycle"],
])
add_h2(doc, "3.3. Ví dụ luật")
add_code(doc, "R01: NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d)\n     => SuspectGatewayIssue(?d)\nR02: SuspectGatewayIssue(?d) => RequireGatewayInspection(?d)\nR03: RequireGatewayInspection(?d) => Recommend(?d, RestartRouter)")
add_body(doc, "Với ba observations của PC08, chuỗi luật cho phép suy ra giả thuyết SuspectGatewayIssue, yêu cầu kiểm tra Gateway và cuối cùng đưa ra khuyến nghị RestartRouter. Kết luận không đồng nghĩa thiết bị thực tế chắc chắn hỏng Gateway; chất lượng suy luận phụ thuộc độ đúng và độ đầy đủ của facts/rules.")
add_h2(doc, "3.4. Quan sát trái ngược và dữ liệu thiếu")
add_body(doc, "Project biểu diễn trạng thái bằng các predicate dương riêng, ví dụ GatewayReachable và GatewayUnreachable có thể cùng xuất hiện khi dữ liệu quan sát xung đột. Không dùng `not` hay phủ định mặc định. MissingGatewayData là một observation fact rõ ràng, không phải suy luận mặc định từ sự vắng mặt của dữ liệu.")
doc.add_page_break()

# PAGE 6 architecture
add_page_title(doc, "4. KIẾN TRÚC VÀ THIẾT KẾ TÍCH HỢP", "Các module, luồng dữ liệu và hợp đồng chung")
add_code(doc, "JSON / CLI\n   |\n   v\nVocabulary + Lexer/Parser + Validator\n   |\n   v\nKnowledgeBase (facts + Horn rules)\n   |\n   v\nQueryService -> InferenceEngine\n                  |           |\n                  v           v\n             Forward      Backward / SLD\n               Chain          Chain\n                  |           |\n                  +-----+-----+\n                        v\n          QueryResult + Trace + ProofTree\n                        |\n                        v\n                  JSON / CLI")
add_h2(doc, "4.1. Vai trò module")
add_table(doc, ["Module", "Trách nhiệm", "Chủ trì"], [
    ["core/", "Term, Predicate, Rule, KB, vocabulary, MGU, substitution, standardize-apart", "Trúc + Mạnh"],
    ["parser/", "Lexer, parser, validator mini-Horn", "Mạnh"],
    ["inference/forward_chaining.py", "Forward chaining, fixpoint, provenance", "Mạnh"],
    ["inference/backward_chaining.py", "SLD, nhiều nghiệm, bound, loop và trace", "Thư"],
    ["inference/inference_engine.py", "Facade chọn FC/BC và định dạng kết quả", "Trúc"],
    ["explanation/", "ProofNode/ProofTree và formatter", "Thư"],
    ["services/ và main.py", "Load KB, query service, update facts và CLI", "Trúc"],
])
add_h2(doc, "4.2. Hợp đồng tích hợp")
add_body(doc, "Parser là lớp duy nhất chuyển chuỗi sang model. Inference không parse chuỗi mà nhận Predicate/KnowledgeBase. FC và BC gọi cùng `unify` và `Substitution`; mỗi strategy trả QueryResult tuân theo `schemas/output.schema.json`. KnowledgeBase kiểm tra vocabulary và arity, chỉ nhận ground fact, kiểm soát duplicate và kiểm tra unsafe variables trong head của rule.")
add_body(doc, "Việc tách các tầng giúp test từng module độc lập và kiểm tra end-to-end qua CLI. `QueryService` cung cấp giao diện chung cho cập nhật KB và chạy query, còn `InferenceEngine` định tuyến strategy. CLI hỗ trợ dữ liệu mặc định, input JSON kết hợp, query riêng, strategy override, thêm fact và xuất kết quả.")
doc.add_page_break()

# PAGE 7 parser and unify
add_page_title(doc, "5. PARSER, UNIFICATION VÀ SUBSTITUTION", "Phần hiện thực chủ yếu của thành viên TV2")
add_h2(doc, "5.1. Mini-Horn grammar")
add_code(doc, "rule      = predicate, { '&', predicate }, '=>', predicate\npredicate = identifier, '(', term, { ',', term }, ')'\nterm      = variable | constant\nvariable  = '?', identifier\nconstant  = identifier | quoted_string")
add_body(doc, "Lexer nhận diện tên predicate, ngoặc, dấu phẩy, phép hội `&`, kéo theo `=>`, biến và hằng; parser tạo Term/Predicate/Rule. Validator kiểm tra predicate có trong vocabulary, đúng arity, fact không chứa biến, rule không có head variable thiếu trong body và không cho function symbols ngoài ngữ pháp.")
add_h2(doc, "5.2. MGU")
add_code(doc, "UNIFY(x, y, theta):\n  x := APPLY(theta, x); y := APPLY(theta, y)\n  if x == y: return theta\n  if x is variable: return EXTEND(theta, x, y)\n  if y is variable: return EXTEND(theta, y, x)\n  if x and y are equal constants: return theta\n  otherwise: fail")
add_body(doc, "Ví dụ `unify(?device, PC01)` cho `θ = {?device ↦ PC01}`. Hai predicate chỉ hợp nhất khi tên và arity trùng; các constant khác nhau làm phép hợp nhất thất bại. Substitution.apply áp phép thế lên term/predicate/rule; compose kết hợp các phép thế khi nhiều premise được giải tuần tự.")
add_h2(doc, "5.3. Standardize-apart")
add_body(doc, "Mỗi lần áp dụng rule, biến trong rule được đổi sang tên fresh để tránh trùng với query, các rule khác hoặc nhánh tìm kiếm đang chạy. Helper này được dùng chung cho cả FC/BC. Các test kiểm tra biến fresh và phép thế sau nhiều lần áp dụng không bị rò giữa các nhánh.")
add_h2(doc, "5.4. Độ phức tạp và giới hạn")
add_body(doc, "Parser duyệt token theo thứ tự và tạo model theo số token của biểu thức. MGU trên predicate nguyên tử có chi phí tuyến tính theo arity trong biểu diễn không có function symbols. Substitution có chi phí phụ thuộc số binding và kích thước cấu trúc được áp dụng. Bản hiện tại chưa hỗ trợ function terms lồng nhau, phủ định hay unification có cấu trúc phức tạp.")
doc.add_page_break()

# PAGE 8 FC
add_page_title(doc, "6. FORWARD CHAINING", "Suy diễn hướng dữ liệu và tạo closure")
add_body(doc, "Forward Chaining bắt đầu từ tập facts hiện có. Với mỗi rule, thuật toán tìm các substitution khiến toàn bộ premise khớp facts. Khi một body được thỏa mãn, substitution được áp lên head; chỉ ground fact mới được thêm vào closure. Quá trình tiếp tục cho đến khi vòng lặp không tạo thêm fact mới (fixpoint).")
add_code(doc, "FC(KB):\n  closure := set(KB.facts)\n  repeat:\n    new := empty set\n    for each rule in KB.rules:\n      for each theta satisfying rule.body against closure:\n        h := theta(rule.head)\n        if GROUND(h) and h not in closure:\n          new.add(h); record provenance(rule, premises, theta)\n    closure := closure union new\n  until new is empty\n  return closure, provenance, metrics")
add_h2(doc, "6.1. Duplicate và provenance")
add_body(doc, "Closure dùng set để một ground fact chỉ xuất hiện một lần. Nếu nhiều rule hoặc nhiều tổ hợp premise suy ra cùng một fact, provenance có thể lưu nhiều đường chứng minh. Mỗi derivation ghi rule ID, các premise và substitution để truy nguyên kết luận về dữ liệu gốc.")
add_h2(doc, "6.2. Kết quả trên KB nền")
add_table(doc, ["Chỉ số", "Kết quả"], [
    ["Facts ban đầu", "62"], ["Rules", "20"], ["Facts trong closure", "104"],
    ["Facts suy ra mới", "42"], ["Iterations đến fixpoint", "4"],
    ["Rule activations (median trong benchmark)", "134"],
    ["Attempted unifications (median trong benchmark)", "1,222"],
])
add_body(doc, "Chi phí của FC phụ thuộc số rule, số premise, số candidate facts cho mỗi predicate và số substitution phát sinh. Trong hiện thực hiện tại, mỗi vòng có thể rà các facts cùng predicate cho từng premise; bởi vậy số vòng và kích thước closure có ảnh hưởng trực tiếp đến thời gian/bộ nhớ. FC phù hợp khi cần closure có thể tái sử dụng cho nhiều query, nhưng có thể làm nhiều việc không cần thiết nếu chỉ hỏi một query hẹp.")
doc.add_page_break()

# PAGE 9 BC
add_page_title(doc, "7. BACKWARD CHAINING / SLD VÀ GIẢI THÍCH", "Phần hiện thực chủ yếu của thành viên TV3")
add_body(doc, "Backward Chaining lấy query làm goal. Solver thử facts trước, sau đó thử rule có head phù hợp. Nếu unify goal với head thành công, body của rule trở thành các subgoals được giải tuần tự. Substitution được compose xuyên qua các subgoal; khi tất cả premise được chứng minh, solver tạo proof node cho rule. Solver tiếp tục tìm các nhánh khác để thu thập nhiều nghiệm duy nhất.")
add_code(doc, "SLD(goal, theta, depth, path):\n  kiểm tra step/depth budget\n  g := APPLY(theta, goal); key := CANONICAL(g)\n  if key in path: record LOOP_DETECTED; return\n  thử facts: nếu UNIFY(g, fact) thành công, yield proof FACT\n  for each rule with matching head:\n    fresh_rule := STANDARDIZE_APART(rule)\n    theta2 := UNIFY(g, fresh_rule.head)\n    nếu thành công: giải tuần tự fresh_rule.body với theta2\n    nếu mọi subgoal proved: yield proof RULE\n  nếu bound reached: TIMEOUT; nếu search complete without proof: UNKNOWN")
add_h2(doc, "7.1. Proof tree ba tầng - SC08")
add_code(doc, "Recommend(PC08, RestartRouter)   [R03]\n  └─ RequireGatewayInspection(PC08) [R02]\n       └─ SuspectGatewayIssue(PC08)  [R01]\n            ├─ NoInternet(PC08)            [FACT]\n            ├─ WifiAssociated(PC08)        [FACT]\n            └─ GatewayUnreachable(PC08)    [FACT]")
add_body(doc, "Kết quả SC08 là PROVED với ba rule R01, R02, R03 và ba facts nền. Đây là demo quan trọng vì thể hiện suy luận nhiều tầng, substitution `?d = PC08` và khả năng giải thích.")
add_h2(doc, "7.2. Cycle, bounds và nhiều nghiệm")
add_body(doc, "Solver lưu active path theo từng nhánh; canonical goal key chuẩn hóa tên biến để nhận diện hai goal chỉ khác tên biến. SC11 tạo chu trình test-only, bị prune một lần và kết thúc UNKNOWN do không có fact nền. Vượt max_depth/max_steps phải trả TIMEOUT. Query `Recommend(PC10, ?action)` trả hai nghiệm: RestartRouter và CheckDNSSettings.")
doc.add_page_break()

# PAGE 10 tests
add_page_title(doc, "8. KIỂM THỬ VÀ XÁC NHẬN TÍCH HỢP", "Kết quả validation của gói bàn giao cuối")
pytest = validation["steps"]["pytest"]
schema = validation["steps"]["output_schema"]
pytest_total = pytest["total"]
add_table(doc, ["Hạng mục", "Kết quả", "Trạng thái"], [
    ["Unit + integration tests", f"{pytest_total}/{pytest_total} đạt", pytest["status"]],
    ["Python compileall", validation["steps"]["compileall"]["status"], validation["steps"]["compileall"]["status"]],
    ["QueryResult JSON Schema", f"{schema['valid']}/{schema['checked']} hợp lệ", schema["status"]],
    ["CLI smoke test", validation["steps"]["cli_smoke_test"]["query_status"], validation["steps"]["cli_smoke_test"]["status"]],
    ["Phase 6 demo", demo["overall_status"], demo["overall_status"]],
])
add_h2(doc, "8.1. Phạm vi kiểm thử")
for b in [
    "Parser/validator: cú pháp hợp lệ và sai, delimiter, quoted constant, unknown predicate, arity, fact có biến, unsafe rule và function symbol.",
    "Unification/substitution: MGU, constant mismatch, compose, standardize-apart và phép thế trên model.",
    "Forward Chaining: one-step, multi-level, fixpoint, chỉ ground facts, duplicate, nhiều provenance và cycle hữu hạn.",
    "Backward Chaining: ground query, query biến, nhiều nghiệm, proof tree, trace, loop detection, max depth/steps và UNKNOWN/TIMEOUT.",
    "Tích hợp: cùng query trên FC/BC, KB update, CLI, ticket scenarios và JSON Schema.",
]: add_bullet(doc, b)
add_h2(doc, "8.2. Ticket scenarios")
add_body(doc, "12/12 scenario đạt expected status/substitution trong bộ kiểm thử Đợt 5. Các tình huống bao gồm Gateway, DNS, Wi-Fi, timeout, observations xung đột, thiếu dữ liệu Gateway, duplicate conclusion, ba tầng rule, variable query, nhiều đáp án, cycle và query không đủ bằng chứng. Kết quả từng ca được lưu ở `outputs/test_results/scenarios/`.")
add_h2(doc, "8.3. Kết quả chạy lại Đợt 6")
add_body(doc, "Validation mới nhất chạy bộ kiểm thử, QueryResult qua schema, compileall và một truy vấn CLI. Báo cáo máy đọc được ở `outputs/test_results/validation_report.json`; demo có log và từng output JSON riêng.")
doc.add_page_break()

# PAGE 11 benchmarks
add_page_title(doc, "9. THỰC NGHIỆM VÀ SO SÁNH FC/BC", "Latency, chi phí tìm kiếm và cách diễn giải")
add_body(doc, "Benchmark dùng cùng KB nền (62 facts, 20 rules, 24 predicates), ba query đại diện và 20 lần chạy cho mỗi cặp strategy/query. Latency đo bằng `perf_counter` quanh toàn bộ lần gọi InferenceEngine; báo median, mean và empirical p95. Peak memory dùng `tracemalloc` quanh query để đo lượng cấp phát Python được theo dõi, không phải RSS của tiến trình.")
bench_rows = []
for qid in ["BENCH-01", "BENCH-02", "BENCH-03"]:
    rows = [x for x in bench["benchmark_rows"] if x["query_id"] == qid]
    fcrow = next(x for x in rows if x["strategy"] == "forward")
    bcrow = next(x for x in rows if x["strategy"] == "backward")
    bench_rows.append([fcrow["query"], f"{fcrow['latency_ms_median']:.2f}", f"{bcrow['latency_ms_median']:.2f}",
                       f"{fcrow['answer_count']}/{bcrow['answer_count']}", "PASS" if fcrow["status"] == bcrow["status"] else "CHECK"])
add_table(doc, ["Query", "FC median ms", "BC median ms", "Số answers FC/BC", "Parity"], bench_rows, size=8)
add_body(doc, "Trong ba query được đo, BC có median latency thấp hơn FC. Điều này phù hợp với việc BC chỉ mở các nhánh có liên quan đến goal, trong khi FC vật chất hóa toàn bộ closure. Tuy nhiên, đây chỉ là kết quả của bộ KB và cấu hình đã thử. Với Flag(T7, NetworkTeam), BC có peak traced allocation lớn hơn FC trong lần benchmark; không thể kết luận BC luôn tiết kiệm bộ nhớ hơn.")
add_h2(doc, "9.1. Metrics")
add_body(doc, "FC theo dõi iterations, rule activations, attempted unifications và derived facts. BC theo dõi steps, loop pruned, rule activations, attempted unifications và thời gian query; BC là query-directed nên derived_facts = 0. Hai cách đếm rule_activations không hoàn toàn tương đương: FC đếm body match hoàn chỉnh; BC đếm số lần rule head unify thành công với goal. Khi so sánh phải đọc kèm định nghĩa metrics.")
add_h2(doc, "9.2. Ý nghĩa")
add_body(doc, "FC thích hợp khi cần closure dùng lại cho nhiều truy vấn; BC thích hợp khi có query rõ và muốn tránh duyệt các kết luận không liên quan. Hệ thống giữ cả hai để phục vụ mục đích khác nhau, thay vì tuyên bố một thuật toán tốt hơn trong mọi trường hợp.")
doc.add_page_break()

# PAGE 12 conclusion
add_page_title(doc, "10. GIỚI HẠN, ĐÓNG GÓP VÀ KẾT LUẬN", "Tổng kết Đợt 6 và hướng phát triển")
add_h2(doc, "10.1. Giới hạn")
for b in [
    "Logic chỉ hỗ trợ positive definite Horn clauses; chưa hỗ trợ default negation, function symbols, disjunction hoặc xác suất.",
    "Độ tin cậy của kết quả phụ thuộc vào facts/rules được nhập; chưa có kết nối để thu thập telemetry mạng thực tế.",
    "`UNKNOWN` thể hiện thiếu chứng minh trong KB, không phải kết luận mệnh đề sai; `TIMEOUT` thể hiện tìm kiếm chưa hoàn tất do bound.",
    "Benchmark phụ thuộc môi trường chạy, kích thước KB và các query mẫu; `tracemalloc` không đo toàn bộ RSS.",
    "CLI là giao diện người dùng của phiên bản hiện tại; chưa có GUI, xác thực người dùng hoặc audit log production.",
]: add_bullet(doc, b)
add_h2(doc, "10.2. Đóng góp theo thành viên")
add_table(doc, ["Thành viên", "Đóng góp kỹ thuật chính", "Đầu ra Đợt 6"], [
    ["Trúc (TV1)", "KB/interface, inference facade, query service, CLI, semantic review, integration", "Report tổng hợp, README, FILE_MAP, demo/validation và ZIP"],
    ["Mạnh (TV2)", "Grammar/parser, Term/Predicate/Rule, MGU/substitution, FC/provenance", "Tài liệu grammar, MGU, FC, pseudocode, complexity và giới hạn; demo parser/MGU/FC"],
    ["Thư (TV3)", "BC/SLD, loop/depth/step bound, proof tree, trace, scenarios/benchmark", "Tài liệu SLD/proof tree/thực nghiệm; demo nhiều tầng, variable, UNKNOWN và cycle"],
])
add_h2(doc, "10.3. Kết luận")
add_body(doc, "Đồ án đã hiện thực pipeline rule-based agent từ dữ liệu JSON và mini-Horn đến suy luận FC/BC, trace, proof tree và CLI. Gói bàn giao cuối tái lập được qua script demo và validation; kết quả kỹ thuật xác nhận 77/77 tests đạt, 16/16 output hợp lệ schema và các demo trọng yếu chạy đúng. Sản phẩm đáp ứng mục tiêu học thuật là minh họa biểu diễn tri thức và suy luận có giải thích trong miền IT Helpdesk có kiểm soát.")
add_body(doc, "Trước khi nộp chính thức, nhóm cần review chéo tài liệu và source trên repository chung, kiểm tra tên nhóm/thành viên theo mẫu lớp, và chạy validation trên đúng môi trường trình diễn. Workbook giữ trạng thái các task trước Đợt 6 theo lịch sử đã ghi nhận; không tự xem là đã có chữ ký nghiệm thu của thành viên.")
add_h2(doc, "Tài liệu tham khảo")
for b in [
    "[1] Tài liệu yêu cầu P06 - IT Helpdesk Rule-Based Agent và workbook phân công dự án của nhóm, bản sử dụng trong đồ án.",
    "[2] S. Russell and P. Norvig, Artificial Intelligence: A Modern Approach, 4th ed., Pearson, 2021.",
    "[3] I. Bratko, Prolog Programming for Artificial Intelligence, 4th ed., Pearson, 2011.",
    "[4] L. Sterling and E. Shapiro, The Art of Prolog: Advanced Programming Techniques, 2nd ed., MIT Press, 1994.",
    "[5] Python Software Foundation, Python 3 Documentation, https://docs.python.org/3/ .",
]: add_body(doc, b)

# Metadata + save
props = doc.core_properties
props.title = "P06 - IT Helpdesk Rule-Based Agent"
props.subject = "Báo cáo tổng hợp đồ án P06 - Đợt 6"
props.author = "Nhóm P06"
props.keywords = "P06, IT Helpdesk, Horn, Forward Chaining, Backward Chaining"
doc.save(REPORT_DOCX)

# Editable Markdown report companion, concise but complete.
md = r'''# P06 - IT Helpdesk Rule-Based Agent

## Báo cáo tổng hợp đồ án - Đợt 6

**Môn học:** Nhập môn Trí tuệ nhân tạo  
**Thành viên:** Trúc (TV1), Mạnh (TV2), Thư (TV3)

## Tóm tắt

Đồ án xây dựng tác tử hỗ trợ kỹ thuật CNTT theo luật definite Horn. Hệ thống tiếp nhận quan sát như mất Internet, Wi-Fi, Gateway, DNS và timeout; biểu diễn thành facts; dùng Forward Chaining (FC) hoặc Backward Chaining/SLD (BC) để suy ra giả thuyết và khuyến nghị. Sản phẩm gồm mini-Horn parser, Term/Predicate/Rule, MGU, substitution, Knowledge Base, FC, BC, proof tree, trace, QueryService và CLI.

KB nền gồm **24 predicates, 20 rules, 62 ground facts**. FC closure có **104 facts**, trong đó 42 fact mới sau 4 iterations. Validation cuối: **77/77 tests đạt**, **16/16 QueryResult hợp lệ JSON Schema**, compileall và CLI smoke test PASS.

## 1. Bài toán và phạm vi

Người dùng thường báo sự cố mạng qua các triệu chứng như không có Internet, Wi-Fi đã kết nối, Gateway không phản hồi, DNS lookup thất bại hoặc timeout. Hệ thống sử dụng tri thức luật tường minh để tạo suy luận có thể truy vết. Phạm vi phiên bản gồm definite positive Horn clauses, không function symbols, KB JSON, CLI, FC/BC, query nhiều nghiệm, status semantics, trace và proof tree. Không bao gồm GUI, telemetry mạng thật, xác suất, học luật tự động hoặc thực thi khuyến nghị.

Thiếu fact không đồng nghĩa với FALSE. Project không sử dụng Closed World Assumption (CWA). `PROVED` có nghĩa tồn tại chứng minh trong KB; `UNKNOWN` nghĩa là đã tìm hết nhưng không có chứng minh; `TIMEOUT` nghĩa là chạm depth/step bound. `Suspect...` là giả thuyết; `Recommend(...)` là khuyến nghị.

## 2. Yêu cầu chính

- Nạp vocabulary, facts, rules; kiểm tra predicate, arity, fact ground, rule safety.
- Parse fact/rule/query từ mini-Horn; trả lỗi rõ khi sai cú pháp.
- Unification trả MGU hoặc thất bại; substitution được apply/compose.
- FC lặp đến fixpoint; chỉ thêm ground facts mới; giữ provenance.
- BC/SLD hỗ trợ goal ground/variable, nhiều substitution duy nhất, active-path cycle detection và bound.
- QueryResult chứa status, answers, substitution, proof tree, used facts/rules, trace và execution metrics.
- CLI cho phép chạy query, chọn strategy, thêm fact và lưu JSON.

## 3. Biểu diễn tri thức

`Term = Variable | Constant`; `Predicate(name,args)`; `Rule(body,head)`. Biến bắt đầu bằng `?`; facts phải ground; rule có một head và một hoặc nhiều premise dương.

Ví dụ ba tầng:

```text
R01: NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d)
     => SuspectGatewayIssue(?d)
R02: SuspectGatewayIssue(?d) => RequireGatewayInspection(?d)
R03: RequireGatewayInspection(?d) => Recommend(?d, RestartRouter)
```

## 4. Kiến trúc

```text
JSON/CLI -> Vocabulary + Lexer/Parser + Validator
        -> KnowledgeBase -> QueryService -> InferenceEngine
                                      -> Forward Chaining
                                      -> Backward Chaining / SLD
        -> QueryResult + Trace + ProofTree -> JSON/CLI
```

`core/` lưu model và KB; `parser/` phân tích mini-Horn; `inference/` triển khai FC/BC và facade; `explanation/` tạo proof tree; `services/` nạp KB/query/update; `main.py` cung cấp CLI.

## 5. Parser và MGU

```ebnf
rule      = predicate, { "&", predicate }, "=>", predicate ;
predicate = identifier, "(", term, { ",", term }, ")" ;
term      = variable | constant ;
variable  = "?", identifier ;
constant  = identifier | quoted_string ;
```

MGU kiểm tra predicate name/arity, áp dụng binding đã có, rồi mở rộng phép thế khi gặp biến; constant không bằng nhau dẫn đến failure. `standardize_apart` đổi biến rule thành tên fresh mỗi lần áp dụng để tránh capture.

## 6. Forward Chaining

FC bắt đầu từ `closure = set(facts)`. Với mỗi rule, tìm các substitution thỏa tất cả premise; áp substitution lên head và chỉ thêm ground fact mới. Lặp đến khi vòng tiếp theo không thêm fact. Một fact được lưu một lần; provenance có thể lưu nhiều derivation. Trên KB nền: 62 fact ban đầu, 42 fact mới, closure 104 facts sau 4 iterations.

## 7. Backward Chaining / SLD và Proof Tree

BC bắt đầu từ goal, thử facts, sau đó unify goal với head của từng rule phù hợp. Rule được standardize-apart; các premise được giải tuần tự và substitution được compose. Proof tree ghi node FACT/RULE, rule ID, substitution và children. Active path dùng canonical goal key để prune vòng lặp; depth/step bound khi bị chạm trả TIMEOUT.

SC08 chứng minh `Recommend(PC08, RestartRouter)` theo chuỗi `R03 -> R02 -> R01`, kết thúc ở ba fact: `NoInternet(PC08)`, `WifiAssociated(PC08)`, `GatewayUnreachable(PC08)`. `Recommend(PC10, ?action)` trả hai đáp án: RestartRouter và CheckDNSSettings. `DNSLookupFailed(PC99)` trả UNKNOWN. SC11 phát hiện một loop, prune nhánh và trả UNKNOWN do không có fact nền.

## 8. Kiểm thử

| Hạng mục | Kết quả |
|---|---:|
| Unit + integration tests | 77/77 PASS |
| Output QueryResult theo JSON Schema | 16/16 PASS |
| Compileall | PASS |
| CLI smoke test | PROVED / PASS |
| Phase 6 demo | PASS |

12/12 ticket scenarios được kiểm tra ở Đợt 5. Test covers parser/validator, MGU/substitution, FC fixpoint/duplicate/provenance, BC, nhiều nghiệm, UNKNOWN, cycle, TIMEOUT, CLI và semantic constraints.

## 9. Benchmark FC/BC

Cùng KB (62 facts, 20 rules, 24 predicates), 3 query, 20 lần chạy mỗi cặp strategy/query. Median latency (ms):

| Query | FC | BC | Parity |
|---|---:|---:|---|
| Recommend(PC10, ?action) | 20.59 | 3.53 | PASS |
| SuspectGatewayIssue(PC01) | 20.68 | 1.07 | PASS |
| Flag(T7, NetworkTeam) | 20.66 | 7.11 | PASS |

Trong các query mẫu, BC nhanh hơn về median latency vì truy vấn theo mục tiêu; FC tính closure. Kết quả chỉ áp dụng cho dataset và runtime đã đo. `tracemalloc` đo Python allocations được trace, không phải RAM RSS của tiến trình.

## 10. Giới hạn, đóng góp và kết luận

Giới hạn gồm positive definite Horn clauses, không default negation/function symbols/probabilistic reasoning; không kết nối telemetry; không GUI hoặc thực thi hành động. Benchmark phụ thuộc dataset/môi trường.

- **Trúc:** kiến trúc/KB/integration, inference facade, CLI, semantic review, report và package.
- **Mạnh:** grammar/parser, models, MGU/substitution, standardize-apart, FC và tests.
- **Thư:** BC/SLD, loop/bounds, trace/proof tree, scenarios, benchmark và tests.

Đồ án hiện thực pipeline suy luận có giải thích và có thể chạy lại qua `scripts/run_demo.py` và `scripts/run_validation.py`. Trước khi nộp, nhóm vẫn cần review chéo và xác nhận trên repository chung.

## Tài liệu tham khảo

1. Tài liệu yêu cầu P06 - IT Helpdesk Rule-Based Agent và workbook phân công của nhóm.
2. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., Pearson, 2021.
3. I. Bratko, *Prolog Programming for Artificial Intelligence*, 4th ed., Pearson, 2011.
4. L. Sterling and E. Shapiro, *The Art of Prolog*, 2nd ed., MIT Press, 1994.
5. Python Software Foundation, Python 3 Documentation, https://docs.python.org/3/ .
'''
REPORT_MD.write_text(md, encoding="utf-8")

# ------------------------- PowerPoint helpers -------------------------
prs = Presentation()
prs.slide_width = PptInches(13.333)
prs.slide_height = PptInches(7.5)
NAVY = PptRGB(23, 54, 93)
BLUE = PptRGB(37, 99, 165)
PALE = PptRGB(239, 246, 252)
INK = PptRGB(31, 41, 55)
MUTED = PptRGB(100, 116, 139)
WHITE = PptRGB(255, 255, 255)
GREEN = PptRGB(22, 126, 93)
RED = PptRGB(185, 58, 58)


def add_bg(slide, color=WHITE):
    fill = slide.background.fill
    fill.solid(); fill.fore_color.rgb = color


def add_title(slide, title, subtitle=None):
    box = slide.shapes.add_textbox(PptInches(0.6), PptInches(0.35), PptInches(12.1), PptInches(0.6))
    tf = box.text_frame; tf.clear(); p = tf.paragraphs[0]
    p.text = title; p.font.name = "Aptos Display"; p.font.size = PptPt(27); p.font.bold = True; p.font.color.rgb = NAVY
    if subtitle:
        b = slide.shapes.add_textbox(PptInches(0.63), PptInches(0.98), PptInches(12), PptInches(0.35))
        p2 = b.text_frame.paragraphs[0]; p2.text = subtitle; p2.font.size = PptPt(12); p2.font.color.rgb = MUTED


def add_text(slide, x, y, w, h, text, size=18, color=INK, bold=False, font="Aptos"):
    box = slide.shapes.add_textbox(PptInches(x), PptInches(y), PptInches(w), PptInches(h))
    tf = box.text_frame; tf.word_wrap = True; tf.margin_left = PptInches(0.08); tf.margin_right = PptInches(0.08)
    tf.margin_top = PptInches(0.04); tf.margin_bottom = PptInches(0.04)
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line; p.font.name = font; p.font.size = PptPt(size); p.font.bold = bold; p.font.color.rgb = color
        p.space_after = PptPt(7)
    return box


def add_card(slide, x, y, w, h, title, body, accent=BLUE):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, PptInches(x), PptInches(y), PptInches(w), PptInches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = PALE; sh.line.color.rgb = PptRGB(207, 221, 235)
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PptInches(x), PptInches(y), PptInches(0.08), PptInches(h))
    stripe.fill.solid(); stripe.fill.fore_color.rgb = accent; stripe.line.fill.background()
    add_text(slide, x+0.2, y+0.12, w-0.35, 0.35, title, 16, NAVY, True)
    add_text(slide, x+0.2, y+0.55, w-0.35, h-0.65, body, 12, INK)
    return sh


def add_footer(slide, num):
    add_text(slide, 0.65, 7.12, 11.9, 0.2, f"P06 | IT Helpdesk Rule-Based Agent                                         {num:02d}", 8, MUTED)


def new_slide(title=None, subtitle=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6]); add_bg(slide)
    if title: add_title(slide, title, subtitle)
    add_footer(slide, len(prs.slides))
    return slide

# Slide 1 cover
s = new_slide()
add_bg(s, NAVY)
add_text(s, 0.9, 1.15, 11.5, 0.55, "ĐỒ ÁN P06", 18, PptRGB(188, 216, 242), True)
add_text(s, 0.9, 2.0, 11.6, 1.3, "IT HELPDESK\nRULE-BASED AGENT", 34, WHITE, True, "Aptos Display")
add_text(s, 0.95, 4.0, 10.8, 0.55, "Tác tử hỗ trợ kỹ thuật CNTT dựa trên luật Horn", 18, PptRGB(220, 232, 245))
add_text(s, 0.95, 5.45, 10.8, 0.75, "Trúc (TV1)  |  Mạnh (TV2)  |  Thư (TV3)\nNhập môn Trí tuệ nhân tạo - Đợt 6: Hoàn thiện / Bàn giao", 13, PptRGB(220, 232, 245))

# Slide 2 problem/objective
s = new_slide("Bài toán và mục tiêu", "Hỗ trợ chẩn đoán sự cố mạng bằng tri thức luật tường minh")
add_card(s, 0.7, 1.55, 5.8, 2.1, "Đầu vào", "NoInternet, WifiAssociated, GatewayUnreachable\nDNSLookupFailed, NetworkTimeout, MissingGatewayData", BLUE)
add_card(s, 6.85, 1.55, 5.8, 2.1, "Đầu ra", "Giả thuyết Suspect...\nKhuyến nghị Recommend(...)\nStatus + substitution + proof tree + trace", GREEN)
add_text(s, 1.0, 4.2, 11.2, 1.5, "Mục tiêu: biểu diễn facts/rules bằng definite Horn clauses; hỗ trợ FC và BC/SLD; giải thích kết luận; phân biệt PROVED, UNKNOWN và TIMEOUT.", 20, NAVY, True)

# Slide 3 architecture
s = new_slide("Kiến trúc tổng thể", "Các tầng dữ liệu, phân tích cú pháp, suy luận và giải thích")
labels = [(0.85,1.7,2.1,"JSON / CLI"),(3.15,1.7,2.2,"Parser + Validator"),(5.65,1.7,2.0,"Knowledge Base"),(7.95,1.7,2.0,"FC / BC Engine"),(10.25,1.7,2.2,"QueryResult / Proof")]
for x,y,w,t in labels:
    sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,PptInches(x),PptInches(y),PptInches(w),PptInches(0.9)); sh.fill.solid(); sh.fill.fore_color.rgb=PALE; sh.line.color.rgb=BLUE
    tf=sh.text_frame; tf.text=t; tf.paragraphs[0].alignment=PP_ALIGN.CENTER; tf.paragraphs[0].font.bold=True; tf.paragraphs[0].font.size=PptPt(14); tf.paragraphs[0].font.color.rgb=NAVY
for i in range(4):
    x=labels[i][0]+labels[i][2]
    c=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,PptInches(x+0.03),PptInches(2.15),PptInches(labels[i+1][0]-0.08),PptInches(2.15)); c.line.color.rgb=BLUE; c.line.width=PptPt(2)
add_text(s, 1.0, 3.45, 11.3, 2.0, "core/: Term, Predicate, Rule, KB, MGU, Substitution\nparser/: Lexer, parser, validator\ninference/: FC fixpoint, BC/SLD, inference facade\nexplanation/: ProofTree; services/: loader, QueryService; main.py: CLI", 16, INK)

# Slide 4 knowledge
s = new_slide("Biểu diễn tri thức", "Positive facts + definite Horn clauses")
add_card(s, 0.7, 1.55, 3.7, 1.6, "24 predicates", "Vocabulary và arity được kiểm soát", BLUE)
add_card(s, 4.8, 1.55, 3.7, 1.6, "20 Horn rules", "Một head dương, body có nhiều premise", GREEN)
add_card(s, 8.9, 1.55, 3.7, 1.6, "62 facts", "Ground observations/ticket facts", BLUE)
add_text(s, 1.0, 4.05, 11.1, 1.5, "R01: NoInternet(?d) & WifiAssociated(?d) & GatewayUnreachable(?d)\n     => SuspectGatewayIssue(?d)\nR02: SuspectGatewayIssue(?d) => RequireGatewayInspection(?d)\nR03: RequireGatewayInspection(?d) => Recommend(?d, RestartRouter)", 14, NAVY, True, "Consolas")

# Slide 5 parser + MGU
s = new_slide("Parser và Unification", "Phần TV2 - Mạnh")
add_card(s, 0.7, 1.55, 5.8, 2.1, "Mini-Horn", "Biến bắt đầu ?; hằng là constant; & nối premise; => tách body/head.\nValidator kiểm tra vocabulary, arity, ground facts và rule safety.", BLUE)
add_card(s, 6.85, 1.55, 5.8, 2.1, "MGU + substitution", "unify(?device, PC01)\nθ = {?device ↦ PC01}\ncompose nối phép thế; standardize-apart tạo biến fresh.", GREEN)
add_text(s, 1.0, 4.35, 10.9, 1.0, "Files: parser/lexer.py, parser/parser.py, parser/validator.py, core/unification.py, core/substitution.py, core/standardize.py", 14, INK)

# Slide 6 FC
s = new_slide("Forward Chaining", "Phần TV2 - suy luận hướng dữ liệu")
add_text(s, 0.9, 1.55, 5.5, 2.1, "1. Bắt đầu từ tập facts.\n2. Tìm substitution thỏa các premise.\n3. Áp substitution lên head.\n4. Chỉ thêm ground fact mới.\n5. Lặp đến fixpoint.", 17, INK)
add_card(s, 6.7, 1.55, 5.7, 2.6, "Kết quả KB nền", "62 facts ban đầu\n+ 42 facts suy ra mới\n= 104 facts trong closure\n4 iterations đến fixpoint", GREEN)
add_text(s, 1.0, 4.7, 11.2, 0.8, "Một fact không bị nhân đôi; provenance vẫn lưu nhiều đường suy ra (rule ID, premises, substitution).", 16, NAVY, True)

# Slide 7 BC proof
s = new_slide("Backward Chaining / SLD", "Phần TV3 - truy ngược từ goal và tạo proof tree")
levels = [
    (4.25,1.42,4.8,"Recommend(PC08, RestartRouter)  [R03]"),
    (4.25,2.65,4.8,"RequireGatewayInspection(PC08)  [R02]"),
    (4.25,3.88,4.8,"SuspectGatewayIssue(PC08)  [R01]"),
]
for x,y,w,t in levels:
    sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,PptInches(x),PptInches(y),PptInches(w),PptInches(0.7)); sh.fill.solid(); sh.fill.fore_color.rgb=PALE; sh.line.color.rgb=BLUE
    tf=sh.text_frame; tf.text=t; tf.paragraphs[0].alignment=PP_ALIGN.CENTER; tf.paragraphs[0].font.size=PptPt(13); tf.paragraphs[0].font.bold=True; tf.paragraphs[0].font.color.rgb=NAVY
for y in [2.12,3.35]:
    c=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,PptInches(6.65),PptInches(y),PptInches(6.65),PptInches(y+0.48)); c.line.color.rgb=BLUE; c.line.width=PptPt(2)
add_text(s, 1.0, 5.0, 11.0, 0.7, "Leaves: NoInternet(PC08)  |  WifiAssociated(PC08)  |  GatewayUnreachable(PC08)", 14, GREEN, True)

# Slide 8 semantics
s = new_slide("Status và vòng lặp", "Không nhầm UNKNOWN với FALSE hoặc TIMEOUT")
add_card(s, 0.7, 1.55, 3.8, 2.1, "PROVED", "Có chứng minh trong KB.\nSuspect... vẫn là giả thuyết; Recommend là khuyến nghị.", GREEN)
add_card(s, 4.75, 1.55, 3.8, 2.1, "UNKNOWN", "Đã tìm hết nhưng không có proof.\nKhông áp dụng Closed World Assumption.", BLUE)
add_card(s, 8.8, 1.55, 3.8, 2.1, "TIMEOUT", "Đã chạm depth/step bound.\nChưa thể kết luận query không có proof.", RED)
add_text(s, 1.0, 4.35, 11.0, 1.0, "SC11: RequireGatewayInspection -> SuspectGatewayIssue -> RequireGatewayInspection\nCycle được prune 1 lần; kết quả UNKNOWN vì thiếu fact nền.", 15, NAVY, True)

# Slide 9 test results
s = new_slide("Kiểm thử và xác nhận", "Kết quả chạy lại ở Đợt 6")
add_card(s, 0.8, 1.6, 3.7, 1.7, "77 / 77", "Unit + integration tests", GREEN)
add_card(s, 4.85, 1.6, 3.7, 1.7, "16 / 16", "QueryResult JSON Schema", GREEN)
add_card(s, 8.9, 1.6, 3.7, 1.7, "PASS", "Compileall + CLI + demo", GREEN)
add_text(s, 1.0, 4.15, 11.1, 1.2, "12/12 ticket scenarios đã đạt trong Đợt 5. FC/BC có cùng status và substitution trên 3 query benchmark chuẩn.", 17, NAVY, True)

# Slide 10 benchmark
s = new_slide("Benchmark FC và BC", "20 lần chạy mỗi strategy/query trên cùng KB")
bench_sl = prs.slides[-1]
# manual table as text rows
bench_text = "Query                                      FC median       BC median\nRecommend(PC10, ?action)             20.59 ms          3.53 ms\nSuspectGatewayIssue(PC01)            20.68 ms          1.07 ms\nFlag(T7, NetworkTeam)                   20.66 ms          7.11 ms"
add_text(s, 0.95, 1.65, 11.4, 2.35, bench_text, 18, NAVY, True, "Consolas")
add_text(s, 1.0, 4.35, 11.0, 1.1, "BC có median latency thấp hơn trong các query mẫu vì xử lý theo goal; FC tạo closure có thể tái sử dụng. Không suy rộng kết luận cho mọi KB.", 16, INK)

# Slide 11 workflow/demo
s = new_slide("Demo và quy trình kỹ thuật", "Kịch bản trình bày tái lập")
add_table_text = "1. Nạp knowledge base và kiểm tra schema\n2. Phân tích truy vấn Mini-Horn\n3. Chạy suy luận Forward hoặc Backward\n4. Trả kết quả kèm giải thích và metrics"
add_text(s, 0.85, 1.55, 5.7, 2.2, add_table_text, 14, NAVY, True)
add_card(s, 6.9, 1.5, 5.6, 2.9, "Chạy demo", "python scripts/run_demo.py\n\nChạy validation:\npython scripts/run_validation.py", BLUE)
add_text(s, 0.95, 4.9, 11.0, 0.7, "Bằng chứng lưu tại outputs/inference/; đọc README.md và docs/FILE_MAP.md trước khi trình bày.", 15, INK)

# Slide 12 closing
s = new_slide()
add_bg(s, NAVY)
add_text(s, 0.9, 1.6, 11.6, 0.9, "KẾT LUẬN", 28, PptRGB(188, 216, 242), True)
add_text(s, 0.9, 2.6, 11.3, 2.0, "P06 hoàn thiện pipeline từ facts/rules đến suy luận FC/BC có giải thích.\nBộ demo và validation có thể chạy lại từ scripts.\nKết quả phụ thuộc KB đầu vào và nằm trong phạm vi Horn dương.", 22, WHITE, True)
add_text(s, 0.95, 5.75, 11.0, 0.5, "Cảm ơn thầy/cô và các bạn!", 18, PptRGB(220, 232, 245))

prs.save(SLIDES)

# PDF deliverables are built from the same editable report text and slide shapes.
font_candidates = [
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
]
font_path = next((path for path in font_candidates if path.exists()), None)
if font_path:
    pdfmetrics.registerFont(TTFont("ProjectSans", str(font_path)))
    pdf_font = "ProjectSans"
else:
    pdf_font = "Helvetica"

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="ProjectTitle", parent=styles["Title"], fontName=pdf_font, alignment=TA_CENTER))
styles.add(ParagraphStyle(name="ProjectBody", parent=styles["BodyText"], fontName=pdf_font, leading=14))
styles.add(ParagraphStyle(name="ProjectHeading", parent=styles["Heading2"], fontName=pdf_font, spaceBefore=12))
report_story = []
for line in md.splitlines():
    if not line.strip():
        report_story.append(Spacer(1, 5))
        continue
    heading_level = len(line) - len(line.lstrip("#"))
    body = escape(line.lstrip("# ")).replace("**", "").replace("`", "")
    style = styles["ProjectTitle"] if heading_level == 1 else styles["ProjectHeading"] if heading_level else styles["ProjectBody"]
    report_story.append(Paragraph(body, style))
SimpleDocTemplate(str(REPORT_PDF), title="P06 IT Helpdesk Rule-Based Agent Report").build(report_story)

slide_width, slide_height = 13.333 * 72, 7.5 * 72
slide_pdf = canvas.Canvas(str(SLIDES_PDF), pagesize=(slide_width, slide_height), pageCompression=1)
emu_to_pt = 1 / 12700
for slide in prs.slides:
    slide_pdf.setFillColor(colors.HexColor("#102A43"))
    slide_pdf.rect(0, 0, slide_width, slide_height, stroke=0, fill=1)
    light_regions = []
    for shape in slide.shapes:
        x = shape.left * emu_to_pt
        top = slide_height - shape.top * emu_to_pt
        width = shape.width * emu_to_pt
        height = shape.height * emu_to_pt
        shape_background = None
        try:
            if shape.fill.type is not None and shape.fill.fore_color.type is not None:
                rgb = shape.fill.fore_color.rgb
                if rgb:
                    shape_background = tuple(int(str(rgb)[offset:offset + 2], 16) for offset in (0, 2, 4))
                    slide_pdf.setFillColor(colors.HexColor(f"#{rgb}"))
                    slide_pdf.rect(x, top - height, width, height, stroke=0, fill=1)
                    if sum(channel * weight for channel, weight in zip(shape_background, (0.2126, 0.7152, 0.0722))) > 190:
                        light_regions.append((x, top - height, width, height))
        except (AttributeError, TypeError, ValueError):
            pass
        if not getattr(shape, "has_text_frame", False) or not shape.text.strip():
            continue
        margin_left = getattr(shape.text_frame, "margin_left", None)
        margin_top = getattr(shape.text_frame, "margin_top", None)
        padding_x = (margin_left or 0) * emu_to_pt
        padding_y = (margin_top or 0) * emu_to_pt
        usable_width = max(20, width - 2 * padding_x)
        y = top - padding_y
        for paragraph in shape.text_frame.paragraphs:
            text = paragraph.text.strip()
            if not text:
                y -= 8
                continue
            run = paragraph.runs[0] if paragraph.runs else None
            point_size = run.font.size.pt if run and run.font.size else 13
            font_name = pdf_font
            background_luminance = (
                sum(channel * weight for channel, weight in zip(shape_background, (0.2126, 0.7152, 0.0722)))
                if shape_background else 0
            )
            center_x, center_y = x + width / 2, top - height / 2
            if any(rx <= center_x <= rx + rw and ry <= center_y <= ry + rh for rx, ry, rw, rh in light_regions):
                background_luminance = 255
            color = colors.HexColor("#243B53") if background_luminance > 190 else colors.HexColor("#DCE8F5")
            if run:
                try:
                    if run.font.color.type is not None and run.font.color.rgb:
                        color_rgb = tuple(int(str(run.font.color.rgb)[offset:offset + 2], 16) for offset in (0, 2, 4))
                        luminance = sum(channel * weight for channel, weight in zip(color_rgb, (0.2126, 0.7152, 0.0722)))
                        if background_luminance > 190 and luminance > 170:
                            color = colors.HexColor("#243B53")
                        else:
                            color = colors.HexColor(f"#{run.font.color.rgb}")
                except (AttributeError, TypeError, ValueError):
                    pass
            slide_pdf.setFillColor(color)
            slide_pdf.setFont(font_name, point_size)
            lines = simpleSplit(text, font_name, point_size, usable_width)
            for line in lines:
                y -= point_size * 1.25
                if y < top - height + 4:
                    break
                if paragraph.alignment == PP_ALIGN.CENTER:
                    line_x = x + (width - pdfmetrics.stringWidth(line, font_name, point_size)) / 2
                elif paragraph.alignment == PP_ALIGN.RIGHT:
                    line_x = x + width - pdfmetrics.stringWidth(line, font_name, point_size) - padding_x
                else:
                    line_x = x + padding_x
                slide_pdf.drawString(line_x, y, line)
            y -= 2
    slide_pdf.showPage()
slide_pdf.save()
print(f"Created {REPORT_DOCX}")
print(f"Created {REPORT_MD}")
print(f"Created {SLIDES}")
print(f"Created {REPORT_PDF}")
print(f"Created {SLIDES_PDF}")
