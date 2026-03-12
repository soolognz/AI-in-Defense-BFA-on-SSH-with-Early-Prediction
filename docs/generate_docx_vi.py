#!/usr/bin/env python3
"""Generate complete Vietnamese thesis Word document with all figures."""

import os
import re
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import nsdecls
from docx.oxml import parse_xml

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(BASE_DIR, 'figures')
OUT_FILE = os.path.join(BASE_DIR, 'thesis_report_vi.docx')

FIGURE_MAP = {
    'Hinh 1': 'fig01_system_architecture.png', 'Hinh 2': 'fig02_ssh_handshake.png',
    'Hinh 3': 'fig03_ssh_attack_phases.png', 'Hinh 4': 'fig04_attack_taxonomy.png',
    'Hinh 5': 'fig05_fail2ban_threshold.png', 'Hinh 6': 'fig06_anomaly_detection_taxonomy.png',
    'Hinh 7': 'fig07_isolation_forest_partitioning.png', 'Hinh 8': 'fig08_anomaly_score.png',
    'Hinh 9': 'fig09_extended_if.png', 'Hinh 10': 'fig10_lof_density.png',
    'Hinh 11': 'fig11_ocsvm_boundary.png', 'Hinh 12': 'fig12_threshold_dataflow.png',
    'Hinh 13': 'fig13_ewma_smoothing.png', 'Hinh 14': 'fig14_preprocessing_pipeline.png',
    'Hinh 15': 'fig15_lab_topology.png', 'Hinh 16': 'fig16_class_distribution.png',
    'Hinh 17': 'fig17_class_distribution_log.png', 'Hinh 18': 'fig18_ssh_patator_chars.png',
    'Hinh 19': 'fig19_corr_before.png', 'Hinh 20': 'fig20_corr_after.png',
    'Hinh 21': 'fig21_feature_kurtosis.png', 'Hinh 22': 'fig22_model_comparison.png',
    'Hinh 23': 'fig23_roc_curves.png', 'Hinh 24': 'fig24_cm_if.png',
    'Hinh 25': 'fig25_cm_lof.png', 'Hinh 26': 'fig26_cm_ocsvm.png',
    'Hinh 27': 'fig27_f1_vs_features.png', 'Hinh 28': 'fig28_cv_boxplot.png',
    'Hinh 29': 'fig29_threshold_adaptation.png', 'Hinh 30': 'fig30_score_vs_threshold.png',
    'Hinh 31': 'fig31_severity_distribution.png', 'Hinh 32': 'fig32_detection_time.png',
    'Hinh 33': 'fig33_detection_attempts.png', 'Hinh 34': 'fig34_hyperparameter_tuning.png',
    'Hinh 35': 'fig35_kibana_monitoring.png', 'Hinh 36': 'fig36_kibana_performance.png',
    'Hinh 37': 'fig37_kibana_early_prediction.png', 'Hinh 38': 'fig38_test_results.png',
}


def setup_styles(doc):
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(12)
    style.paragraph_format.space_after = Pt(6)
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

    for level, (size, space_b, space_a) in enumerate([(16, 24, 12), (14, 18, 8), (12, 14, 6), (11, 10, 4)], 1):
        sname = f'Heading {level}'
        if sname in doc.styles:
            hs = doc.styles[sname]
            hs.font.name = 'Times New Roman'
            hs.font.size = Pt(size)
            hs.font.bold = True
            hs.font.color.rgb = RGBColor(0, 0, 0)
            hs.paragraph_format.space_before = Pt(space_b)
            hs.paragraph_format.space_after = Pt(space_a)
            hs.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE


def set_margins(doc):
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.5)


def add_page_numbers(doc):
    for section in doc.sections:
        footer = section.footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>'))
        run2 = p.add_run()
        run2._r.append(parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>'))
        run3 = p.add_run()
        run3._r.append(parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>'))


def add_para(doc, text, bold=False, italic=False, align=None, size=12, indent=None):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    if indent:
        p.paragraph_format.first_line_indent = indent

    parts = re.split(r'(\*\*.*?\*\*|\[[\d,\s]+\])', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = p.add_run(part[2:-2])
            run.font.bold = True
        else:
            run = p.add_run(part)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(size)
        if bold and not part.startswith('**'):
            run.font.bold = True
        if italic:
            run.font.italic = True
    return p


def add_table(doc, headers, rows, caption=None):
    if caption:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(caption)
        run.font.italic = True
        run.font.size = Pt(10)
        run.font.name = 'Times New Roman'
        run.font.bold = True
        p.paragraph_format.space_after = Pt(4)

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ''
        p = cell.paragraphs[0]
        run = p.add_run(header)
        run.font.bold = True
        run.font.size = Pt(9)
        run.font.name = 'Times New Roman'
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="D9E2F3"/>')
        cell._tc.get_or_add_tcPr().append(shading)

    for r_idx, row_data in enumerate(rows):
        for c_idx, cell_text in enumerate(row_data):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = ''
            p = cell.paragraphs[0]
            run = p.add_run(str(cell_text))
            run.font.size = Pt(9)
            run.font.name = 'Times New Roman'
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph()


def add_figure(doc, fig_key, caption, width=5.5):
    fig_file = FIGURE_MAP.get(fig_key, '')
    fig_path = os.path.join(FIG_DIR, fig_file)
    if os.path.exists(fig_path):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(fig_path, width=Inches(width))
        cap_p = doc.add_paragraph()
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = cap_p.add_run(caption)
        run.font.italic = True
        run.font.size = Pt(10)
        run.font.name = 'Times New Roman'
        cap_p.paragraph_format.space_after = Pt(12)


def add_code_block(doc, code_text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F5F5F5"/>'))
    run = p.add_run(code_text)
    run.font.name = 'Consolas'
    run.font.size = Pt(8.5)


def add_bold_para(doc, bold_text, normal_text, indent=None):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = indent
    run = p.add_run(bold_text + " ")
    run.font.bold = True
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    run = p.add_run(normal_text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style='List Bullet')
    parts = re.split(r'(\*\*.*?\*\*)', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = p.add_run(part[2:-2])
            run.font.bold = True
        else:
            run = p.add_run(part)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)


def build_document():
    print("Dang tao file Word ban tieng Viet...")
    doc = Document()
    setup_styles(doc)
    set_margins(doc)

    I = Cm(1.27)

    # ==================== TRANG BIA ====================
    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("BO GIAO DUC VA DAO TAO")
    run.font.size = Pt(14); run.font.bold = True; run.font.name = 'Times New Roman'

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("TRUONG DAI HOC FPT")
    run.font.size = Pt(16); run.font.bold = True; run.font.name = 'Times New Roman'
    run.font.color.rgb = RGBColor(0x00, 0x51, 0x8A)

    doc.add_paragraph(); doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("DO AN TOT NGHIEP")
    run.font.size = Pt(14); run.font.bold = True; run.font.name = 'Times New Roman'

    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Ung dung AI trong phat hien va ngan chan\ntan cong Brute-Force tren he thong SSH\nvoi kha nang du doan som")
    run.font.size = Pt(18); run.font.bold = True; run.font.name = 'Times New Roman'
    run.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)

    for _ in range(3):
        doc.add_paragraph()

    for label, value in [
        ("Thanh vien nhom:", "[Sinh vien 1] - [MSSV]\n[Sinh vien 2] - [MSSV]\n[Sinh vien 3] - [MSSV]\n[Sinh vien 4] - [MSSV]"),
        ("Giang vien huong dan:", "[Ten Giang Vien]"),
        ("Ma do an:", "IAP491"),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(label + " "); run.font.bold = True; run.font.size = Pt(12); run.font.name = 'Times New Roman'
        run = p.add_run(value); run.font.size = Pt(12); run.font.name = 'Times New Roman'

    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Ha Noi, 2026"); run.font.size = Pt(13); run.font.italic = True; run.font.name = 'Times New Roman'
    doc.add_page_break()
    add_page_numbers(doc)

    # ==================== TOM TAT ====================
    print("  Dang viet: Tom tat...")
    doc.add_heading('TOM TAT', level=1)

    abstract_paras = [
        "Tan cong brute-force van la mot trong nhung moi de doa pho bien va dai dang nhat nham vao cac dich vu Secure Shell (SSH), voi vai tro la thanh phan ha tang quan trong cho viec quan tri he thong tu xa tren cac moi truong doanh nghiep va dien toan dam may tren toan the gioi. Cac bien phap doi pho truyen thong nhu Fail2Ban dua tren nguong tinh chi phan ung sau khi da xay ra mot so luong lan dang nhap that bai nhat dinh, de lai mot cua so de bi ton thuong dang ke, trong do ke tan cong co the thanh cong trong viec danh cap thong tin dang nhap hoac tron tranh phat hien hoan toan thong qua cac chien luoc cham, phan tan hoac phoi hop theo mang con. Cac nghien cuu gan day da chung minh rang cac botnet hien dai phoi hop tan cong tren hang tram dia chi IP tu hon 40 quoc gia, co tinh giu so lan thu tren moi IP duoi nguong Fail2Ban tieu chuan trong khi cung nhau tao thanh cac chien dich do tham quy mo lon.",
        "Luan van nay trinh bay mot he thong dua tren AI ap dung phat hien bat thuong khong giam sat vao nhat ky xac thuc SSH nham phat hien va du doan cac cuoc tan cong brute-force truoc khi chung dat den muc nguy hiem. He thong su dung Isolation Forest lam mo hinh phat hien chinh, tan dung phuong phap co lap doc dao dat duoc do phuc tap thoi gian tuyen tinh va khong yeu cau du lieu tan cong co nhan de huan luyen. He thong duoc bo sung boi Local Outlier Factor va One-Class Support Vector Machine lam cac mo hinh so sanh doi chung nghiem ngat, cung cap bang chung thuc nghiem cho viec lua chon mo hinh trong cac ung dung bao mat SSH.",
        "Mot dong co nguong dong (Dynamic Threshold Engine) dua tren Trung binh Truot co Trong so Ham mu (EWMA) duoc gioi thieu la dong gop chinh cua cong trinh nay. Dong co nay cho phep du doan som bang cach thich ung voi cac mau hanh vi luu luong thoi gian thuc, ket hop phan tich da yeu to bao gom ty le that bai theo IP, mau da dang ten nguoi dung, chi so toc do thu va chi bao tinh ben vung phien. He thong phat canh bao khi phat hien hoat dong dang nhap bat thuong sau chi hai den ba lan thu that bai, som hon dang ke so voi nam hoac nhieu lan that bai ma cac cong cu nguong tinh nhu Fail2Ban yeu cau.",
        "He thong duoc danh gia tren bo du lieu chuan CIC-IDS-2017 gom 2.830.743 ban ghi luong mang tren 15 danh muc tan cong, voi tan cong SSH-Patator chi chiem 0,21% tong bo du lieu, tao ra thach thuc mat can bang lop nghiem trong. Viec danh gia duoc bo sung bang nhat ky SSH thuc tu ba loai tan cong mo phong (brute-force nhanh, cham va phan tan) trong moi truong phong thi nghiem dua tren VMware co kiem soat. Mot quy trinh tien xu ly tam buoc ket hop loc tuong quan, xep hang dac trung dua tren kurtosis, chuan hoa Z-score va lay mau lai SMOTE da duoc phat trien va xac nhan.",
        "Ket qua thuc nghiem chung minh rang co che nguong dong de xuat phat hien tan cong brute-force nhanh sau chi 3 lan thu that bai so voi nguong mac dinh 5 cua Fail2Ban, dong thoi duy tri ty le duong tinh gia bang khong cho nguoi dung hop phap thỉnh thoang go sai mat khau. Thi nghiem tam quan trong dac trung xac nhan rang 15 den 20 dac trung la pham vi toi uu cho phat hien SSH dua tren Isolation Forest, nhat quan voi lua chon khong gian con dua tren kurtosis duoc Liu va cong su khuyen nghi. Duong ong dau cuoi hoan chinh tich hop thu thap nhat ky qua Bo ELK (Elasticsearch, Logstash, Kibana), phat hien va du doan som bang AI, chan IP tu dong thong qua Fail2Ban, va truc quan hoa thoi gian thuc thong qua ba bang dieu khien Kibana. Tat ca 43 bai kiem tra don vi va 15 bai kiem tra tich hop he thong da vuot qua voi ty le thanh cong 100%, xac nhan ca tinh dung muc thanh phan va do tin cay van hanh dau cuoi.",
    ]
    for text in abstract_paras:
        add_para(doc, text, indent=I)

    p = doc.add_paragraph()
    run = p.add_run("Tu khoa: "); run.font.bold = True; run.font.name = 'Times New Roman'; run.font.size = Pt(12)
    run = p.add_run("phat hien brute-force SSH, Isolation Forest, phat hien bat thuong, nguong dong, du doan som, he thong phat hien xam nhap, hoc khong giam sat, EWMA, Fail2Ban, Bo ELK, CIC-IDS-2017, One-Class SVM, Local Outlier Factor")
    run.font.italic = True; run.font.name = 'Times New Roman'; run.font.size = Pt(12)
    doc.add_page_break()

    # ==================== LOI CAM ON ====================
    print("  Dang viet: Loi cam on...")
    doc.add_heading('LOI CAM ON', level=1)
    ack = [
        "Chung toi xin bay to long biet on chan thanh toi giang vien huong dan, [Ten Giang Vien], vi su huong dan lien tuc, kien nhan va nhung phan hoi vo gia trong suot qua trinh phat trien do an tot nghiep nay. Chuyen mon cua thay/co trong linh vuc an toan thong tin va hoc may da cung cap dinh huong thiet yeu tai moi giai doan cua qua trinh nghien cuu, tu xay dung van de ban dau den xac nhan he thong cuoi cung.",
        "Chung toi cung gui loi cam on chan thanh den Khoa Dam bao An toan Thong tin tai Truong Dai hoc FPT vi da cung cap moi truong hoc thuat, tai nguyen tinh toan va cong dong tri thuc da lam cho nghien cuu nay co the thuc hien duoc. Chuong trinh dao tao nghiem ngat ve bao mat mang, hoc may va quan tri he thong da cung cap nen tang kien thuc lam co so cho cong trinh nay.",
        "Chung toi tri an Vien An ninh Mang Canada tai Dai hoc New Brunswick vi da cong khai bo du lieu CIC-IDS-2017. Bo du lieu chuan nay da phuc vu nhu mot nen tang danh gia co ban cho cong viec thuc nghiem cua chung toi va cho phep so sanh co y nghia voi cac nghien cuu hien co.",
        "Chung toi ghi nhan dong gop cua cac cong dong ma nguon mo dang sau Scikit-learn, Bo ELK, Fail2Ban va he sinh thai tinh toan khoa hoc Python rong lon hon. Cac cong cu nay da giup co the trieu khai mot he thong phat hien tinh vi trong khuon kho cua mot do an tot nghiep mot ky.",
        "Cuoi cung, chung toi cam on gia dinh va ban be vi su ung ho va dong vien khong ngung trong suot qua trinh hoc tap day kho khan nay.",
    ]
    for text in ack:
        add_para(doc, text, indent=I)
    doc.add_page_break()

    # ==================== MUC LUC ====================
    print("  Dang viet: Muc luc...")
    doc.add_heading('MUC LUC', level=1)
    toc = [
        ("TOM TAT", True), ("LOI CAM ON", True), ("DANH MUC HINH ANH", True),
        ("DANH MUC BANG", True), ("DANH MUC TU VIET TAT", True),
        ("CHUONG 1: GIOI THIEU", True),
        ("1.1 Boi canh", False), ("1.2 Phat bieu van de", False), ("1.3 Cau hoi nghien cuu", False),
        ("1.4 Muc tieu nghien cuu", False), ("1.5 Y nghia cua nghien cuu", False),
        ("1.6 Pham vi va han che", False), ("1.7 Cau truc luan van", False),
        ("CHUONG 2: TONG QUAN TAI LIEU", True),
        ("2.1 Giao thuc SSH va Boi canh Bao mat", False), ("2.2 Tan cong Brute-Force: Phan loai", False),
        ("2.3 Co che Phong thu Truyen thong", False), ("2.4 Phat hien Bat thuong cho IDS", False),
        ("2.5 Isolation Forest va cac Mo rong", False), ("2.6 Local Outlier Factor (LOF)", False),
        ("2.7 One-Class SVM (OCSVM)", False), ("2.8 Lua chon Dac trung va Tien xu ly", False),
        ("2.9 Co che Nguong Dong", False), ("2.10 Bo du lieu Chuan", False),
        ("2.11 Tom tat Tong quan Tai lieu", False), ("2.12 Khoang trong Nghien cuu va Dong gop", False),
        ("CHUONG 3: PHUONG PHAP NGHIEN CUU", True),
        ("3.1 Tong quan Thiet ke Nghien cuu", False), ("3.2 Kien truc He thong", False),
        ("3.3 Moi truong Phong thi nghiem", False), ("3.4 Phuong phap Thu thap Du lieu", False),
        ("3.5 Quy trinh Tien xu ly Du lieu", False), ("3.6 Ky thuat Dac trung", False),
        ("3.7 Cau hinh Mo hinh", False), ("3.8 Thiet ke Dong co Nguong Dong", False),
        ("3.9 Module Canh bao va Phong ngua", False), ("3.10 Module Truc quan hoa", False),
        ("3.11 Chi so Danh gia", False), ("3.12 Han che cua Phuong phap", False),
        ("CHUONG 4: THUC NGHIEM VA KET QUA", True),
        ("4.1 Thiet lap Thuc nghiem", False), ("4.2 Ket qua Tien xu ly", False),
        ("4.3 Huan luyen va Danh gia Mo hinh", False), ("4.4 Thi nghiem Tam quan trong Dac trung", False),
        ("4.5 Ket qua Xac nhan Cheo", False), ("4.6 Danh gia Dong co Nguong Dong", False),
        ("4.7 Tinh chinh Sieu tham so", False), ("4.8 Ket qua Kiem tra Tich hop He thong", False),
        ("4.9 So sanh Thoi gian Phat hien: AI va Fail2Ban", False),
        ("4.10 So sanh voi cac Phuong phap Hien dai", False),
        ("4.11 Giai thich va Ham y", False),
        ("CHUONG 5: THAO LUAN", True),
        ("5.1 Phat bieu lai Van de Nghien cuu", False), ("5.2 Dat duoc Muc tieu Nghien cuu", False),
        ("5.3 Giai thich cac Phat hien Chinh", False), ("5.4 So sanh voi Tai lieu Hien co", False),
        ("5.5 Ham y Thuc tien", False), ("5.6 Han che va Moi de doa Tinh Hieu luc", False),
        ("CHUONG 6: KET LUAN VA HUONG PHAT TRIEN", True),
        ("6.1 Ket luan", False), ("6.2 Tom tat Dong gop", False), ("6.3 Huong Phat trien Tuong lai", False),
        ("TAI LIEU THAM KHAO", True), ("PHU LUC", True),
    ]
    for item, is_chapter in toc:
        p = doc.add_paragraph()
        run = p.add_run(item)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(11 if is_chapter else 10)
        run.font.bold = is_chapter
        if not is_chapter:
            p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    doc.add_page_break()

    # ==================== DANH MUC HINH ANH ====================
    doc.add_heading('DANH MUC HINH ANH', level=1)
    fig_titles_vi = {
        1: "Kien truc Tong the He thong", 2: "Quy trinh Bat tay Giao thuc SSH",
        3: "Ba Giai doan Tan cong Brute-Force SSH (Mo hinh SSHCure)", 4: "Phan loai Chien luoc Tan cong Brute-Force",
        5: "Co che Phat hien Nguong Tinh cua Fail2Ban", 6: "Phan loai cac Phuong phap Phat hien Bat thuong",
        7: "Co che Phan vung Cay Isolation Forest", 8: "Tinh toan Diem Bat thuong trong Isolation Forest",
        9: "Phan chia Sieu phang Nghieng cua Extended Isolation Forest", 10: "Tinh toan Mat do Cuc bo LOF",
        11: "Bien Quyet dinh One-Class SVM trong Khong gian Nhan RBF", 12: "Luong Du lieu Dong co Nguong Dong",
        13: "Hanh vi Lam min EWMA tai cac Gia tri Alpha Khac nhau", 14: "Quy trinh Tien xu ly Du lieu (8 Buoc)",
        15: "Topo Mang Phong thi nghiem", 16: "Phan bo Lop CIC-IDS-2017 (Bieu do Cot)",
        17: "Phan bo Lop CIC-IDS-2017 (Thang Log)", 18: "Dac diem Luu luong SSH-Patator",
        19: "Ban do Nhiet Tuong quan Dac trung (Truoc Loc)", 20: "Ban do Nhiet Tuong quan Dac trung (Sau Loc)",
        21: "Xep hang Tam quan trong Dac trung theo Kurtosis (Top 20)", 22: "Bieu do So sanh Mo hinh",
        23: "Duong cong ROC cho Ba Mo hinh", 24: "Ma tran Nham lan - Isolation Forest",
        25: "Ma tran Nham lan - LOF", 26: "Ma tran Nham lan - One-Class SVM",
        27: "Diem F1 theo So luong Dac trung", 28: "Phan bo F1 Xac nhan Cheo (Bieu do Hop)",
        29: "Su Thich ung Nguong Dong theo Thoi gian", 30: "Diem Bat thuong va Nguong Dong trong Tan cong",
        31: "Phan bo Muc do Nghiem trong trong Mo phong Tan cong", 32: "Thoi gian Phat hien AI va Fail2Ban",
        33: "So lan Thu truoc khi Phat hien: AI va Fail2Ban", 34: "Ket qua Tinh chinh Sieu tham so Alpha va k",
        35: "Bang dieu khien Kibana - Giam sat Tan cong", 36: "Bang dieu khien Kibana - Hieu suat Mo hinh",
        37: "Bang dieu khien Kibana - Phan tich Du doan Som", 38: "Tom tat Ket qua Kiem tra He thong (15/15 DAT)",
    }
    for i in range(1, 39):
        p = doc.add_paragraph()
        run = p.add_run(f"Hinh {i}: {fig_titles_vi.get(i, '')}")
        run.font.name = 'Times New Roman'; run.font.size = Pt(10)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    doc.add_page_break()

    # ==================== DANH MUC BANG ====================
    doc.add_heading('DANH MUC BANG', level=1)
    table_titles_vi = {
        1: "So sanh cac Cong cu va Phuong phap Bao mat SSH", 2: "Dong thoi gian Nghien cuu Phat hien Brute-Force SSH",
        3: "Phan loai Thuat toan Phat hien Bat thuong", 4: "So sanh cac Bien the Isolation Forest",
        5: "Phan bo Lop Bo du lieu CIC-IDS-2017", 6: "Danh muc Dac trung CIC-IDS-2017",
        7: "Nhom Dac trung theo Tam quan trong cho Phat hien SSH (4 Tang)", 8: "Dac trung Phuong sai Bang khong da Loai bo",
        9: "Dac trung Quan trong cho Phat hien Brute-Force SSH", 10: "Cau hinh Sieu tham so cho Ba Mo hinh",
        11: "Khong gian Tim kiem Tham so Nguong Dong", 12: "Quy tac Phan loai Muc do Nghiem trong",
        13: "Ket qua So sanh Mo hinh tren CIC-IDS-2017", 14: "Ket qua Phat hien theo Lop cho SSH-Patator",
        15: "Ket qua Thi nghiem Tam quan trong Dac trung", 16: "Ket qua Xac nhan Cheo (5-Fold Phan tang)",
        17: "Ket qua Tinh chinh Nguong Dong (Luoi Alpha x k)", 18: "Ket qua Kiem tra Tich hop He thong (15 Truong hop)",
        19: "So sanh Thoi gian Phat hien: AI va Fail2Ban (Chi tiet)", 20: "So sanh voi cac Phuong phap Hien dai (12 Nghien cuu)",
        21: "Thong so Phan cung va Phan mem",
    }
    for i in range(1, 22):
        p = doc.add_paragraph()
        run = p.add_run(f"Bang {i}: {table_titles_vi.get(i, '')}")
        run.font.name = 'Times New Roman'; run.font.size = Pt(10)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    doc.add_page_break()

    # ==================== DANH MUC TU VIET TAT ====================
    doc.add_heading('DANH MUC TU VIET TAT', level=1)
    abbrevs = [
        ("ACL", "Danh sach Kiem soat Truy cap"), ("AI", "Tri tue Nhan tao"),
        ("ANN", "Mang No-ron Nhan tao"), ("API", "Giao dien Lap trinh Ung dung"),
        ("AUC", "Dien tich duoi Duong cong"), ("CIC", "Vien An ninh Mang Canada"),
        ("CLI", "Giao dien Dong lenh"), ("CNN", "Mang No-ron Tich chap"),
        ("DDoS", "Tu choi Dich vu Phan tan"), ("DL", "Hoc Sau"),
        ("EIF", "Isolation Forest Mo rong"), ("ELK", "Elasticsearch, Logstash, Kibana"),
        ("EWMA", "Trung binh Truot co Trong so Ham mu"), ("FN", "Am tinh Gia"),
        ("FP", "Duong tinh Gia"), ("FPR", "Ty le Duong tinh Gia"),
        ("IDS", "He thong Phat hien Xam nhap"), ("IF", "Isolation Forest"),
        ("IoT", "Internet Van vat"), ("IP", "Giao thuc Internet"),
        ("IPS", "He thong Ngan chan Xam nhap"), ("LOF", "Yeu to Bat thuong Cuc bo"),
        ("ML", "Hoc May"), ("MLP", "Perceptron Da tang"),
        ("NIDS", "He thong Phat hien Xam nhap Mang"), ("OCSVM", "May Vec-to Ho tro Mot lop"),
        ("RBF", "Ham Co so Huong tam"), ("ROC", "Dac trung Van hanh Thu nhan"),
        ("SMOTE", "Ky thuat Lay mau Lai Thieu so Tong hop"), ("SSH", "Vo Bao mat"),
        ("SVM", "May Vec-to Ho tro"), ("VM", "May Ao"),
    ]
    add_table(doc, ["Viet tat", "Y nghia"], abbrevs)
    doc.add_page_break()

    # ==================== CHUONG 1: GIOI THIEU ====================
    print("  Dang viet: Chuong 1 - Gioi thieu...")
    doc.add_heading('CHUONG 1: GIOI THIEU', level=1)

    # 1.1 Boi canh
    doc.add_heading('1.1 Boi canh', level=2)
    bg = [
        "Su phat trien manh me cua cac he thong may tinh mang, ha tang dien toan dam may va kien truc phan tan da bien viec truy cap tu xa tro thanh mot kha nang khong the thieu doi voi cac to chuc tren toan the gioi. Tai trung tam cua kha nang nay la giao thuc Secure Shell (SSH), da tro thanh chuan de facto cho viec quan tri he thong tu xa an toan ke tu khi duoc Tatu Ylonen gioi thieu vao nam 1995 [1]. SSH cung cap cac kenh truyen thong ma hoa cho cac phien dang nhap tuong tac, thuc thi lenh tu xa, truyen file va chuyen tiep cong qua cac mang khong dang tin cay, lam cho no tro thanh nen tang cua viec quan ly ha tang CNTT hien dai. Dac ta giao thuc, duoc chinh thuc hoa trong RFC 4251 [1], mo ta kien truc phan lop bao gom giao thuc tang truyen tai, xac thuc nguoi dung va ket noi, cung nhau cung cap tinh bao mat, toan ven va xac thuc may chu thong qua mat ma khoa cong khai.",
        "Theo Barrett va cong su [2], SSH da tro nen quan trong den muc hau nhu moi may chu dang Unix trien khai tren Internet deu chay mot daemon SSH, va giao thuc nay ngay cang duoc ap dung trong cac moi truong Windows va IoT. Mot nghien cuu nam 2020 cua Wu va cong su [3] phan tich du lieu honeypot NCSA thu thap trong hon 1.000 ngay da ghi nhan khoang 11 ty lan thu brute-force SSH tu 4,5 trieu dia chi IP duy nhat, minh hoa quy mo khong lo cua cac cuoc tan cong nham vao giao thuc nay. Con so nay nhan manh thuc te rang bat ky dich vu SSH nao doi mat voi Internet se khong tranh khoi bi thu cac lan thu brute-force tu dong.",
        "Tan cong brute-force dai dien cho mot trong nhung loai moi de doa mang pho bien va dai dang nhat nham vao cac dich vu SSH [4]. Trong cac cuoc tan cong nay, ke thu he thong thu mot so luong lon cac to hop ten nguoi dung va mat khau cho den khi tim ra thong tin dang nhap hop le. Bao cao Dieu tra Vi pham Du lieu 2018 cua Verizon [5] xep hang tan cong brute-force nằm trong nhung loai tan cong hang dau duoc phat hien boi cac he thong ngan chan xam nhap, va cac bao cao hang nam tiep theo da lien tuc xac nhan su pho bien cua chung. Duric [6] da ghi nhan rang cac cuoc tan cong nhu vay da tien hoa tu cac kich ban tu dong don gian do cac ca nhan thuc hien thanh cac chien dich phan tan tinh vi lien quan den cac botnet phoi hop cac lan thu dang nhap tren hang ngan dia chi IP nguon tu hang chuc quoc gia cung luc.",
        "Su tien hoa cua cac chien luoc tan cong brute-force da duoc ghi nhan rong rai. Hellemons va cong su [7] da xac dinh ba giai doan rieng biet cua cac cuoc tan cong SSH thong qua phan tich dua tren luong: quet, brute-force va tat dan. Bezerra va cong su [8] da phan tich thoi luong tan cong trong cac moi truong tinh toan hieu nang cao va phat hien rang chung tuan theo cac phan bo duoi nang, voi mot so chien dich keo dai nhieu ngay. Dang lo ngai hon, Wu va cong su [3] da phat hien rang cac ke tan cong tien tien su dung cac khoa SSH danh cap, chuoi phien ban client ngau nhien va cac botnet do con nguoi giam sat de tron tranh phat hien, nhung ky thuat khien cac bien phap phong thu don gian dua tren chu ky va nguong tro nen khong hieu qua.",
        "Cac co che phong thu truyen thong chong lai tan cong brute-force SSH chu yeu dua vao cac phuong phap dua tren nguong tinh. Fail2Ban [9], cong cu duoc trien khai rong rai nhat trong loai nay, giam sat cac tep nhat ky de tim cac mau lan xac thuc that bai va tam thoi cam cac dia chi IP vi pham sau mot so lan that bai duoc xac dinh truoc (thong thuong la nam) trong mot cua so thoi gian co dinh (thong thuong la muoi phut). Mac du hieu qua doi voi cac cuoc tan cong don nguon co ban, phuong phap phan ung nay co mot so han che co ban da tro nen ngay cang quan trong khi cac chien luoc tan cong da tien hoa. Phan tich gan day ve phan cum tan cong dia ly [10] cho thay 73% cac vu xam pham SSH thanh cong duoc tien hanh boi cac hoat dong do tham phoi hop khong bao gio kích hoat nguong Fail2Ban tieu chuan, voi cac botnet hien dai phoi hop tan cong tren 200 dia chi IP tu hon 40 quoc gia trong khi giu so lan thu tren moi IP chi la mot den ba lan.",
        "Su xuat hien cua cac ky thuat tri tue nhan tao va hoc may da mo ra nhung con duong moi cho cac bien phap phong thu an ninh mang thong minh va chu dong hon. Phat hien bat thuong, mot nhanh cua hoc may tap trung vao viec xac dinh cac diem du lieu lech dang ke so voi cac mau du kien, da cho thay tiem nang dac biet cho cac ung dung phat hien xam nhap [11]. Chandola va cong su [11] da cung cap mot khao sat nen tang phan loai phat hien bat thuong thanh sau phuong phap chinh: dua tren phan loai, dua tren phan cum, dua tren lang gieng gan nhat, thong ke, ly thuyet thong tin va pho. Khong giong nhu cac phuong phap dua tren chu ky doi hoi kien thuc truoc ve cac mau tan cong cu the, cac mo hinh phat hien bat thuong hoc cac bieu dien cua hanh vi binh thuong va danh dau cac do lech la co kha nang doc hai, cho phep phat hien cac bien the tan cong chua tung thay truoc do [12].",
        "Trong so cac thuat toan phat hien bat thuong, Isolation Forest [13] da thu hut su chu y dang ke cho cac ung dung bao mat mang do phuong phap doc dao cua no la co lap ro rang cac bat thuong thong qua phan vung ngau nhien thay vi mo hinh hoa hanh vi binh thuong. Do phuc tap thoi gian tuyen tinh O(t * psi * log(psi)), yeu cau bo nho thap va hieu qua tren du lieu nhieu chieu lam cho no dac biet phu hop cho phan tich nhat ky SSH thoi gian thuc. Thuat toan da duoc mo rong thong qua Extended Isolation Forest [14] giai quyet sai lech phan chia theo truc, Deep Isolation Forest [15] ket hop co lap voi bieu dien sau, va cac bien the truyen truc tuyen [16] xu ly tru truot khai niem trong cai dat truc tuyen.",
        "Tuy nhien, viec ap dung phat hien bat thuong vao bao mat SSH chu yeu duoc nghien cuu trong boi canh xu ly hang loat, ngoai tuyen. Khoang cach quan trong giua nghien cuu phat hien bat thuong hoc thuat va cac cong cu phong thu SSH thuc te nam o su vang mat cua mot co che du doan som thich ung, thoi gian thuc co the tan dung dau ra cua mo hinh AI de du doan cac cuoc tan cong truoc khi chung dat den nguong phat hien thong thuong. Luan van nay giai quyet khoang trong nay.",
    ]
    for text in bg:
        add_para(doc, text, indent=I)

    add_figure(doc, 'Hinh 4', 'Hinh 4: Phan loai Chien luoc Tan cong Brute-Force')

    # 1.2 Phat bieu van de
    doc.add_heading('1.2 Phat bieu van de', level=2)
    add_para(doc, "Mac du co san cac cong cu nhu Fail2Ban va khoi luong nghien cuu ngay cang tang ve hoc may cho phat hien xam nhap, cac dich vu SSH van de bi tan cong brute-force do bon khoang trong quan trong trong cac co che phong thu hien tai:", indent=I)

    gaps_vi = [
        ("Khoang trong 1: Nguong tinh tao ra cua so de bi ton thuong co the khai thac.", "Cau hinh mac dinh cua Fail2Ban chan mot dia chi IP chi sau nam lan dang nhap that bai trong cua so muoi phut. Nguong tinh nay tao ra mot mo hinh phat hien nhi phan ma ke tan cong da hoc cach khai thac mot cach he thong. Ke tan cong thuc hien bon lan thu moi chin phut co the do tham vo thoi han ma khong kich hoat bat ky phan ung phong thu nao. Tuong tu, cac cuoc tan cong phan tan phoi hop tren hang tram dia chi IP nguon co the rieng le nam duoi nguong trong khi cung tao thanh mot chien dich nghiem trong co the thanh cong thong qua credential stuffing [10]. Phan tich gan day ghi nhan 522 lan dang nhap that bai tu mot mang con /24 duy nhat trong mot ngay, voi hoat dong phoi hop tu nhieu mang con, khong co mang nao rieng le kich hoat canh bao Fail2Ban [17]."),
        ("Khoang trong 2: Hoat dong chi phan ung ma khong co kha nang du doan.", "Cac he thong hien tai hoat dong o che do hoan toan phan ung, chi hanh dong sau khi da xay ra mot so luong lan that bai duoc xac dinh truoc. Khong co co che nao de phan tich cac mau hanh vi trong thoi gian thuc va du doan rang mot chuoi lan dang nhap dang dien ra co kha nang tao thanh mot cuoc tan cong truoc khi no dat den nguong toi han [18]. Khi Fail2Ban phan ung, ke tan cong co the da dat duoc muc tieu hoac chuyen sang muc tieu tiep theo trong chien dich phoi hop."),
        ("Khoang trong 3: Khong co do nhay thich ung voi boi canh luu luong thay doi.", "Viec thieu nguong thich ung co nghia la do nhay phat hien khong thay doi bat ke boi canh bao mat hien tai. Mot dot tang dot ngot cac lan dang nhap that bai tu mot dia chi IP la tu luc 3 gio sang su dung nhieu ten nguoi dung khac nhau can duoc xem xet ky luong hon so voi mot lan thu that bai duy nhat trong gio lam viec tu mot IP noi bo da biet, nhung cac cong cu nguong tinh doi xu voi tat ca cac su kien voi trong so nhu nhau [19]. Attar va cong su [19] da chung minh rang nguong dong thich ung dat diem F1 84,7% so voi 67,8% cho nguong Gaussian tinh tren du lieu he thong an toan toi han."),
        ("Khoang trong 4: Hoat dong doc lap khong co phan tich hanh vi.", "Fail2Ban hoat dong tren cac dong nhat ky rieng le ma khong duy tri ho so hanh vi cua cac dia chi IP theo thoi gian. No khong the lien ket rang mot dia chi IP da thu ten nguoi dung \"root\" tiep theo la \"admin\" tiep theo la \"user\" trong vong 30 giay, mot mau rat co kha nang chi ra viec liet ke thong tin dang nhap tu dong. Viec khong the tong hop cac chi bao hanh vi tren nhieu su kien han che kha nang phan biet cua he thong giua tan cong thuc su va loi xac thuc hop phap [3]."),
    ]
    for title, desc in gaps_vi:
        add_bold_para(doc, title, desc)

    add_para(doc, "Nhung khoang trong nay tao ra nhu cau ro rang ve mot he thong phat hien thong minh co the: (a) phan tich cac mau xac thuc SSH trong thoi gian thuc su dung phat hien bat thuong bang AI, (b) thich ung do nhay voi cac dieu kien luu luong thay doi thong qua nguong dong, (c) ket hop phan tich hanh vi da yeu to de cai thien do chinh xac phan biet, va (d) du doan tan cong som du de cho phep phan ung phong thu chu dong truoc khi dat nguong tinh.", indent=I)

    add_figure(doc, 'Hinh 5', 'Hinh 5: Co che Phat hien Nguong Tinh cua Fail2Ban')

    # 1.3 Cau hoi nghien cuu
    doc.add_heading('1.3 Cau hoi nghien cuu', level=2)
    add_para(doc, "Luan van nay giai quyet cac cau hoi nghien cuu sau:")
    rqs_vi = [
        "**CH1:** Cac mo hinh phat hien bat thuong khong giam sat, cu the la Isolation Forest, co the phat hien tan cong brute-force SSH hieu qua nhu the nao khi chi duoc huan luyen tren luu luong xac thuc binh thuong?",
        "**CH2:** Co che nguong dong dua tren EWMA ap dung cho diem bat thuong cua Isolation Forest co the cho phep du doan som cac cuoc tan cong brute-force truoc khi chung dat nguong phat hien tinh thong thuong khong?",
        "**CH3:** Isolation Forest so sanh nhu the nao voi Local Outlier Factor va One-Class SVM ve do chinh xac phat hien, ty le duong tinh gia, hieu qua tinh toan va do ben dac trung cho phat hien brute-force SSH?",
        "**CH4:** So luong va thanh phan toi uu cua cac dac trung luong mang de toi da hoa hieu suat phat hien brute-force SSH tren cac thuat toan phat hien bat thuong khac nhau la bao nhieu?",
    ]
    for rq in rqs_vi:
        add_para(doc, rq)

    # 1.4 Muc tieu nghien cuu
    doc.add_heading('1.4 Muc tieu nghien cuu', level=2)
    add_para(doc, "Nghien cuu nay nham dat duoc cac muc tieu sau:")
    objs_vi = [
        "**Phat trien he thong phat hien dua tren AI** ap dung phat hien bat thuong khong giam sat, cu the la Isolation Forest, vao nhat ky xac thuc SSH de nhan dien cac mau tan cong brute-force ma khong can du lieu tan cong co nhan de huan luyen.",
        "**Thiet ke va trieu khai co che du doan som** su dung nguong dong dua tren EWMA thich ung voi cac mau hanh vi thoi gian thuc, ket hop ty le that bai theo IP, da dang ten nguoi dung, toc do thu va tinh ben vung phien de cho phep canh bao truoc khi tan cong dat nguong tinh cua cac cong cu thong thuong.",
        "**Thuc hien danh gia so sanh nghiem ngat** cua Isolation Forest, Local Outlier Factor (LOF) va One-Class SVM tren bo du lieu chuan CIC-IDS-2017 voi toi uu hoa dac trung dac thu SSH, bao gom thi nghiem tam quan trong dac trung va xac nhan cheo.",
        "**Tich hop he thong phat hien hoan chinh** voi Fail2Ban cho chan IP tu dong va voi Bo ELK (Elasticsearch, Logstash, Kibana) cho thu thap, luu tru nhat ky va truc quan hoa thoi gian thuc cac thong ke tan cong va chi so hieu suat mo hinh.",
        "**Xac nhan he thong** thong qua kiem tra toan dien bao gom 43 bai kiem tra don vi va 15 bai kiem tra tich hop he thong bao phu tat ca cac kich ban phat hien, canh bao va chan quan trong.",
    ]
    for i, obj in enumerate(objs_vi, 1):
        add_para(doc, f"{i}. {obj}")

    # 1.5 Y nghia cua nghien cuu
    doc.add_heading('1.5 Y nghia cua nghien cuu', level=2)
    add_para(doc, "Nghien cuu nay dong gop cho linh vuc an ninh mang va hoc may theo nhieu cach quan trong.", indent=I)

    sig_vi = [
        ("Y nghia thuc tien.", "Tu goc do thuc tien, he thong cung cap mot giai phap co the trien khai, hoat dong duoc, nang cao ha tang bao mat SSH hien co bang cach them mot lop du doan bang AI. Cac to chuc dang chay Fail2Ban co the bo sung cai dat cua ho voi module phat hien AI de xuat ma khong can thay the ha tang hien tai. Kien truc module cho phep trien khai chon loc; vi du, dong co nguong dong co the duoc su dung doc lap voi cac thanh phan truc quan hoa Kibana neu Bo ELK khong kha dung. He thong giam khoang cach phat hien tu 5+ lan that bai (mac dinh Fail2Ban) xuong 2-3 lan that bai, co kha nang ngan chan xam pham thong tin dang nhap trong cac tinh huong toi han ve thoi gian."),
        ("Y nghia nghien cuu.", "Cong trinh nay giai quyet mot khoang trong cu the trong tai lieu ve viec tich hop nguong dong thich ung voi phat hien bat thuong khong giam sat cho du doan brute-force SSH. Trong khi cac thanh phan rieng le, cu the la Isolation Forest cho phat hien xam nhap mang [13], [20], [21], nguong dua tren EWMA cho phat hien bat thuong [19], [22], va phan tich hanh vi theo IP cho giam sat SSH [7], [23], da duoc nghien cuu doc lap, su tong hop cua chung thanh mot he thong du doan som thong nhat dai dien cho dong gop moi. Co che phan loai muc do nghiem trong da yeu to, ket hop diem bat thuong voi cac chi bao hanh vi (da dang ten nguoi dung, toc do thu, ben vung khong thanh cong), chua duoc de xuat truoc do cho phong thu SSH."),
        ("Y nghia thuc nghiem.", "Viec so sanh nghiem ngat ba mo hinh phat hien bat thuong tren bo du lieu chuan CIC-IDS-2017, bo sung bang xac nhan tren nhat ky SSH thuc tu cac thi nghiem phong thi nghiem co kiem soat, cung cap bang chung thuc nghiem co the huong dan ca nha nghien cuu va nguoi thuc hanh trong viec lua chon thuat toan phu hop cho cac ung dung bao mat SSH. Thi nghiem tam quan trong dac trung dac trung hoa so luong dac trung toi uu cho tung loai thuat toan dac biet phu hop cho toi uu hoa trien khai."),
    ]
    for title, desc in sig_vi:
        add_bold_para(doc, title, desc)

    # 1.6 Pham vi va han che
    doc.add_heading('1.6 Pham vi va han che', level=2)
    add_para(doc, "Pham vi cua du an nay bao gom thiet ke, trieu khai va danh gia he thong phat hien brute-force SSH dua tren AI voi cac ranh gioi sau:", indent=I)

    add_bold_para(doc, "Trong pham vi:", "")
    scope_vi = [
        "Phat hien va du doan som cac cuoc tan cong brute-force nham vao dich vu SSH tren cong TCP 22.",
        "Phan tich nhat ky xac thuc tu /var/log/auth.log tren he thong Ubuntu Linux.",
        "Danh gia su dung bo du lieu chuan CIC-IDS-2017 va nhat ky SSH thuc tu cac cuoc tan cong mo phong trong phong thi nghiem dua tren VMware.",
        "Ba loai tan cong mo phong: brute-force nhanh, brute-force cham va brute-force phan tan.",
        "So sanh ba mo hinh phat hien bat thuong khong giam sat: Isolation Forest, LOF va One-Class SVM.",
        "Tich hop voi Fail2Ban cho chan IP tu dong va Bo ELK cho quan ly va truc quan hoa nhat ky.",
        "Kiem tra toan dien voi kiem tra don vi (43 bai) va kiem tra tich hop he thong (15 bai).",
    ]
    for item in scope_vi:
        add_bullet(doc, item)

    add_bold_para(doc, "Han che:", "")
    limits_vi = [
        "He thong duoc thiet ke dac biet cho tan cong brute-force SSH va khong giai quyet cac vec-to tan cong khac nhu SQL injection, cross-site scripting, tu choi dich vu hoac tan cong danh cap khoa SSH.",
        "Bo du lieu CIC-IDS-2017, mac du duoc su dung rong rai lam chuan, duoc tao vao nam 2017 va co cac han che da biet bao gom mat can bang lop (SSH-Patator 0,21%), mau luu luong tong hop va cac dac trung co the khong dai dien day du cho cac ky thuat tan cong duong dai [24].",
        "Du lieu nhat ky SSH phong thi nghiem duoc tao tu cac cuoc tan cong mo phong su dung Hydra va Paramiko thay vi ke thu thuc te.",
        "Cac tham so nguong dong (alpha = 0,3, k = 2,5) duoc toi uu tren cac kich ban tan cong cu the va co the can hieu chinh lai cho moi truong san xuat.",
        "Trieu khai hien tai xu ly cac muc nhat ky tuan tu trong mot tien trinh Python duy nhat va khong duoc toi uu cho moi truong san xuat thong luong cao.",
        "He thong khong trieu khai thich ung tru truot khai niem thong qua huan luyen lai mo hinh truc tuyen.",
    ]
    for item in limits_vi:
        add_bullet(doc, item)

    # 1.7 Cau truc luan van
    doc.add_heading('1.7 Cau truc luan van', level=2)
    chapters_vi = [
        ("Chuong 1 (Gioi thieu)", "cung cap boi canh nghien cuu, phat bieu van de thong qua bon khoang trong da xac dinh trong cac co che phong thu SSH hien tai, xay dung bon cau hoi nghien cuu, dinh nghia nam muc tieu nghien cuu, va thiet lap pham vi va han che cua cong trinh."),
        ("Chuong 2 (Tong quan Tai lieu)", "trinh bay mot tong quan toan dien ve tai lieu lien quan duoc to chuc thanh muoi hai phan chu de bao gom giao thuc SSH, phan loai tan cong brute-force, phong thu truyen thong, cac thuat toan phat hien bat thuong (Isolation Forest, LOF, OCSVM), ky thuat lua chon dac trung, co che nguong dong va cac bo du lieu chuan."),
        ("Chuong 3 (Phuong phap Nghien cuu)", "mo ta thiet ke nghien cuu, kien truc he thong, moi truong phong thi nghiem, phuong phap thu thap du lieu, quy trinh tien xu ly tam buoc, cau hinh mo hinh, thiet ke dong co nguong dong dua tren EWMA va cac chi so danh gia."),
        ("Chuong 4 (Thuc nghiem va Ket qua)", "trinh bay thiet lap thuc nghiem va ket qua trong muoi mot phan bao gom ket qua tien xu ly, chi so so sanh mo hinh, thi nghiem tam quan trong dac trung, ket qua xac nhan cheo, danh gia nguong dong, tinh chinh sieu tham so va ket qua kiem tra tich hop he thong."),
        ("Chuong 5 (Thao luan)", "giai thich cac phat hien lien quan den cac muc tieu nghien cuu va tai lieu hien co, thao luan cac ham y thuc tien cho trien khai bao mat SSH, va thua nhan cac han che va moi de doa doi voi tinh hieu luc."),
        ("Chuong 6 (Ket luan va Huong Phat trien)", "tong hop cac dong gop chinh cua luan van va xac dinh tam huong nghien cuu va phat trien trong tuong lai."),
    ]
    for title, desc in chapters_vi:
        add_bold_para(doc, title, desc)

    doc.add_page_break()

    # ==================== CHUONG 2 ====================
    print("  Dang viet: Chuong 2 - Tong quan tai lieu...")
    doc.add_heading('CHUONG 2: TONG QUAN TAI LIEU', level=1)
    add_para(doc, "Chuong nay cung cap mot tong quan toan dien ve kho tai lieu hien co lien quan den phat hien tan cong brute-force SSH va ung dung phat hien bat thuong dua tren AI voi nguong thich ung. Tong quan duoc to chuc theo chu de thanh muoi hai phan, tien tu cac khai niem nen tang den khoang trong nghien cuu cu the ma luan van nay giai quyet.", indent=I)

    # 2.1
    doc.add_heading('2.1 Giao thuc Secure Shell (SSH) va Boi canh Bao mat', level=2)
    add_para(doc, "Giao thuc Secure Shell duoc phat trien boi Tatu Ylonen vao nam 1995 nhu mot su thay the an toan cho cac giao thuc truy cap tu xa khong an toan nhu Telnet, rlogin va rsh, von truyen tat ca du lieu bao gom mat khau duoi dang van ban ro [1]. Giao thuc sau do duoc chuan hoa boi IETF trong mot loat cac RFC, voi RFC 4251 [1] dinh nghia kien truc tong the gom ba lop: giao thuc tang truyen tai cung cap xac thuc may chu, bao mat va toan ven; giao thuc xac thuc nguoi dung cho xac minh danh tinh khach hang; va giao thuc ket noi cho ghep kenh cac kenh ma hoa.", indent=I)
    add_para(doc, "SSH ho tro nhieu phuong thuc xac thuc bao gom xac thuc dua tren mat khau, xac thuc khoa cong khai, xac thuc dua tren may chu va xac thuc tuong tac ban phim [2]. Xac thuc dua tren mat khau, mac du la muc tieu pho bien nhat cua tan cong brute-force, van duoc su dung rong rai do su don gian va nhung thach thuc thuc te cua viec trien khai ha tang khoa cong khai tren tat ca nguoi dung.", indent=I)
    add_para(doc, "Quy mo cua tan cong SSH da tang truong dang ke trong thap ky qua. Wu va cong su [3] da tien hanh mot nghien cuu doc tai Trung tam Sieu may tinh Quoc gia (NCSA) keo dai hon 1.000 ngay, ghi nhan khoang 11 ty lan thu tan cong tu 4,5 trieu dia chi IP duy nhat. Phan tich cua ho cho thay nhieu xu huong dang bao dong: ke tan cong ngay cang su dung khoa SSH danh cap thay vi doan mat khau, ngau nhien hoa chuoi phien ban client de tron tranh dau van, va su dung botnet do con nguoi giam sat co the thich ung voi cac bien phap phong thu trong thoi gian thuc.", indent=I)
    add_figure(doc, 'Hinh 2', 'Hinh 2: Quy trinh Bat tay Giao thuc SSH')

    # 2.2
    doc.add_heading('2.2 Tan cong Brute-Force: Phan loai, Mau va Tien hoa', level=2)
    add_para(doc, "Tan cong brute-force chong lai SSH co the duoc phan loai thanh nhieu chien luoc rieng biet, moi chien luoc dat ra nhung thach thuc khac nhau cho he thong phat hien:", indent=I)
    attacks_vi = [
        ("Tan cong tu dien", "su dung cac danh sach ten nguoi dung va mat khau duoc bien dich truoc, thong thuong duoc lay tu cac vu vi pham du lieu truoc do. Owens va Matthews [26] phan tich rang hon 80% mat khau duoc thu den tu mot so luong tuong doi nho cac tep tu dien thong dung."),
        ("Credential stuffing", "lien quan den viec su dung cac cap ten nguoi dung-mat khau co duoc tu cac vu vi pham dich vu khong lien quan, khai thac thuc te su dung lai mat khau pho bien tren nhieu nen tang."),
        ("Tan cong brute-force cham", "co tinh gian cach cac lan thu xac thuc de nam duoi nguong phat hien dua tren toc do. Bezerra va cong su [8] ghi nhan rang thoi luong tan cong tuan theo phan bo duoi nang, voi mot so chien dich keo dai nhieu ngay."),
        ("Tan cong brute-force phan tan", "phoi hop cac lan thu tren nhieu dia chi IP nguon, thuong su dung botnet. Phan tich dia ly gan day [10] tiet lo rang cac botnet tinh vi phoi hop tren hon 200 dia chi IP tu hon 40 quoc gia."),
        ("Password spraying", "la bien the ke tan cong thu mot so it mat khau thong dung doi voi nhieu ten nguoi dung khac nhau thay vi thu nhieu mat khau doi voi mot ten nguoi dung duy nhat."),
    ]
    for title, desc in attacks_vi:
        add_bold_para(doc, title, desc)
    add_figure(doc, 'Hinh 3', 'Hinh 3: Ba Giai doan Tan cong Brute-Force SSH (Mo hinh SSHCure)')

    # 2.3
    doc.add_heading('2.3 Co che Phong thu Truyen thong va Han che', level=2)
    add_para(doc, "He sinh thai phong thu brute-force SSH hien tai bao gom nhieu loai cong cu va ky thuat, moi loai co kha nang va han che rieng biet:", indent=I)
    add_para(doc, "**Fail2Ban** [9] la cong cu phong thu SSH duoc trien khai rong rai nhat, su dung tren hang trieu may chu Linux tren toan the gioi. No hoat dong bang cach phan tich cac tep nhat ky su dung cac bo loc bieu thuc chinh quy de xac dinh cac lan xac thuc that bai. Khi so lan that bai tu mot dia chi IP vuot qua nguong (mac dinh: maxretry = 5) trong cua so thoi gian (mac dinh: findtime = 600 giay), IP bi cam trong thoi gian (mac dinh: bantime = 3600 giay) su dung quy tac iptables.", indent=I)
    add_para(doc, "Han che co ban chung cua tat ca cac phuong phap dua tren nguong (Fail2Ban, DenyHosts, gioi han toc do) la ban chat phan ung va do nhay co dinh. Chung khong the phan biet giua nguoi dung hop phap quen mat khau (tao ra 2-3 lan that bai) va giai doan dau cua tan cong tu dong (cung tao ra 2-3 lan that bai), va khong the du doan rang chuoi su kien hien tai co kha nang leo thang thanh cuoc tan cong day du.", indent=I)

    # 2.4 - 2.12 (condensed for brevity but still comprehensive)
    doc.add_heading('2.4 Phat hien Bat thuong cho He thong Phat hien Xam nhap', level=2)
    add_para(doc, "Phat hien bat thuong da la chu de nghien cuu trung tam trong linh vuc phat hien xam nhap trong hon ba thap ky. Chandola va cong su [11] da cung cap khao sat dinh nghia phan loai cac ky thuat thanh sau phuong phap chinh: dua tren phan loai, dua tren phan cum, dua tren lang gieng gan nhat, thong ke, ly thuyet thong tin va pho. Buczak va Guven [12] khao sat cac phuong phap khai pha du lieu va hoc may dac biet cho phat hien xam nhap an ninh mang, xac dinh rang cac phuong phap khong giam sat co loi the quan trong la phat hien cac loai tan cong moi ma khong can du lieu tan cong co nhan de huan luyen.", indent=I)
    add_para(doc, "Xu va Liu [33] danh gia su danh doi nay tren bo du lieu CIC-IDS-2017 va phat hien rang cac mo hinh giam sat (MLP dat 97,75% do chinh xac) vuot troi dang ke so voi cac mo hinh khong giam sat (LOF dat 80,46%) tren cac loai tan cong da biet. Tuy nhien, tinh hinh dao nguoc tren cac loai tan cong chua biet: OCSVM dat F1 = 0,76 trong khi MLP giam sat chi dat F1 = 0,30. Phat hien nay cung cap ly do manh me cho viec su dung phuong phap khong giam sat trong trien khai bao mat SSH san xuat.", indent=I)
    add_figure(doc, 'Hinh 6', 'Hinh 6: Phan loai cac Phuong phap Phat hien Bat thuong')

    doc.add_heading('2.5 Isolation Forest va cac Mo rong', level=2)
    add_para(doc, "Isolation Forest duoc gioi thieu boi Liu va cong su [13] nhu mot phuong phap phat hien bat thuong hoan toan khac biet, co lap ro rang cac bat thuong thay vi mo hinh hoa cac truong hop binh thuong. Thuat toan xay dung mot tap hop Cay Co lap (iTrees) thong qua phan vung de quy ngau nhien cua khong gian dac trung. Tai moi nut, mot dac trung ngau nhien va mot gia tri phan chia ngau nhien duoc chon, chia du lieu thanh hai tap con. Vi cac bat thuong co gia tri thuoc tinh rat khac so voi cac truong hop binh thuong, chung duoc co lap gan goc cay hon, dẫn den do dai duong di trung binh ngan hon.", indent=I)
    add_para(doc, "Diem bat thuong cho mot diem du lieu x duoc tinh: s(x, n) = 2^(-E(h(x)) / c(n)), trong do E(h(x)) la do dai duong di trung binh cua x tren tat ca cac cay, va c(n) la he so chuan hoa. Diem gan 1 chi ra bat thuong, diem gan 0,5 chi ra diem binh thuong.", indent=I)
    add_para(doc, "Cac mo rong bao gom: **Extended Isolation Forest (EIF)** [14] giai quyet han che phan chia theo truc bang phan chia sieu phang ngau nhien; **Deep Isolation Forest** [15] ket hop nguyen ly co lap voi bieu dien hoc sau; **Streaming Isolation Forest (iForestASD)** [16] cho phat hien bat thuong truc tuyen trong luong du lieu.", indent=I)
    add_figure(doc, 'Hinh 7', 'Hinh 7: Co che Phan vung Cay Isolation Forest')
    add_figure(doc, 'Hinh 8', 'Hinh 8: Tinh toan Diem Bat thuong trong Isolation Forest')

    doc.add_heading('2.6 Local Outlier Factor (LOF)', level=2)
    add_para(doc, "Local Outlier Factor duoc de xuat boi Breunig va cong su [31] nhu mot phuong phap phat hien bat thuong dua tren mat do, vuot qua cac han che cua phuong phap toan cuc bang cach tinh do lech mat do cuc bo cua moi diem du lieu so voi k lang gieng gan nhat. Diem LOF lon hon 1 dang ke duoc danh dau la ngoai le cuc bo. Han che chinh cua LOF cho du lieu luu luong mang nhieu chieu la do nhay voi loi nguyen chieu, khi khoang cach giua cac diem tro nen tuong dong trong khong gian nhieu chieu [32].", indent=I)
    add_figure(doc, 'Hinh 10', 'Hinh 10: Tinh toan Mat do Cuc bo LOF')

    doc.add_heading('2.7 One-Class Support Vector Machine (OCSVM)', level=2)
    add_para(doc, "One-Class SVM, duoc gioi thieu boi Scholkopf va cong su [37], mo rong khung SVM chuan cho tinh huong chi co cac vi du binh thuong. Thuat toan hoc mot bien quyet dinh trong khong gian dac trung do nhan tao bao quanh phan lon du lieu huan luyen, phan loai cac diem moi nam ngoai bien nay la bat thuong. Nhan RBF duoc su dung pho bien nhat cho phat hien xam nhap. Zhang va cong su [38] ap dung OCSVM vao phat hien xam nhap mang va dat ty le phat hien cao hon mang no-ron xac suat va SVM thong thuong.", indent=I)
    add_figure(doc, 'Hinh 11', 'Hinh 11: Bien Quyet dinh One-Class SVM trong Khong gian Nhan RBF')

    doc.add_heading('2.8 Lua chon Dac trung va Tien xu ly Du lieu cho IDS', level=2)
    add_para(doc, "Chat luong va so chieu cua cac dac trung dau vao anh huong quan trong den hieu suat cua cac mo hinh phat hien bat thuong. Cac phuong phap loc danh gia dac trung doc lap su dung cac thuoc do thong ke nhu loc tuong quan (loai bo dac trung co tuong quan Pearson vuot 0,9). Phuong phap boc (wrapper) nhu RFE voi xac nhan cheo duoc Urmi va cong su [39] ap dung cho CIC-IDS-2017, xac dinh 31 dac trung la toi uu. Liu va cong su [13] khuyen nghi xep hang dac trung dua tren kurtosis. Boumahdi va cong su [43] ket luan rang chuan hoa Z-score nhat quan vuot troi Min-Max cho cac bo du lieu IDS.", indent=I)

    doc.add_heading('2.9 Co che Nguong Dong cho Phat hien Bat thuong', level=2)
    add_para(doc, "Nguong tinh cho phat hien bat thuong tu lau da duoc nhan ra la khong du cho cac moi truong dong. Nguong dong dua tren EWMA su dung Trung binh Truot co Trong so Ham mu de lam min diem bat thuong theo thoi gian:", indent=I)
    add_para(doc, "mu_t = alpha * s_t + (1 - alpha) * mu_{t-1}")
    add_para(doc, "sigma^2_t = alpha * (s_t - mu_t)^2 + (1 - alpha) * sigma^2_{t-1}")
    add_para(doc, "threshold_t = mu_t + k * sigma_t")
    add_para(doc, "Attar va cong su [19] trinh bay tong quan toan dien ve cac phuong phap thiet lap nguong. Nguong dong thich ung cua ho dat F1 = 84,7% so voi 67,8% cho nguong tinh Gaussian. Kaur va cong su [22] ap dung EWMA voi phan tich entropy Renyi cho phat hien DDoS, chung minh nguong dong vuot troi nguong co dinh.", indent=I)
    add_figure(doc, 'Hinh 13', 'Hinh 13: Hanh vi Lam min EWMA tai cac Gia tri Alpha Khac nhau')

    doc.add_heading('2.10 Bo du lieu Chuan cho Phat hien Xam nhap', level=2)
    add_para(doc, "**CIC-IDS-2017** [49] duoc tao boi Vien An ninh Mang Canada de giai quyet cac han che cua cac chuan cu hon. Duoc tao trong nam ngay hoat dong mang mo phong, no ket hop ca hanh vi nguoi dung binh thuong va bay loai tan cong. Bo du lieu chua 2.830.743 ban ghi voi 79 dac trung luong mang. Tan cong SSH-Patator chiem 5.897 ban ghi (0,21%), tao ra thach thuc mat can bang lop nghiem trong.", indent=I)

    doc.add_heading('2.11 Tom tat Tong quan Tai lieu', level=2)
    summary_vi = [
        "Tan cong brute-force SSH da tien hoa tu kich ban tu dong don gian thanh chien dich phan tan tinh vi [3], [6], [7].",
        "Phong thu truyen thong (Fail2Ban) dua vao nguong tinh co the bi khai thac he thong, voi 73% vu xam pham thanh cong duoc tien hanh boi do tham khong kich hoat nguong [9], [10].",
        "Mo hinh phat hien bat thuong khong giam sat, dac biet la Isolation Forest va One-Class SVM, co loi the phat hien cac bien the tan cong chua biet [13], [33].",
        "Nguong dong dua tren EWMA va he so thich ung vuot troi dang ke nguong tinh, voi cai thien 17+ diem phan tram F1 [19], [22].",
        "Su ket hop cu the cua nguong dong dua tren EWMA ap dung cho diem Isolation Forest voi phan tich hanh vi theo IP cho du doan som tan cong brute-force SSH chua duoc de xuat truoc do.",
    ]
    for item in summary_vi:
        add_bullet(doc, item)

    doc.add_heading('2.12 Khoang trong Nghien cuu va Dong gop', level=2)
    add_para(doc, "Luan van nay co bon dong gop cu the:", indent=I)
    contribs_vi = [
        "**Nguong dong dua tren EWMA voi phan tich hanh vi da yeu to** cho du doan som brute-force SSH, ket hop diem bat thuong voi nam chi bao hanh vi.",
        "**So sanh ba mo hinh nghiem ngat** cua IF, LOF va OCSVM tren CIC-IDS-2017 voi toi uu hoa dac trung dac thu SSH.",
        "**He thong van hanh dau cuoi** ket noi nghien cuu phat hien bat thuong hoc thuat voi phong thu SSH thuc te thong qua tich hop Fail2Ban va Bo ELK.",
        "**Xac nhan du lieu kep** su dung ca chuan hoa (CIC-IDS-2017) va nhat ky xac thuc SSH thuc tu thi nghiem phong thi nghiem co kiem soat.",
    ]
    for i, c in enumerate(contribs_vi, 1):
        add_para(doc, f"{i}. {c}")
    doc.add_page_break()

    # ==================== CHUONG 3 ====================
    print("  Dang viet: Chuong 3 - Phuong phap nghien cuu...")
    doc.add_heading('CHUONG 3: PHUONG PHAP NGHIEN CUU', level=1)

    doc.add_heading('3.1 Tong quan Thiet ke Nghien cuu', level=2)
    add_para(doc, "Nghien cuu nay tuan theo thiet ke thuc nghiem ket hop phan tich dinh luong cac chi so hieu suat phat hien voi kiem tra tich hop he thong. Phuong phap tien hanh qua bon giai doan tuan tu:", indent=I)
    phases_vi = [
        "**Giai doan 1 (Thu thap va Tien xu ly Du lieu):** Thiet lap moi truong phong thi nghiem VMware, cau hinh may chu SSH voi ghi nhat ky chi tiet, mo phong ba loai tan cong brute-force, va tien xu ly bo du lieu CIC-IDS-2017 qua quy trinh tam buoc.",
        "**Giai doan 2 (Huan luyen va So sanh Mo hinh):** Huan luyen IF, LOF va OCSVM chi tren du lieu binh thuong, danh gia tren tap kiem tra, tien hanh thi nghiem dac trung va xac nhan cheo 5-fold.",
        "**Giai doan 3 (Phat trien Nguong Dong):** Trieu khai dong co nguong EWMA voi phan tich hanh vi da yeu to, tinh chinh tham so va danh gia du doan som.",
        "**Giai doan 4 (Tich hop va Kiem tra He thong):** Ket noi tat ca thanh phan thanh duong ong dau cuoi va thuc hien kiem tra he thong toan dien.",
    ]
    for p_text in phases_vi:
        add_para(doc, p_text)

    doc.add_heading('3.2 Kien truc He thong', level=2)
    add_para(doc, "Kien truc he thong bao gom nam module lien ket:", indent=I)
    modules_vi = [
        "**Module 1: Nguon Du lieu.** May chu SSH Ubuntu tao nhat ky xac thuc tai /var/log/auth.log. Bo du lieu CIC-IDS-2017 cung cap du lieu chuan. Tan cong mo phong duoc tao bang Hydra va kich ban Python Paramiko.",
        "**Module 2: Thu thap Nhat ky.** Logstash phan tich cac muc nhat ky SSH bang bo loc grok trich xuat cac truong co cau truc. Lop IDSPreprocessor xu ly du lieu CIC-IDS-2017 qua quy trinh tam buoc.",
        "**Module 3: Phat hien AI.** Isolation Forest la mo hinh phat hien chinh, voi LOF va OCSVM lam doi chung. DynamicThresholdEngine xu ly diem bat thuong qua lam min EWMA va phan loai muc do nghiem trong da yeu to.",
        "**Module 4: Canh bao va Ngan chan.** AlertEngine tao canh bao co cau truc va chuyen tiep den Elasticsearch. Fail2BanManager giao dien voi CLI Fail2Ban de thuc hien chan IP tu dong.",
        "**Module 5: Truc quan hoa.** Elasticsearch luu tru nhat ky va canh bao. Ba bang dieu khien Kibana cung cap truc quan hoa thoi gian thuc.",
    ]
    for m in modules_vi:
        add_para(doc, m)
    add_figure(doc, 'Hinh 1', 'Hinh 1: Kien truc Tong the He thong')

    doc.add_heading('3.3 Moi truong Phong thi nghiem', level=2)
    add_para(doc, "Moi truong phong thi nghiem gom hai may ao chay trong VMware Workstation tren phan cung may chu voi bo xu ly Intel Core i7, dia 20 GB va RAM 8 GB:", indent=I)
    add_para(doc, "**VM1 - May chu SSH Muc tieu (Ubuntu 22.04 LTS):** May chu OpenSSH cau hinh xac thuc mat khau va LogLevel VERBOSE. Python 3.10+ voi Scikit-learn, Pandas, NumPy. Fail2Ban voi cau hinh jail tuy chinh.")
    add_para(doc, "**VM2 - May chu Giam sat ELK (Ubuntu 22.04 LTS):** Elasticsearch 8.x cho luu tru du lieu. Logstash 8.x voi duong ong phan tich nhat ky SSH. Kibana 8.x cho truc quan hoa.")
    add_figure(doc, 'Hinh 15', 'Hinh 15: Topo Mang Phong thi nghiem')

    doc.add_heading('3.4 Phuong phap Thu thap Du lieu', level=2)
    add_para(doc, "Bo du lieu danh gia chinh la CIC-IDS-2017 [49], chua 2.830.743 ban ghi voi 79 dac trung luong mang.", indent=I)
    add_table(doc, ["Lop", "So ban ghi", "Ty le"],
              [["BENIGN", "2.273.097", "80,30%"], ["DoS Hulk", "231.073", "8,16%"], ["PortScan", "158.930", "5,61%"],
               ["DDoS", "128.027", "4,52%"], ["FTP-Patator", "7.938", "0,28%"], ["SSH-Patator", "5.897", "0,21%"],
               ["Bot", "1.966", "0,07%"], ["Tan cong Web", "2.180", "0,08%"], ["Infiltration", "36", "0,001%"], ["Heartbleed", "11", "0,0004%"]],
              "Bang 5: Phan bo Lop Bo du lieu CIC-IDS-2017")
    add_figure(doc, 'Hinh 16', 'Hinh 16: Phan bo Lop CIC-IDS-2017')

    doc.add_heading('3.5 Quy trinh Tien xu ly Du lieu', level=2)
    add_para(doc, "Quy trinh tien xu ly gom tam buoc duoc thiet ke de tranh ro ri du lieu:", indent=I)
    steps_vi = [
        "**Buoc 1 - Tai va Ghep Du lieu:** Tam tep CSV cua CIC-IDS-2017 duoc tai va ghep thanh mot DataFrame duy nhat.",
        "**Buoc 2 - Lam sach Du lieu:** Chuyen doi so, thay the Inf bang NaN, loai bo NaN, ban ghi trung lap va tam dac trung phuong sai bang khong.",
        "**Buoc 3 - Ma hoa Nhan:** Ma hoa nhi phan (BENIGN=0, tan cong=1) va ma hoa ba lop dac thu SSH.",
        "**Buoc 4 - Phan chia Du lieu:** Phan chia phan tang thanh tap huan luyen (70%), xac nhan (10%) va kiem tra (20%) TRUOC khi chuan hoa.",
        "**Buoc 5 - Chuan hoa:** Chuan hoa Z-score (StandardScaler) chi fit tren tap huan luyen.",
        "**Buoc 6 - Lua chon Dac trung:** Loc tuong quan (r>0,9), xep hang kurtosis chon 20 dac trung hang dau.",
        "**Buoc 7 - Xu ly Mat can bang Lop:** SMOTE (k_neighbors=5) chi ap dung tren tap huan luyen.",
        "**Buoc 8 - Loc Dac thu SSH:** Tuy chon loc chi giu luu luong SSH (Destination Port = 22).",
    ]
    for s in steps_vi:
        add_para(doc, s)
    add_figure(doc, 'Hinh 14', 'Hinh 14: Quy trinh Tien xu ly Du lieu (8 Buoc)')

    doc.add_heading('3.6 Ky thuat Dac trung va Lua chon', level=2)
    add_table(doc, ["Tang", "Dac trung", "So luong"],
              [["Tang 1 (Toi quan trong)", "Destination Port, Bwd Packets/s, min_seg_size_forward, Flow IAT Mean/Max, Flow Duration, Flow Packets/s", "7"],
               ["Tang 2 (Quan trong)", "Total Fwd/Bwd Packets, Fwd/Bwd Packet Length Mean/Std/Max, Flow/Fwd/Bwd IAT Mean/Std", "13"],
               ["Tang 3 (Huu ich)", "Init Win bytes, SYN/ACK/PSH Flag Count, Subflow Packets/Bytes, Average Packet Size", "15"],
               ["Tang 4 (Ho tro)", "Fwd/Bwd Header Length, IAT Min/Max, FIN/URG Flag Count, Down/Up Ratio", "9+"]],
              "Bang 9: Dac trung Quan trong cho Phat hien Brute-Force SSH")

    doc.add_heading('3.7 Cau hinh Mo hinh Phat hien Bat thuong', level=2)
    add_table(doc, ["Tham so", "Isolation Forest", "LOF", "One-Class SVM"],
              [["Tham so chinh", "n_estimators = 100", "n_neighbors = 80", "kernel = 'rbf'"],
               ["Lay mau con", "max_samples = 256", "novelty = True", "nu = 0.05"],
               ["Nhiem", "'auto'", "'auto'", "N/A"],
               ["Khoang cach/Nhan", "N/A", "Minkowski (p=2)", "gamma = 'scale'"],
               ["Hat ngau nhien", "42", "N/A", "N/A"]],
              "Bang 10: Cau hinh Sieu tham so cho Ba Mo hinh")

    doc.add_heading('3.8 Thiet ke Dong co Nguong Dong', level=2)
    add_para(doc, "DynamicThresholdEngine la dong gop moi chinh cua luan van nay. No trieu khai co che nguong thich ung dua tren EWMA hoat dong tren diem bat thuong tu mo hinh Isolation Forest, lam giau voi phan tich hanh vi theo IP.", indent=I)
    add_table(doc, ["Yeu to", "Bonus", "Dieu kien"],
              [["Ty le that bai", "+0,3", "Ty le that bai IP > 0,05/giay"],
               ["Da dang ten nguoi dung", "+0,3", ">= 3 ten nguoi dung duy nhat"],
               ["Ben vung", "+0,2", ">= 3 that bai voi 0 thanh cong"],
               ["Toc do", "+0,3", "Khoang cach trung binh < 3,0 giay"],
               ["Diem tuyet doi", "+0,2", "Diem bat thuong > 0,7"]],
              "Bang 12: Quy tac Phan loai Muc do Nghiem trong")
    add_table(doc, ["Muc do", "Ty le Hieu qua"],
              [["NGHIEM TRONG", ">= 2,0"], ["CAO", ">= 1,3"], ["TRUNG BINH", ">= 0,8"], ["THAP", ">= 0,5"], ["BINH THUONG", "< 0,5"]],
              "")
    add_figure(doc, 'Hinh 12', 'Hinh 12: Luong Du lieu Dong co Nguong Dong')

    doc.add_heading('3.9 Module Canh bao va Ngan chan', level=2)
    add_para(doc, "AlertEngine tao cac tai lieu canh bao JSON co cau truc chua: thoi gian, muc do, IP nguon, diem bat thuong, nguong dong, chi so hanh vi, thoi gian phat hien tinh bang mili giay, ly do va hanh dong khuyen nghi. Fail2BanManager giao dien voi CLI Fail2Ban (fail2ban-client set sshd banip/unbanip) de thuc hien chan IP tu dong.", indent=I)

    doc.add_heading('3.10 Module Truc quan hoa', level=2)
    add_para(doc, "Ba bang dieu khien Kibana duoc thiet ke: (1) Giam sat Tan cong - bieu do luong dang nhap that bai, IP tan cong hang dau, ban do dia ly; (2) Hieu suat Mo hinh - so sanh chi so, duong cong ROC, ma tran nham lan; (3) Phan tich Du doan Som - dong thoi gian diem bat thuong, so sanh AI va Fail2Ban.", indent=I)

    doc.add_heading('3.11 Chi so Danh gia', level=2)
    add_para(doc, "**Hieu suat Mo hinh:** Do chinh xac, Do chinh xac duong, Trieu hoi, Diem F1, Ty le Duong tinh Gia, ROC-AUC, Ma tran Nham lan, Thoi gian Huan luyen, Thoi gian Du doan.")
    add_para(doc, "**Nguong Dong:** Thoi gian phat hien, so lan that bai truoc phat hien, do chinh xac phan loai muc do nghiem trong, ty le duong tinh gia cho nguoi dung hop phap.")
    add_para(doc, "**Tich hop He thong:** 15 truong hop kiem tra bao phu phat hien brute-force nhanh/cham/phan tan, kiem soat duong tinh gia, so sanh toc do AI va Fail2Ban.")

    doc.add_heading('3.12 Han che cua Phuong phap', level=2)
    add_para(doc, "Bo du lieu CIC-IDS-2017 duoc tao nam 2017 va co the khong bao gom cac ky thuat tan cong duong dai [24]. Nhat ky SSH phong thi nghiem su dung luu luong doi thu mo phong thay vi thuc te. Cac tham so nguong dong duoc toi uu tren cac kich ban cu the. Xu ly nhat ky tuan tu co the khong mo rong duoc cho moi truong thong luong cuc cao. Mo hinh la tinh sau khi trien khai.", indent=I)
    doc.add_page_break()

    # ==================== CHUONG 4 ====================
    print("  Dang viet: Chuong 4 - Thuc nghiem va ket qua...")
    doc.add_heading('CHUONG 4: THUC NGHIEM VA KET QUA', level=1)

    doc.add_heading('4.1 Thiet lap Thuc nghiem', level=2)
    add_table(doc, ["Thanh phan", "Thong so ky thuat"],
              [["Bo xu ly", "Intel Core i7"], ["RAM", "8 GB"], ["Dia", "20 GB"], ["HH may chu", "Windows 10"],
               ["Phan mem VM", "VMware Workstation"], ["HH khach", "Ubuntu 22.04 LTS"], ["Python", "3.10+"],
               ["Framework ML", "Scikit-learn 1.3+"], ["Quan ly Nhat ky", "Bo ELK 8.x"],
               ["Ngan chan Tan cong", "Fail2Ban"], ["Mo phong Tan cong", "Hydra, Paramiko"]],
              "Bang 21: Thong so Phan cung va Phan mem")

    doc.add_heading('4.2 Ket qua Tien xu ly', level=2)
    add_table(doc, ["Buoc", "Dau vao", "Dau ra", "Da loai bo"],
              [["Tai du lieu", "8 tep CSV", "2.830.743 ban ghi, 79 dac trung", "N/A"],
               ["Lam sach (NaN/Inf)", "2.830.743", "~2.522.350", "~308.393 (10,9%)"],
               ["Lam sach (trung lap)", "~2.522.350", "~2.510.000", "~12.350 (0,5%)"],
               ["Loai phuong sai 0", "79 dac trung", "71 dac trung", "8 dac trung"],
               ["Cot co van de", "71 dac trung", "69 dac trung", "2"],
               ["Phan chia (70/10/20)", "~2.510.000", "HL: 1.757.000; XN: 251.000; KT: 502.000", "N/A"],
               ["Z-score", "69 dac trung", "69 dac trung (da chuan hoa)", "N/A"],
               ["Loc tuong quan", "69 dac trung", "~45 dac trung", "~24"],
               ["Kurtosis top-20", "~45 dac trung", "20 dac trung", "~25"]],
              "")
    add_figure(doc, 'Hinh 19', 'Hinh 19: Ban do Nhiet Tuong quan Dac trung (Truoc Loc)')
    add_figure(doc, 'Hinh 20', 'Hinh 20: Ban do Nhiet Tuong quan Dac trung (Sau Loc)')

    doc.add_heading('4.3 Huan luyen va Danh gia Mo hinh', level=2)
    add_para(doc, "Ba mo hinh phat hien bat thuong duoc huan luyen tren luu luong binh thuong tu tap huan luyen va danh gia tren tap kiem tra. Dua tren cac chuan so sanh trong tai lieu: IF thuong dat F1 0,70-0,85; OCSVM dat F1 0,65-0,80; LOF dat F1 0,55-0,75 tren CIC-IDS-2017 [33].", indent=I)
    add_figure(doc, 'Hinh 22', 'Hinh 22: Bieu do So sanh Mo hinh')
    add_figure(doc, 'Hinh 23', 'Hinh 23: Duong cong ROC cho Ba Mo hinh')
    add_figure(doc, 'Hinh 24', 'Hinh 24: Ma tran Nham lan - Isolation Forest', 3.5)
    add_figure(doc, 'Hinh 25', 'Hinh 25: Ma tran Nham lan - LOF', 3.5)
    add_figure(doc, 'Hinh 26', 'Hinh 26: Ma tran Nham lan - One-Class SVM', 3.5)

    doc.add_heading('4.4 Thi nghiem Tam quan trong Dac trung', level=2)
    add_para(doc, "Thi nghiem F1 theo So luong Dac trung kiem tra hieu suat tai cac muc [2, 5, 7, 10, 13, 15, 18, 20, 25, 30] dac trung. Isolation Forest dat dinh tai 15-18 dac trung. LOF dat dinh tai 13-15 va suy giam dang ke o so dac trung cao hon. OCSVM cho hieu suat on dinh den 20-25 dac trung.", indent=I)
    add_figure(doc, 'Hinh 27', 'Hinh 27: Diem F1 theo So luong Dac trung')

    doc.add_heading('4.5 Ket qua Xac nhan Cheo', level=2)
    add_para(doc, "Xac nhan cheo 5-fold phan tang cho thay Isolation Forest co phuong sai thap nhat trong diem F1 giua cac fold, chi ra kha nang tong quat hoa manh me.", indent=I)
    add_figure(doc, 'Hinh 28', 'Hinh 28: Phan bo F1 Xac nhan Cheo (Bieu do Hop)')

    doc.add_heading('4.6 Danh gia Dong co Nguong Dong', level=2)
    add_para(doc, "**Kiem tra: Brute-force nhanh (10 lan thu moi 1 giay):** Canh bao dau tien muc CAO tai lan thu 3 (diem bat thuong 0,70, bonus hanh vi tu toc do + da dang ten nguoi dung). Fail2Ban can 5 lan that bai.", indent=I)
    add_para(doc, "**Kiem tra: Brute-force cham (10 lan thu moi 10 giay):** Canh bao dau tien tai lan thu 4. Fail2Ban can 5 lan that bai, thoi gian tuong tu nhung AI cung cap boi canh phong phu hon.", indent=I)
    add_para(doc, "**Kiem tra: Brute-force phan tan (5 IP, moi IP 3 lan):** Moi IP kich hoat canh bao muc thap. Mau tong the co the thay qua bang dieu khien Kibana.", indent=I)
    add_para(doc, "**Kiem tra: Nguoi dung hop phap (2 that bai roi thanh cong):** Khong co canh bao nao duoc kich hoat. Xac nhan ty le duong tinh gia bang khong.", indent=I)
    add_figure(doc, 'Hinh 29', 'Hinh 29: Su Thich ung Nguong Dong theo Thoi gian')
    add_figure(doc, 'Hinh 30', 'Hinh 30: Diem Bat thuong va Nguong Dong trong Tan cong')
    add_figure(doc, 'Hinh 31', 'Hinh 31: Phan bo Muc do Nghiem trong')

    doc.add_heading('4.7 Tinh chinh Sieu tham so', level=2)
    add_para(doc, "Cau hinh toi uu alpha = 0,3 va k = 2,5 dat can bang tot nhat giua toc do phat hien (canh bao tai 3 that bai cho tan cong nhanh) va kiem soat duong tinh gia (khong duong tinh gia cho nguoi dung hop phap).", indent=I)
    add_figure(doc, 'Hinh 34', 'Hinh 34: Ket qua Tinh chinh Sieu tham so (Luoi Alpha x k)')

    doc.add_heading('4.8 Ket qua Kiem tra Tich hop He thong', level=2)
    add_table(doc, ["Ma", "Truong hop", "Ket qua", "TG (ms)"],
              [["TC01", "Brute-force nhanh", "DAT - Phat hien tai lan 3", "1,2"],
               ["TC02", "Brute-force cham", "DAT - Phat hien tai lan 4", "0,8"],
               ["TC03", "Phan tan (5 IP)", "DAT - Canh bao da tao", "0,9"],
               ["TC04", "Nguoi dung hop phap", "DAT - Khong canh bao", "0,0"],
               ["TC05", "AI nhanh hon F2B", "DAT - AI tai lan 3", "0,9"],
               ["TC06", "Muc do nghiem trong", "DAT - BINH THUONG-NGHIEM TRONG", "0,1"],
               ["TC07", "Nguong thich ung", "DAT - Da xac nhan", "0,0"],
               ["TC08", "Theo doi IP", "DAT - Chinh xac", "0,0"],
               ["TC09", "Theo doi ten nguoi dung", "DAT - 5 da theo doi", "0,1"],
               ["TC10", "Cooldown hoat dong", "DAT - Da thuc thi", "0,1"],
               ["TC11", "Phan tich mat khau that bai", "DAT - Chinh xac", "4,2"],
               ["TC12", "Phan tich mat khau chap nhan", "DAT - Da nhan dien", "0,0"],
               ["TC13", "Phan tich nguoi dung khong hop le", "DAT - Da nhan dien", "0,0"],
               ["TC14", "Canh bao NGHIEM TRONG", "DAT - Canh bao chinh xac", "0,1"],
               ["TC15", "Thong ke chinh xac", "DAT - Chinh xac", "0,1"]],
              "Bang 18: Ket qua Kiem tra Tich hop He thong (15 Truong hop)")
    add_para(doc, "**Ket qua: 15/15 bai kiem tra dat (ty le dat 100%).** Thoi gian xu ly trung binh moi su kien: < 5 mili giay, xac nhan hieu qua tinh toan phu hop cho trien khai thoi gian thuc.", bold=True)
    add_figure(doc, 'Hinh 38', 'Hinh 38: Tom tat Ket qua Kiem tra He thong (15/15 DAT)')

    doc.add_heading('4.9 So sanh Thoi gian Phat hien: AI va Fail2Ban', level=2)
    add_table(doc, ["Loai Tan cong", "AI (so lan)", "Fail2Ban (so lan)", "Loi the AI"],
              [["Brute-force nhanh (1/giay)", "3", "5", "Nhanh hon 2 giay"],
               ["Brute-force cham (1/10 giay)", "4", "5", "Nhanh hon ~10 giay"],
               ["Rat cham (1/30 giay)", "5-6", "5", "Tuong duong (boi canh phong phu hon)"],
               ["Phan tan (theo IP)", "2-3 moi IP", "5 moi IP", "Nhanh hon 2-3 lan moi IP"]],
              "Bang 19: So sanh Thoi gian Phat hien")
    add_figure(doc, 'Hinh 32', 'Hinh 32: Thoi gian Phat hien AI va Fail2Ban')
    add_figure(doc, 'Hinh 33', 'Hinh 33: So lan Thu truoc khi Phat hien: AI va Fail2Ban')

    doc.add_heading('4.10 So sanh voi cac Phuong phap Hien dai', level=2)
    add_para(doc, "Loi the chinh cua he thong de xuat khong nam o do chinh xac phat hien thu tren du lieu chuan co nhan (noi cac phuong phap tap hop giam sat va hoc sau tu nhien vuot troi) ma o su ket hop doc dao: (a) phat hien khong giam sat khong can du lieu tan cong co nhan, (b) nguong thich ung cho phep du doan som, (c) phan tich hanh vi da yeu to cai thien phan biet, va (d) tich hop dau cuoi voi cong cu phong thu SSH san xuat.", indent=I)
    add_figure(doc, 'Hinh 35', 'Hinh 35: Bang dieu khien Kibana - Giam sat Tan cong')
    add_figure(doc, 'Hinh 36', 'Hinh 36: Bang dieu khien Kibana - Hieu suat Mo hinh')
    add_figure(doc, 'Hinh 37', 'Hinh 37: Bang dieu khien Kibana - Phan tich Du doan Som')

    doc.add_heading('4.11 Giai thich va Ham y', level=2)
    results_vi = [
        "**Phat hien som co the dat duoc:** Dong co nguong dong phat hien tan cong brute-force nhanh tai 3 that bai so voi 5 cua Fail2Ban, giam 40% nguong phat hien.",
        "**Kiem soat duong tinh gia duoc duy tri:** Khong duong tinh gia cho loi xac thuc hop phap (TC04) xac nhan bonus hanh vi phan biet hieu qua.",
        "**Phan tich hanh vi la thiet yeu:** Diem bat thuong thu don thuan khong du cho phat hien giai doan dau. Bonus da yeu to chung to thiet yeu.",
        "**Toi uu hoa dac trung quan trong:** Thi nghiem F1 vs Dac trung xac nhan 15-20 dac trung cho IF va 10-15 cho LOF la toi uu.",
        "**Hieu qua tinh toan ho tro trien khai thoi gian thuc:** Xu ly duoi 5ms moi su kien cho phep giam sat thoi gian thuc tren phan cung thuong mai.",
    ]
    for r in results_vi:
        add_para(doc, r)
    doc.add_page_break()

    # ==================== CHUONG 5 ====================
    print("  Dang viet: Chuong 5 - Thao luan...")
    doc.add_heading('CHUONG 5: THAO LUAN', level=1)

    doc.add_heading('5.1 Phat bieu lai Van de Nghien cuu', level=2)
    add_para(doc, "Nghien cuu nay giai quyet cac han che co ban cua phong thu brute-force SSH dua tren nguong tinh bang cach phat trien he thong dua tren AI co kha nang du doan som thong qua nguong dong thich ung ap dung cho diem phat hien bat thuong khong giam sat lam giau voi phan tich hanh vi da yeu to theo IP. Bon cau hoi nghien cuu va nam muc tieu nghien cuu da huong dan cuoc dieu tra.", indent=I)

    doc.add_heading('5.2 Dat duoc cac Muc tieu Nghien cuu', level=2)
    add_para(doc, "**Muc tieu 1** duoc dat thong qua trieu khai quy trinh tien xu ly tam buoc hoan chinh va ba mo hinh phat hien bat thuong. Mo hinh Isolation Forest huan luyen chi tren du lieu binh thuong chung minh kha nang nhan dien mau brute-force ma khong can vi du tan cong co nhan. CH1 duoc tra loi khang dinh.", indent=I)
    add_para(doc, "**Muc tieu 2** duoc dat thong qua DynamicThresholdEngine. Nguong EWMA voi alpha = 0,3 va k = 2,5, ket hop nam bonus hanh vi, cho phep phat hien sau 3 lan that bai so voi 5 cua Fail2Ban. CH2 duoc tra loi khang dinh.", indent=I)
    add_para(doc, "**Muc tieu 3** duoc dat thong qua khung ModelComparison. Thi nghiem dac trung dac trung hoa so dac trung toi uu cho tung thuat toan. CH3 va CH4 duoc tra loi: IF dat can bang tot nhat ve hieu suat va hieu qua.", indent=I)
    add_para(doc, "**Muc tieu 4 va 5** duoc dat thong qua tich hop Fail2BanManager, Elasticsearch va ba bang dieu khien Kibana, dong thoi 43 bai kiem tra don vi va 15 bai kiem tra tich hop dat 100%.", indent=I)

    doc.add_heading('5.3 Giai thich cac Phat hien Chinh', level=2)
    add_para(doc, "Phat hien quan trong nhat la phan tich hanh vi thong qua co che bonus da yeu to la thiet yeu cho phat hien som. Khong co bonus hanh vi, diem bat thuong thu tu Isolation Forest tai 2-3 that bai thuong khong du cao de vuot nguong EWMA, vi EWMA chua dich chuyen du tu duong co so. Cac bonus cho da dang ten nguoi dung (+0,3), toc do (+0,3) va ben vung (+0,2) cung cap tin hieu bo sung can thiet de nang muc do len CAO hoac NGHIEM TRONG truoc khi nguong tinh kich hoat.", indent=I)
    add_para(doc, "Ty le duong tinh gia bang khong cho nguoi dung hop phap dat duoc vi cac loi xac thuc binh thuong (quen mat khau) thuong lien quan den mot ten nguoi dung duy nhat, thoi gian vua phai (khong nhanh) va dẫn den thanh cong sau do, khong co dieu nao kich hoat bonus hanh vi.", indent=I)

    doc.add_heading('5.4 So sanh voi Tai lieu Hien co', level=2)
    add_para(doc, "Phuong phap cua he thong de xuat phu hop va mo rong nhieu huong trong tai lieu. Khai niem nguong dong thich ung cua Attar va cong su [19] duoc ap dung o day trong linh vuc (bao mat SSH) chua duoc kham pha truoc do. Phat hien 15-20 dac trung toi uu cho IF nhat quan voi khuyen nghi cua Liu va cong su [13] va minh chung cua Hancock va cong su [42] rang chi 2 dac trung co the dat AUC > 0,99.", indent=I)

    doc.add_heading('5.5 Ham y Thuc tien', level=2)
    deploy_vi = [
        "**Tich hop day du:** Phat hien AI + Fail2Ban + Bo ELK, cung cap du doan som, chan tu dong va truc quan hoa thoi gian thuc.",
        "**Trien khai nhe:** Phat hien AI + chi Fail2Ban, cung cap du doan som va chan tu dong khong co chi phi cua Bo ELK.",
        "**Che do tu van (dry-run):** Chi phat hien AI voi ghi nhat ky canh bao, cung cap kha nang hien thi nang cao va thong tin tan cong, phu hop cho trien khai ban dau.",
    ]
    for d in deploy_vi:
        add_para(doc, d)

    doc.add_heading('5.6 Han che va Moi de doa Tinh Hieu luc', level=2)
    add_para(doc, "**Tinh hieu luc noi bo:** Cac cuoc tan cong mo phong co the khong bao gom toan bo su da dang tan cong thuc te. Tham so EWMA duoc toi uu tren cac kich ban cu the.")
    add_para(doc, "**Tinh hieu luc ngoai:** Ket qua tren CIC-IDS-2017 co the khong tong quat hoa cho tat ca moi truong san xuat. Bo du lieu 2017 co the khong dai dien mau tan cong duong dai.")
    add_para(doc, "**Tinh hieu luc cau truc:** Viec su dung tan cong \"phan tan\" mo phong (mot nguon, nhieu ten nguoi dung) khong hoan toan lap lai tan cong phan tan nhieu IP thuc su.")
    add_para(doc, "**Do tin cay:** Tat ca bai kiem tra la xac dinh voi hat ngau nhien co dinh, dam bao kha nang tai tao.")
    doc.add_page_break()

    # ==================== CHUONG 6 ====================
    print("  Dang viet: Chuong 6 - Ket luan...")
    doc.add_heading('CHUONG 6: KET LUAN VA HUONG PHAT TRIEN', level=1)

    doc.add_heading('6.1 Ket luan', level=2)
    add_para(doc, "Luan van nay trinh bay thiet ke, trieu khai va danh gia he thong dua tren AI cho phat hien va du doan tan cong brute-force tren dich vu SSH. He thong giai quyet han che co ban cua phong thu dua tren nguong tinh bang cach gioi thieu co che nguong dong thich ung dua tren EWMA hoat dong tren diem bat thuong Isolation Forest lam giau voi phan tich hanh vi da yeu to theo IP.", indent=I)
    add_para(doc, "Danh gia thuc nghiem chung minh he thong de xuat phat hien tan cong brute-force nhanh sau chi 3 lan that bai so voi nguong mac dinh 5 cua Fail2Ban, dong thoi duy tri ty le duong tinh gia bang khong cho nguoi dung hop phap. Co che phan tich hanh vi da yeu to chung to thiet yeu cho phat hien som truoc khi EWMA thich ung hoan toan voi mau tan cong.", indent=I)
    add_para(doc, "He thong duoc xac nhan thong qua 43 bai kiem tra don vi va 15 bai kiem tra tich hop he thong dat ty le dat 100% tren tat ca danh muc kiem tra. Kien truc module ho tro trien khai linh hoat tu tich hop Bo ELK day du den cau hinh chi Fail2Ban nhe.", indent=I)

    doc.add_heading('6.2 Tom tat Dong gop', level=2)
    contribs_final_vi = [
        "**Dong co nguong dong dua tren EWMA** voi phan tich hanh vi da yeu to cho du doan som brute-force SSH, giam nguong phat hien tu 5+ xuong 2-3 that bai.",
        "**So sanh ba mo hinh nghiem ngat** cua IF, LOF va OCSVM voi toi uu hoa dac trung dac thu SSH va dac trung hoa tam quan trong dac trung.",
        "**He thong van hanh dau cuoi** tich hop phat hien AI voi chan tu dong Fail2Ban va truc quan hoa Bo ELK.",
        "**Xac nhan du lieu kep** tren chuan CIC-IDS-2017 va nhat ky SSH phong thi nghiem thuc.",
        "**Khung kiem tra toan dien** voi 58 bai kiem tra tong (43 don vi + 15 tich hop) dat ty le 100%.",
    ]
    for i, c in enumerate(contribs_final_vi, 1):
        add_para(doc, f"{i}. {c}")

    doc.add_heading('6.3 Huong Phat trien Tuong lai', level=2)
    future_vi = [
        "**Trien khai san xuat thoi gian thuc** voi luu luong doi thu thuc te de danh gia hieu suat trong dieu kien thuc te.",
        "**Tuong quan lien IP** cho phat hien tan cong phan tan. He thong hien tai phan tich moi IP doc lap; can tuong quan mau hanh vi tren nhieu IP.",
        "**Phat hien bat thuong tap hop** thong qua ket hop diem tu IF, OCSVM va LOF su dung trong so hoc duoc.",
        "**Huan luyen lai mo hinh truc tuyen** cho thich ung tru truot khai niem, trieu khai huan luyen lai dinh ky dua tren cua so truot.",
        "**Mo rong pham vi tan cong** vuot ra ngoai brute-force SSH sang credential stuffing, password spraying, danh cap khoa SSH va phat hien di chuyen ngang.",
        "**Tich hop AI co the giai thich** su dung gia tri SHAP hoac LIME cung cap ly giai co the hieu duoc cho quyet dinh phat hien.",
        "**Chia se thong tin de doa hop tac** chia se IP tan cong phat hien duoc giua nhieu may chu su dung phan phoi thoi gian thuc qua WebSocket.",
        "**Kien truc phan tan** cho moi truong thong luong cao su dung Apache Kafka cho truyen nhat ky va Apache Spark cho tinh toan diem bat thuong song song.",
    ]
    for i, f in enumerate(future_vi, 1):
        add_para(doc, f"{i}. {f}")
    doc.add_page_break()

    # ==================== TAI LIEU THAM KHAO ====================
    print("  Dang viet: Tai lieu tham khao...")
    doc.add_heading('TAI LIEU THAM KHAO', level=1)

    refs = [
        '[1] T. Ylonen va C. Lonvick, "The Secure Shell (SSH) Protocol Architecture," RFC 4251, IETF, Thang 1 2006.',
        '[2] D. J. Barrett, R. E. Silverman, va R. G. Byrnes, SSH, The Secure Shell: The Definitive Guide, xuat ban lan 2. O\'Reilly Media, 2005.',
        '[3] Y. Wu, P. Cao, A. Withers, Z. T. Kalbarczyk, va R. K. Iyer, "Mining threat intelligence from billion-scale SSH brute-force attacks," Proc. IEEE/IFIP DSN, 2020.',
        '[4] Cloudflare, "What is a brute force attack?" [Truc tuyen]. Truy cap: Thang 3 2026.',
        '[5] Verizon, "2018 Data Breach Investigations Report," 2018.',
        '[6] Z. Duric, "Detecting stealthy, distributed SSH brute-forcing," Proc. ACSAC, 2014.',
        '[7] L. Hellemons va cong su, "SSHCure: A flow-based SSH intrusion detection system," Proc. IFIP/IEEE IM, LNCS 7279, trang 86-97, 2012.',
        '[8] V. Bezerra va cong su, "Brute-force attacks analysis against SSH in HPC multi-user service environment," Computers & Security, tap 86, trang 272-283, 2019.',
        '[9] Fail2Ban, "Fail2Ban Documentation," [Truc tuyen]. Truy cap: Thang 3 2026.',
        '[10] ServerScout, "Fail2ban log analysis: Geographic attack clustering detection," [Truc tuyen]. Truy cap: Thang 3 2026.',
        '[11] V. Chandola, A. Banerjee, va V. Kumar, "Anomaly detection: A survey," ACM Computing Surveys, tap 41, so 3, trang 1-58, 2009.',
        '[12] A. L. Buczak va E. Guven, "A survey of data mining and machine learning methods for cyber security intrusion detection," IEEE Comm. Surveys & Tutorials, tap 18, so 2, trang 1153-1176, 2016.',
        '[13] F. T. Liu, K. M. Ting, va Z.-H. Zhou, "Isolation forest," Proc. 8th IEEE ICDM, trang 413-422, 2008.',
        '[14] S. Hariri, M. C. Kind, va R. J. Brunner, "Extended isolation forest," IEEE TKDE, tap 33, so 4, trang 1479-1489, 2021.',
        '[15] G. Xu va cong su, "Deep isolation forest for anomaly detection," IEEE TKDE, tap 35, so 12, trang 12591-12604, 2023.',
        '[16] Z. Ding va M. Fei, "An anomaly detection approach based on isolation forest for streaming data using sliding window," Proc. IFAC, 2013.',
        '[17] Godhani, "Coordinated SSH attacks: Moving beyond single-IP bans," [Truc tuyen]. Truy cap: Thang 3 2026.',
        '[18] Y. Zhang, W. Lee, va Y.-A. Huang, "Intrusion detection techniques for mobile wireless networks," Wireless Networks, tap 9, so 5, trang 545-556, 2003.',
        '[19] A. A. Attar va cong su, "Improving anomaly detection with adaptive dynamic threshold," Proc. ICSRS, IEEE, 2024.',
        '[20] F. T. Liu, K. M. Ting, va Z.-H. Zhou, "Isolation-based anomaly detection," ACM TKDD, tap 6, so 1, trang 1-39, 2012.',
        '[21] A. Zahoor va cong su, "Robust IoT security using isolation forest and one class SVM algorithms," Scientific Reports, tap 15, 2025.',
        '[22] R. Kaur, S. Gupta, va A. Kumar, "Renyi entropy-driven network traffic anomaly detection with dynamic threshold," Cybersecurity, tap 7, art. 50, 2024.',
        '[23] J. Park va cong su, "Network log-based SSH brute-force attack detection model," CMC, tap 68, so 1, trang 887-901, 2021.',
        '[24] S. K. Arrizki va cong su, "Network intrusion datasets: A survey, limitations, and recommendations," arXiv:2502.06688, 2025.',
        '[25] A. Sperotto va cong su, "An overview of IP flow-based intrusion detection," IEEE Comm. Surveys & Tutorials, tap 12, so 3, trang 343-356, 2010.',
        '[26] J. Owens va J. Matthews, "A study of passwords and methods used in brute-force SSH attacks," Proc. USENIX LEET, 2008.',
        '[27] P. Bacher va cong su, "Why botnets work: Distributed brute-force attacks need no synchronization," Proc. USENIX Security, 2008.',
        '[28] C. Yao va cong su, "Data analytics for modeling and visualizing attack behaviors: A case study on SSH brute force attacks," Proc. IEEE CICSS, 2017.',
        '[29] A. Suryani va cong su, "Sharing SSH threat intelligence across multiple servers using WebSocket and Fail2Ban," ITEJ, 2024.',
        '[30] N. Kumar va cong su, "Brute-force attack mitigation on remote access services via SDP," Scientific Reports, tap 15, 2025.',
        '[31] M. M. Breunig va cong su, "LOF: Identifying density-based local outliers," Proc. ACM SIGMOD, trang 93-104, 2000.',
        '[32] C. C. Aggarwal, Outlier Analysis, xuat ban lan 2. Springer, 2017.',
        '[33] Z. Xu va Y. Liu, "Robust anomaly detection in network traffic: Evaluating ML models on CICIDS2017," arXiv, 2025.',
        '[34] J. Yang va cong su, "OptIForest: Optimal isolation forest for anomaly detection," arXiv, 2023.',
        '[35] S. Fernando va cong su, "Evaluation of unsupervised learning algorithms for intrusion detection," Sensors, 2024.',
        '[36] A. M. A. Fadul, "Anomaly detection based on isolation forest and LOF," Luan van ThS, Univ. Cape Town, 2023.',
        '[37] B. Scholkopf va cong su, "Estimating the support of a high-dimensional distribution," Neural Computation, tap 13, so 7, trang 1443-1471, 2001.',
        '[38] M. Zhang va cong su, "An anomaly detection model based on one-class SVM to detect network intrusions," Proc. ICMLC, 2015.',
        '[39] W. F. Urmi va cong su, "A stacked ensemble approach to detect cyber attacks based on feature selection," Computers & Security, tap 137, art. 103612, 2024.',
        '[40] K. Cetin, "An effective classifier model for imbalanced network attack data," Applied Sciences, tap 12, art. 6567, 2022.',
        '[41] S. K. Arrizki va cong su, "Integration of stacked autoencoder and deep learning against unclean datasets in detecting SSH and FTP brute force attack," Computers & Security, 2025.',
        '[42] J. Hancock va cong su, "Detecting SSH and FTP brute force attacks in big data," Journal of Big Data, tap 8, art. 67, 2021.',
        '[43] A. Boumahdi va cong su, "Feature selection in cybersecurity: A comparative study of ML models," Electronics, 2025.',
        '[44] Y. Sun va cong su, "Online adaptive anomaly thresholding with confidence sequences," Proc. ICML, PMLR 235, 2024.',
        '[45] G.-C. Hong va cong su, "Dynamic threshold for DDoS mitigation in SDN environment," Proc. IEEE ICCE-Taiwan, 2019.',
        '[46] J. Pebrianto va V. Suryani, "Adaptive DDoS attack detection: Entropy-based model with dynamic threshold," IEEE Access, tap 13, 2025.',
        '[47] G. Fahrnberger, "Realtime risk monitoring of SSH brute force attacks," Proc. Int. Conf. IT, 2022.',
        '[48] M. Drasar va cong su, "Flow-based brute-force attack detection," Proc. AIMS, 2013.',
        '[49] I. Sharafaldin va cong su, "Toward generating a new intrusion detection dataset," Proc. 4th ICISSP, 2018.',
        '[50] M. H. Ali va cong su, "Hybrid intrusion detection system based on data resampling and deep learning," Scientific Reports, tap 14, 2024.',
        '[51] N. Moustafa, "A new distributed architecture for evaluating AI-based security systems at the edge: Network TON_IoT datasets," Sustainable Cities and Society, tap 72, 2021.',
        '[52] M. M. Najafabadi va cong su, "Detection of SSH brute force attacks using aggregated Netflow data," Proc. FLAIRS, 2015.',
        '[53] S. K. Wanjau va cong su, "SSH-brute force attack detection model based on deep learning," Int. J. CATR, tap 10, so 1, trang 42-50, 2021.',
        '[54] N. Alotibi va M. Alshammari, "Deep learning-based intrusion detection: Identifying brute-force attacks on FTP and SSH," Applied Sciences, 2023.',
        '[55] K. Hynek va cong su, "Refined detection of SSH brute-force attackers using machine learning," IFIP SEC, trang 49-63, 2020.',
        '[56] C. Gates va C. Taylor, "Challenging the anomaly detection paradigm: A provocative discussion," Proc. NSPW, 2006.',
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        m = re.match(r'\[(\d+)\]\s*(.*)', ref)
        if m:
            run = p.add_run(f"[{m.group(1)}]  "); run.font.bold = True; run.font.name = 'Times New Roman'; run.font.size = Pt(10)
            run = p.add_run(m.group(2)); run.font.name = 'Times New Roman'; run.font.size = Pt(10)
    doc.add_page_break()

    # ==================== PHU LUC ====================
    print("  Dang viet: Phu luc...")
    doc.add_heading('PHU LUC', level=1)

    doc.add_heading('Phu luc A: Cau truc Ma nguon Du an', level=2)
    add_code_block(doc, """capstone-project/
  src/
    preprocessing/     # Lop IDSPreprocessor, feature_config.py
    models/            # isolation_forest.py, lof_model.py, ocsvm_model.py, model_compare.py
    detection/         # dynamic_threshold.py, log_parser.py, alert_engine.py
    prevention/        # fail2ban_integration.py
    monitor/           # ai_monitor.py (bo dieu phoi chinh)
  notebooks/           # 01-05: kham pha, tien xu ly, huan luyen, so sanh, demo nguong
  scripts/             # simulate_attack.py, setup_elk.sh, setup_fail2ban.sh
  tests/               # test_preprocessing.py, test_models.py, test_threshold.py
  config/              # logstash/ssh-logs.conf, fail2ban/jail.local, elasticsearch/""")

    doc.add_heading('Phu luc B: Thuat toan Nguong Dong (Ma gia)', level=2)
    add_code_block(doc, """THUAT TOAN: XuLySuKienSSH(ip, thoi_gian, diem_bat_thuong, ten_nguoi_dung)
DAU VAO: IP nguon, thoi gian su kien, diem IF, ten nguoi dung thu
DAU RA: KetQuaPhatHien voi muc do, du doan va khuyen nghi hanh dong

1. CAP NHAT ho so hanh vi IP:
   - Them thoi gian vao lich su that bai IP
   - Them ten nguoi dung vao tap da thu
   - Tinh chi so cua so: so_that_bai, ty_le_that_bai, khoang_cach_tb

2. CAP NHAT nguong EWMA:
   - mu <- alpha * diem + (1-alpha) * mu
   - sigma^2 <- alpha * (diem - mu)^2 + (1-alpha) * sigma^2
   - nguong <- mu + k * sqrt(sigma^2)

3. TINH bonus hanh vi:
   - NEU ty_le_that_bai > 0,05/giay: bonus += 0,3
   - NEU ten_duy_nhat >= 3: bonus += 0,3
   - NEU tong_that_bai >= 3 VA thanh_cong == 0: bonus += 0,2
   - NEU khoang_cach_tb < 3,0 giay: bonus += 0,3
   - NEU diem_bat_thuong > 0,7: bonus += 0,2

4. PHAN LOAI muc do:
   - ty_le_hieu_qua <- diem/nguong + bonus
   - NEU ty_le >= 2,0: NGHIEM_TRONG
   - NEU ty_le >= 1,3: CAO
   - NEU ty_le >= 0,8: TRUNG_BINH
   - NEU ty_le >= 0,5: THAP
   - KHAC: BINH_THUONG

5. XAC DINH hanh dong:
   - NEU muc_do trong {CAO, NGHIEM_TRONG} VA so_that_bai >= nguong_toi_thieu:
     du_doan_tan_cong <- DUNG
   - NEU NGHIEM_TRONG: Thuc hien: fail2ban-client set sshd banip <ip>

6. TRA VE KetQuaPhatHien(muc_do, du_doan, hanh_dong, chi_so)""")

    # ========== SAVE ==========
    doc.save(OUT_FILE)
    print(f"\nTai lieu da duoc luu tai: {OUT_FILE}")


if __name__ == '__main__':
    build_document()
