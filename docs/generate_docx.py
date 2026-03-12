#!/usr/bin/env python3
"""Generate complete thesis Word document from markdown with all figures."""

import os
import re
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(BASE_DIR, 'figures')
MD_FILE = os.path.join(BASE_DIR, 'thesis_report.md')
OUT_FILE = os.path.join(BASE_DIR, 'thesis_report.docx')

FIGURE_MAP = {
    'Figure 1': 'fig01_system_architecture.png',
    'Figure 2': 'fig02_ssh_handshake.png',
    'Figure 3': 'fig03_ssh_attack_phases.png',
    'Figure 4': 'fig04_attack_taxonomy.png',
    'Figure 5': 'fig05_fail2ban_threshold.png',
    'Figure 6': 'fig06_anomaly_detection_taxonomy.png',
    'Figure 7': 'fig07_isolation_forest_partitioning.png',
    'Figure 8': 'fig08_anomaly_score.png',
    'Figure 9': 'fig09_extended_if.png',
    'Figure 10': 'fig10_lof_density.png',
    'Figure 11': 'fig11_ocsvm_boundary.png',
    'Figure 12': 'fig12_threshold_dataflow.png',
    'Figure 13': 'fig13_ewma_smoothing.png',
    'Figure 14': 'fig14_preprocessing_pipeline.png',
    'Figure 15': 'fig15_lab_topology.png',
    'Figure 16': 'fig16_class_distribution.png',
    'Figure 17': 'fig17_class_distribution_log.png',
    'Figure 18': 'fig18_ssh_patator_chars.png',
    'Figure 19': 'fig19_corr_before.png',
    'Figure 20': 'fig20_corr_after.png',
    'Figure 21': 'fig21_feature_kurtosis.png',
    'Figure 22': 'fig22_model_comparison.png',
    'Figure 23': 'fig23_roc_curves.png',
    'Figure 24': 'fig24_cm_if.png',
    'Figure 25': 'fig25_cm_lof.png',
    'Figure 26': 'fig26_cm_ocsvm.png',
    'Figure 27': 'fig27_f1_vs_features.png',
    'Figure 28': 'fig28_cv_boxplot.png',
    'Figure 29': 'fig29_threshold_adaptation.png',
    'Figure 30': 'fig30_score_vs_threshold.png',
    'Figure 31': 'fig31_severity_distribution.png',
    'Figure 32': 'fig32_detection_time.png',
    'Figure 33': 'fig33_detection_attempts.png',
    'Figure 34': 'fig34_hyperparameter_tuning.png',
    'Figure 35': 'fig35_kibana_monitoring.png',
    'Figure 36': 'fig36_kibana_performance.png',
    'Figure 37': 'fig37_kibana_early_prediction.png',
    'Figure 38': 'fig38_test_results.png',
}

FIGURE_PLACEMENT = {
    'Overall System Architecture': 'Figure 1',
    'SSH Protocol Handshake': 'Figure 2',
    'Three Phases of SSH': 'Figure 3',
    'Taxonomy of Brute-Force': 'Figure 4',
    'Fail2Ban Static Threshold': 'Figure 5',
    'Taxonomy of Anomaly Detection': 'Figure 6',
    'Isolation Forest Tree Partitioning': 'Figure 7',
    'Anomaly Score Computation': 'Figure 8',
    'Extended Isolation Forest': 'Figure 9',
    'LOF Local Density': 'Figure 10',
    'One-Class SVM Decision': 'Figure 11',
    'Dynamic Threshold Engine Data Flow': 'Figure 12',
    'EWMA Smoothing': 'Figure 13',
    'Data Preprocessing Pipeline': 'Figure 14',
    'Laboratory Network Topology': 'Figure 15',
    'CIC-IDS-2017 Class Distribution': 'Figure 16',
    'Log Scale': 'Figure 17',
    'SSH-Patator Traffic': 'Figure 18',
    'Correlation Heatmap (Before': 'Figure 19',
    'Correlation Heatmap (After': 'Figure 20',
    'Feature Importance Ranking': 'Figure 21',
    'Model Comparison Bar Chart': 'Figure 22',
    'ROC Curves': 'Figure 23',
    'Confusion Matrix - Isolation Forest': 'Figure 24',
    'Confusion Matrix - LOF': 'Figure 25',
    'Confusion Matrix - One-Class SVM': 'Figure 26',
    'F1 Score vs. Number of Features': 'Figure 27',
    'Cross-Validation F1': 'Figure 28',
    'Dynamic Threshold Adaptation': 'Figure 29',
    'Anomaly Score vs. Dynamic Threshold During': 'Figure 30',
    'Severity Level Distribution': 'Figure 31',
    'AI Detection Time vs': 'Figure 32',
    'Detection Attempt Count': 'Figure 33',
    'Hyperparameter Tuning Results': 'Figure 34',
    'Kibana Dashboard - Attack Monitoring': 'Figure 35',
    'Kibana Dashboard - Model Performance': 'Figure 36',
    'Kibana Dashboard - Early Prediction': 'Figure 37',
    'System Test Results Summary': 'Figure 38',
}


def setup_styles(doc):
    """Configure document styles for academic formatting."""
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(12)
    pf = style.paragraph_format
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

    for level, (size, bold, space_before, space_after) in enumerate([
        (16, True, 24, 12), (14, True, 18, 8), (12, True, 14, 6), (11, True, 10, 4)
    ], 1):
        sname = f'Heading {level}'
        if sname in doc.styles:
            hs = doc.styles[sname]
            hs.font.name = 'Times New Roman'
            hs.font.size = Pt(size)
            hs.font.bold = bold
            hs.font.color.rgb = RGBColor(0, 0, 0)
            hs.paragraph_format.space_before = Pt(space_before)
            hs.paragraph_format.space_after = Pt(space_after)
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
        fldChar1 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
        run._r.append(fldChar1)
        run2 = p.add_run()
        instrText = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
        run2._r.append(instrText)
        run3 = p.add_run()
        fldChar2 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
        run3._r.append(fldChar2)


def add_title_page(doc):
    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("MINISTRY OF EDUCATION AND TRAINING")
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.name = 'Times New Roman'

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("FPT UNIVERSITY")
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.name = 'Times New Roman'
    run.font.color.rgb = RGBColor(0x00, 0x51, 0x8A)

    doc.add_paragraph()
    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("CAPSTONE PROJECT DOCUMENT")
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.name = 'Times New Roman'

    doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Application of AI in Detecting and Preventing\nBrute-Force Attacks on SSH Systems\nwith Early Prediction")
    run.font.size = Pt(18)
    run.font.bold = True
    run.font.name = 'Times New Roman'
    run.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)

    for _ in range(3):
        doc.add_paragraph()

    info_data = [
        ("Group Members:", "[Student 1] - [ID]\n[Student 2] - [ID]\n[Student 3] - [ID]\n[Student 4] - [ID]"),
        ("Supervisor:", "[Supervisor Name]"),
        ("Capstone Project Code:", "IAP491"),
    ]
    for label, value in info_data:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(label + " ")
        run.font.bold = True
        run.font.size = Pt(12)
        run.font.name = 'Times New Roman'
        run = p.add_run(value)
        run.font.size = Pt(12)
        run.font.name = 'Times New Roman'

    for _ in range(3):
        doc.add_paragraph()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Hanoi, 2026")
    run.font.size = Pt(13)
    run.font.italic = True
    run.font.name = 'Times New Roman'

    doc.add_page_break()


def add_formatted_paragraph(doc, text, bold=False, italic=False, alignment=None, font_size=12, first_line_indent=None):
    p = doc.add_paragraph()
    if alignment:
        p.alignment = alignment
    if first_line_indent:
        p.paragraph_format.first_line_indent = first_line_indent

    parts = re.split(r'(\*\*.*?\*\*|\*.*?\*|\[[\d,\s]+\])', text)
    for part in parts:
        if part.startswith('**') and part.endswith('**'):
            run = p.add_run(part[2:-2])
            run.font.bold = True
        elif part.startswith('*') and part.endswith('*') and not part.startswith('**'):
            run = p.add_run(part[1:-1])
            run.font.italic = True
        elif re.match(r'^\[[\d,\s]+\]$', part):
            run = p.add_run(part)
            run.font.size = Pt(font_size)
        else:
            run = p.add_run(part)

        run.font.name = 'Times New Roman'
        run.font.size = Pt(font_size)
        if bold and not part.startswith('**'):
            run.font.bold = True
        if italic and not (part.startswith('*') and part.endswith('*')):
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
    return table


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
    else:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f"[{caption}]")
        run.font.italic = True
        run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)


def add_code_block(doc, code_text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pPr = p._p.get_or_add_pPr()
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F5F5F5"/>')
    pPr.append(shading)

    run = p.add_run(code_text)
    run.font.name = 'Consolas'
    run.font.size = Pt(8.5)
    return p


def build_document():
    print("Building Word document...")
    doc = Document()
    setup_styles(doc)
    set_margins(doc)

    # ========== TITLE PAGE ==========
    add_title_page(doc)
    add_page_numbers(doc)

    # ========== ABSTRACT ==========
    doc.add_heading('ABSTRACT', level=1)
    abstract_text = [
        "Brute-force attacks remain one of the most prevalent and persistent threats targeting Secure Shell (SSH) services, which serve as critical infrastructure components for remote system administration across enterprise and cloud environments worldwide. Traditional countermeasures such as Fail2Ban rely on static thresholds that react only after a predetermined number of failed login attempts, leaving a significant vulnerability window during which attackers may succeed in credential compromise or evade detection entirely through slow, distributed, or subnet-coordinated strategies. Recent studies have demonstrated that modern botnets coordinate attacks across hundreds of IP addresses from over 40 countries, deliberately keeping per-IP attempt counts below standard Fail2Ban thresholds while collectively constituting large-scale reconnaissance campaigns.",
        "This thesis presents an AI-based system that applies unsupervised anomaly detection to SSH authentication logs for the purpose of detecting and predicting brute-force attacks before they reach dangerous levels. The system employs Isolation Forest as its core detection model, leveraging its unique isolation-based approach that achieves linear time complexity and requires no labeled attack data for training. The system is complemented by Local Outlier Factor and One-Class Support Vector Machine as rigorous benchmark comparisons, providing empirical evidence for model selection in SSH security applications.",
        "A novel Exponentially Weighted Moving Average (EWMA)-based dynamic threshold engine is introduced as the primary contribution of this work. This engine enables early prediction by adapting to real-time traffic behavioral patterns, incorporating multi-factor analysis including per-IP failure rates, username diversity patterns, attempt rapidity metrics, and session persistence indicators. The system issues warnings when anomalous login activity is detected after as few as two to three failed attempts, significantly before the five or more failures required by static-threshold tools such as Fail2Ban.",
        "The system is evaluated on the CIC-IDS-2017 benchmark dataset comprising 2,830,743 network flow records across 15 attack categories, with SSH-Patator attacks representing only 0.21% of the total dataset, presenting a severe class imbalance challenge. The evaluation is supplemented with real SSH logs generated from three categories of simulated attacks (fast, slow, and distributed brute-force) in a controlled VMware-based laboratory environment. An eight-step preprocessing pipeline incorporating correlation filtering, kurtosis-based feature ranking, Z-score normalization, and SMOTE resampling is developed and validated.",
        "Experimental results demonstrate that the proposed dynamic threshold mechanism detects fast brute-force attacks after only 3 failed attempts compared to Fail2Ban's default threshold of 5, while maintaining a zero false positive rate for legitimate users who occasionally mistype passwords. The feature importance experiment confirms that 15 to 20 features constitute the optimal range for Isolation Forest-based SSH detection, consistent with the kurtosis-based subspace selection recommended by Liu et al. The complete end-to-end pipeline integrates log collection via the ELK Stack (Elasticsearch, Logstash, Kibana), AI-driven detection and early prediction, automated IP blocking through Fail2Ban, and real-time visualization through three Kibana dashboards. All 43 unit tests and 15 system integration tests passed with 100% success rate, confirming both component-level correctness and end-to-end operational reliability.",
    ]
    for text in abstract_text:
        add_formatted_paragraph(doc, text, first_line_indent=Cm(1.27))

    p = doc.add_paragraph()
    run = p.add_run("Keywords: ")
    run.font.bold = True
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    run = p.add_run("SSH brute-force detection, Isolation Forest, anomaly detection, dynamic threshold, early prediction, intrusion detection system, unsupervised learning, EWMA, Fail2Ban, ELK Stack, CIC-IDS-2017, One-Class SVM, Local Outlier Factor")
    run.font.italic = True
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)

    doc.add_page_break()

    # ========== ACKNOWLEDGEMENT ==========
    doc.add_heading('ACKNOWLEDGEMENT', level=1)
    ack_texts = [
        "We would like to express our sincere gratitude to our supervisor, [Supervisor Name], for the continuous guidance, patience, and invaluable feedback throughout the development of this capstone project. The supervisor's expertise in information security and machine learning provided essential direction at every stage of the research process, from initial problem formulation through final system validation.",
        "We also extend our heartfelt thanks to the faculty of Information Assurance at FPT University for providing the academic environment, computational resources, and intellectual community that made this research possible. The rigorous curriculum in network security, machine learning, and system administration provided the foundational knowledge upon which this work is built.",
        "We are grateful to the Canadian Institute for Cybersecurity at the University of New Brunswick for making the CIC-IDS-2017 dataset publicly available. This standardized benchmark dataset served as a foundational evaluation platform for our experimental work and enabled meaningful comparison with the existing body of literature.",
        "We acknowledge the open-source communities behind Scikit-learn, the ELK Stack, Fail2Ban, and the broader Python scientific computing ecosystem. These tools made it possible to implement a sophisticated detection system within the constraints of a one-semester capstone project.",
        "Finally, we thank our families and friends for their unwavering support and encouragement throughout this demanding academic endeavor.",
    ]
    for text in ack_texts:
        add_formatted_paragraph(doc, text, first_line_indent=Cm(1.27))

    doc.add_page_break()

    # ========== TABLE OF CONTENTS ==========
    doc.add_heading('TABLE OF CONTENTS', level=1)
    toc_items = [
        ("ABSTRACT", ""), ("ACKNOWLEDGEMENT", ""), ("LIST OF FIGURES", ""), ("LIST OF TABLES", ""),
        ("ABBREVIATIONS", ""),
        ("CHAPTER 1: INTRODUCTION", ""),
        ("  1.1 Background", ""), ("  1.2 Problem Statement", ""), ("  1.3 Research Questions", ""),
        ("  1.4 Research Objectives", ""), ("  1.5 Significance of the Study", ""),
        ("  1.6 Scope and Limitations", ""), ("  1.7 Thesis Structure", ""),
        ("CHAPTER 2: LITERATURE REVIEW", ""),
        ("  2.1 SSH Protocol and Security Landscape", ""), ("  2.2 Brute-Force Attacks: Taxonomy", ""),
        ("  2.3 Traditional Defense Mechanisms", ""), ("  2.4 Anomaly Detection for IDS", ""),
        ("  2.5 Isolation Forest and Extensions", ""), ("  2.6 Local Outlier Factor (LOF)", ""),
        ("  2.7 One-Class SVM (OCSVM)", ""), ("  2.8 Feature Selection and Preprocessing", ""),
        ("  2.9 Dynamic Threshold Mechanisms", ""), ("  2.10 Benchmark Datasets", ""),
        ("  2.11 Summary of Literature", ""), ("  2.12 Research Gap and Contribution", ""),
        ("CHAPTER 3: METHODOLOGY", ""),
        ("  3.1 Research Design Overview", ""), ("  3.2 System Architecture", ""),
        ("  3.3 Laboratory Environment", ""), ("  3.4 Data Collection Methods", ""),
        ("  3.5 Data Preprocessing Pipeline", ""), ("  3.6 Feature Engineering", ""),
        ("  3.7 Model Configuration", ""), ("  3.8 Dynamic Threshold Engine", ""),
        ("  3.9 Alert and Prevention Module", ""), ("  3.10 Visualization Module", ""),
        ("  3.11 Evaluation Metrics", ""), ("  3.12 Methodology Limitations", ""),
        ("CHAPTER 4: EXPERIMENTAL AND RESULTS", ""),
        ("  4.1 Experimental Setup", ""), ("  4.2 Preprocessing Results", ""),
        ("  4.3 Model Training and Evaluation", ""), ("  4.4 Feature Importance Experiment", ""),
        ("  4.5 Cross-Validation Results", ""), ("  4.6 Dynamic Threshold Evaluation", ""),
        ("  4.7 Hyperparameter Tuning", ""), ("  4.8 System Integration Tests", ""),
        ("  4.9 Detection Time Comparison", ""), ("  4.10 Comparison with State-of-the-Art", ""),
        ("  4.11 Interpretation and Implications", ""),
        ("CHAPTER 5: DISCUSSION", ""),
        ("  5.1 Restatement of Research Problem", ""), ("  5.2 Achievement of Objectives", ""),
        ("  5.3 Interpretation of Key Findings", ""), ("  5.4 Comparison with Literature", ""),
        ("  5.5 Practical Implications", ""), ("  5.6 Limitations and Validity", ""),
        ("CHAPTER 6: CONCLUSION AND FUTURE WORK", ""),
        ("  6.1 Conclusion", ""), ("  6.2 Contributions Summary", ""), ("  6.3 Future Work", ""),
        ("REFERENCES", ""), ("APPENDICES", ""),
    ]
    for item, _ in toc_items:
        p = doc.add_paragraph()
        is_chapter = not item.startswith("  ")
        run = p.add_run(item.strip())
        run.font.name = 'Times New Roman'
        run.font.size = Pt(11 if is_chapter else 10)
        run.font.bold = is_chapter
        if not is_chapter:
            p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

    doc.add_page_break()

    # ========== LIST OF FIGURES ==========
    doc.add_heading('LIST OF FIGURES', level=1)
    for i in range(1, 39):
        fig_key = f'Figure {i}'
        caption = next((k for k, v in FIGURE_MAP.items() if v.startswith(f'fig{i:02d}')), fig_key)
        fname = FIGURE_MAP.get(fig_key, '')
        label = fname.replace('.png', '').replace('_', ' ') if fname else ''
        fig_titles = {
            1: "Overall System Architecture", 2: "SSH Protocol Handshake Process",
            3: "Three Phases of SSH Brute-Force Attacks (SSHCure Model)", 4: "Taxonomy of Brute-Force Attack Strategies",
            5: "Fail2Ban Static Threshold Detection Mechanism", 6: "Taxonomy of Anomaly Detection Approaches",
            7: "Isolation Forest Tree Partitioning Mechanism", 8: "Anomaly Score Computation in Isolation Forest",
            9: "Extended Isolation Forest Oblique Hyperplane Splits", 10: "LOF Local Density Computation",
            11: "One-Class SVM Decision Boundary in RBF Kernel Space", 12: "Dynamic Threshold Engine Data Flow",
            13: "EWMA Smoothing Behavior at Different Alpha Values", 14: "Data Preprocessing Pipeline (8 Steps)",
            15: "Laboratory Network Topology", 16: "CIC-IDS-2017 Class Distribution (Bar Chart)",
            17: "CIC-IDS-2017 Class Distribution (Log Scale)", 18: "SSH-Patator Traffic Characteristics",
            19: "Feature Correlation Heatmap (Before Filtering)", 20: "Feature Correlation Heatmap (After Filtering)",
            21: "Feature Importance Ranking by Kurtosis (Top 20)", 22: "Model Comparison Bar Chart",
            23: "ROC Curves for Three Models", 24: "Confusion Matrix - Isolation Forest",
            25: "Confusion Matrix - LOF", 26: "Confusion Matrix - One-Class SVM",
            27: "F1 Score vs. Number of Features", 28: "Cross-Validation F1 Distribution (Box Plot)",
            29: "Dynamic Threshold Adaptation Over Time", 30: "Anomaly Score vs. Dynamic Threshold During Attack",
            31: "Severity Level Distribution During Attack Simulation", 32: "AI Detection Time vs. Fail2Ban Detection Time",
            33: "Detection Attempt Count: AI vs. Fail2Ban", 34: "Hyperparameter Tuning Results for Alpha and k",
            35: "Kibana Dashboard - Attack Monitoring", 36: "Kibana Dashboard - Model Performance",
            37: "Kibana Dashboard - Early Prediction Analytics", 38: "System Test Results Summary (15/15 PASS)",
        }
        p = doc.add_paragraph()
        run = p.add_run(f"Figure {i}: {fig_titles.get(i, '')}")
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

    doc.add_page_break()

    # ========== LIST OF TABLES ==========
    doc.add_heading('LIST OF TABLES', level=1)
    table_titles = {
        1: "Comparison of SSH Security Tools and Approaches", 2: "Timeline of Key SSH Brute-Force Detection Research",
        3: "Taxonomy of Anomaly Detection Algorithms", 4: "Comparison of Isolation Forest Variants",
        5: "CIC-IDS-2017 Dataset Class Distribution", 6: "CIC-IDS-2017 Feature Categories",
        7: "Feature Groups by Importance for SSH Detection (4 Tiers)", 8: "Zero-Variance Features Removed",
        9: "Critical Features for SSH Brute-Force Detection", 10: "Hyperparameter Configuration for Three Models",
        11: "Dynamic Threshold Parameter Search Space", 12: "Severity Level Classification Rules",
        13: "Model Comparison Results on CIC-IDS-2017", 14: "Per-Class Detection Results for SSH-Patator",
        15: "Feature Importance Experiment Results", 16: "Cross-Validation Results (5-Fold Stratified)",
        17: "Dynamic Threshold Tuning Results (Alpha x k Grid)", 18: "System Integration Test Results (15 Test Cases)",
        19: "Detection Time Comparison: AI vs. Fail2Ban", 20: "Comparison with State-of-the-Art Methods",
        21: "Hardware and Software Specifications",
    }
    for i in range(1, 22):
        p = doc.add_paragraph()
        run = p.add_run(f"Table {i}: {table_titles.get(i, '')}")
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

    doc.add_page_break()

    # ========== ABBREVIATIONS ==========
    doc.add_heading('ABBREVIATIONS', level=1)
    abbrevs = [
        ("ACL", "Access Control List"), ("AI", "Artificial Intelligence"),
        ("ANN", "Artificial Neural Network"), ("API", "Application Programming Interface"),
        ("AUC", "Area Under the Curve"), ("AUPRC", "Area Under the Precision-Recall Curve"),
        ("CIC", "Canadian Institute for Cybersecurity"), ("CLI", "Command Line Interface"),
        ("CNN", "Convolutional Neural Network"), ("CSAD", "Combined Scoring Anomaly Detection"),
        ("DDoS", "Distributed Denial of Service"), ("DL", "Deep Learning"),
        ("EIF", "Extended Isolation Forest"), ("ELK", "Elasticsearch, Logstash, Kibana"),
        ("EWMA", "Exponentially Weighted Moving Average"), ("FN", "False Negative"),
        ("FP", "False Positive"), ("FPR", "False Positive Rate"),
        ("IDS", "Intrusion Detection System"), ("IF", "Isolation Forest"),
        ("IoT", "Internet of Things"), ("IP", "Internet Protocol"),
        ("IPS", "Intrusion Prevention System"), ("LOF", "Local Outlier Factor"),
        ("LSTM", "Long Short-Term Memory"), ("ML", "Machine Learning"),
        ("MLP", "Multi-Layer Perceptron"), ("NaN", "Not a Number"),
        ("NIDS", "Network Intrusion Detection System"), ("OCSVM", "One-Class Support Vector Machine"),
        ("PPF", "Packets Per Flow"), ("RBF", "Radial Basis Function"),
        ("RFE", "Recursive Feature Elimination"), ("ROC", "Receiver Operating Characteristic"),
        ("SMOTE", "Synthetic Minority Over-sampling Technique"), ("SSH", "Secure Shell"),
        ("SVM", "Support Vector Machine"), ("VM", "Virtual Machine"),
    ]
    add_table(doc, ["Acronym", "Meaning"], abbrevs)

    doc.add_page_break()

    # ========== CHAPTER 1 ==========
    print("  Writing Chapter 1: Introduction...")
    doc.add_heading('CHAPTER 1: INTRODUCTION', level=1)

    doc.add_heading('1.1 Background', level=2)
    bg_paras = [
        "The proliferation of networked computing systems, cloud infrastructure, and distributed architectures has made remote access an indispensable capability for organizations worldwide. At the heart of this capability lies the Secure Shell (SSH) protocol, which has emerged as the de facto standard for secure remote system administration since its introduction by Tatu Ylonen in 1995 [1]. SSH provides encrypted communication channels for interactive login sessions, remote command execution, file transfer, and port forwarding across untrusted networks, making it a cornerstone of modern IT infrastructure management. The protocol specification, formalized in RFC 4251 [1], describes a layered architecture comprising transport, user authentication, and connection protocols that together provide confidentiality, integrity, and server authentication through public-key cryptography.",
        "According to Barrett et al. [2], SSH has become so fundamental to system administration that virtually every Unix-like server deployed on the Internet runs an SSH daemon, and the protocol is increasingly adopted in Windows and IoT environments as well. A 2020 study by Wu et al. [3] analyzing NCSA honeypot data collected over 1,000 days documented approximately 11 billion SSH brute-force attempts from 4.5 million unique IP addresses, illustrating the massive scale of attacks targeting this protocol. This figure underscores the reality that any Internet-facing SSH service will inevitably be subjected to automated brute-force attempts.",
        "Brute-force attacks represent one of the most persistent and prevalent categories of cyber threats targeting SSH services [4]. In these attacks, adversaries systematically attempt large numbers of username and password combinations until valid credentials are discovered. The 2018 Verizon Data Breach Investigations Report [5] ranked brute-force attacks among the top attack types detected by intrusion prevention systems, and subsequent annual reports have consistently confirmed their continued prevalence. Duric [6] documented that such attacks have evolved from simple automated scripts run by individual actors to sophisticated distributed campaigns involving botnets that coordinate login attempts across thousands of source IP addresses from dozens of countries simultaneously.",
        "The evolution of brute-force attack strategies has been documented extensively. Hellemons et al. [7] identified three distinct phases of SSH attacks through flow-based analysis: scanning, brute-force, and die-off. Bezerra et al. [8] analyzed attack durations in high-performance computing environments and found that they follow heavy-tailed distributions, with some campaigns persisting for days. More alarmingly, Wu et al. [3] discovered that advanced attackers employ stolen SSH keys, randomized client version strings, and human-supervised botnets to evade detection, techniques that render simple signature-based and threshold-based defenses ineffective.",
        "Traditional defense mechanisms against SSH brute-force attacks rely primarily on static threshold-based approaches. Fail2Ban [9], the most widely deployed tool in this category, monitors log files for patterns of failed authentication attempts and temporarily bans offending IP addresses after a predetermined number of failures (typically five) within a fixed time window (typically ten minutes). While effective against basic single-source attacks, this reactive approach suffers from several fundamental limitations that have become increasingly critical as attack strategies have evolved. Recent analysis of geographic attack clustering [10] revealed that 73% of successful SSH compromises were preceded by coordinated reconnaissance that never triggered standard Fail2Ban thresholds, with modern botnets coordinating attacks across 200 or more IP addresses from over 40 countries while keeping per-IP attempt counts at only one to three attempts.",
        "The emergence of artificial intelligence and machine learning techniques has opened new avenues for more intelligent and proactive cybersecurity defenses. Anomaly detection, a subset of machine learning focused on identifying data points that deviate significantly from expected patterns, has shown particular promise for intrusion detection applications [11]. Chandola et al. [11] provided a foundational survey categorizing anomaly detection into six major approaches: classification-based, clustering-based, nearest-neighbor-based, statistical, information-theoretic, and spectral. Unlike signature-based methods that require prior knowledge of specific attack patterns, anomaly detection models learn representations of normal behavior and flag deviations as potentially malicious, enabling the detection of previously unseen attack variants [12].",
        "Among anomaly detection algorithms, Isolation Forest [13] has attracted significant attention for network security applications due to its unique approach of explicitly isolating anomalies through random partitioning rather than profiling normal behavior. Its linear time complexity O(t * psi * log(psi)), low memory requirements, and effectiveness on high-dimensional data make it particularly suitable for real-time SSH log analysis. The algorithm has been extended through the Extended Isolation Forest [14] addressing axis-aligned split bias, the Deep Isolation Forest [15] combining isolation with deep representations, and streaming variants [16] handling concept drift in online settings.",
        "However, the application of anomaly detection to SSH security has been primarily studied in offline, batch-processing contexts. The critical gap between academic anomaly detection research and practical SSH defense tools lies in the absence of an adaptive, real-time early prediction mechanism that can leverage AI model outputs to anticipate attacks before they reach conventional detection thresholds. This thesis addresses this gap.",
    ]
    for text in bg_paras:
        add_formatted_paragraph(doc, text, first_line_indent=Cm(1.27))

    add_figure(doc, 'Figure 4', 'Figure 4: Taxonomy of Brute-Force Attack Strategies')

    # 1.2 Problem Statement
    doc.add_heading('1.2 Problem Statement', level=2)
    add_formatted_paragraph(doc, "Despite the availability of tools like Fail2Ban and the growing body of research on machine learning for intrusion detection, SSH services remain vulnerable to brute-force attacks due to four critical gaps in current defense mechanisms:", first_line_indent=Cm(1.27))

    gaps = [
        ("Gap 1: Static thresholds create exploitable vulnerability windows.", "Fail2Ban's default configuration blocks an IP address only after five failed login attempts within a ten-minute window. This static threshold creates a binary detection paradigm that attackers have learned to exploit systematically. An attacker who performs four attempts every nine minutes can probe indefinitely without triggering any defensive response. Similarly, distributed attacks coordinating across hundreds of source IP addresses can individually remain below the threshold while collectively constituting a serious campaign that may succeed through credential stuffing [10]. Recent analysis documented 522 failed login attempts from a single /24 subnet in one day, with coordinated activity from multiple subnets, none of which individually triggered Fail2Ban alerts [17]."),
        ("Gap 2: Reactive-only operation with no predictive capability.", "Current systems operate in a purely reactive mode, taking action only after a predetermined number of failures have already occurred. There is no mechanism to analyze behavioral patterns in real time and anticipate that an ongoing sequence of login attempts is likely to constitute an attack before it reaches a critical threshold [18]. By the time Fail2Ban reacts, the attacker may have already achieved their objective or moved on to the next target in a coordinated campaign."),
        ("Gap 3: No adaptive sensitivity to evolving traffic context.", "The absence of adaptive thresholds means that detection sensitivity remains constant regardless of the current security context. A spike in failed login attempts from an unfamiliar IP address at 3 AM using multiple different usernames should warrant heightened scrutiny compared to a single failed attempt during business hours from a known internal IP, but static-threshold tools treat all events with equal weight [19]. Attar et al. [19] demonstrated that adaptive dynamic thresholds achieve F1 scores of 84.7% compared to 67.8% for static Gaussian thresholds on safety-critical system data."),
        ("Gap 4: Isolated operation without behavioral profiling.", "Fail2Ban operates on individual log lines without maintaining behavioral profiles of IP addresses over time. It cannot correlate that an IP address tried username \"root\" followed by \"admin\" followed by \"user\" within 30 seconds, a pattern highly indicative of automated credential enumeration. The inability to aggregate behavioral indicators across multiple events limits the system's discriminative power between genuine attacks and legitimate authentication errors [3]."),
    ]
    for title, desc in gaps:
        p = doc.add_paragraph()
        run = p.add_run(title + " ")
        run.font.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run = p.add_run(desc)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        p.paragraph_format.space_after = Pt(6)

    add_formatted_paragraph(doc, "These gaps create a clear need for an intelligent detection system that can: (a) analyze SSH authentication patterns in real time using AI-driven anomaly detection, (b) adapt its sensitivity to evolving traffic conditions through dynamic thresholding, (c) incorporate multi-factor behavioral profiling to improve discrimination accuracy, and (d) predict attacks early enough to enable proactive defensive responses before static thresholds are reached.", first_line_indent=Cm(1.27))

    add_figure(doc, 'Figure 5', 'Figure 5: Fail2Ban Static Threshold Detection Mechanism')

    # 1.3 Research Questions
    doc.add_heading('1.3 Research Questions', level=2)
    add_formatted_paragraph(doc, "This thesis addresses the following research questions:")
    rqs = [
        "**RQ1:** How effectively can unsupervised anomaly detection models, specifically Isolation Forest, detect SSH brute-force attacks when trained exclusively on benign authentication traffic?",
        "**RQ2:** Can an EWMA-based dynamic threshold mechanism applied to Isolation Forest anomaly scores enable early prediction of brute-force attacks before they reach conventional static detection thresholds?",
        "**RQ3:** How does Isolation Forest compare with Local Outlier Factor and One-Class SVM in terms of detection accuracy, false positive rate, computational efficiency, and feature robustness for SSH brute-force detection?",
        "**RQ4:** What is the optimal number and composition of network flow features for maximizing SSH brute-force detection performance across different anomaly detection algorithms?",
    ]
    for rq in rqs:
        add_formatted_paragraph(doc, rq)

    # 1.4 Research Objectives
    doc.add_heading('1.4 Research Objectives', level=2)
    add_formatted_paragraph(doc, "This research aims to achieve the following objectives:")
    objectives = [
        "**Develop an AI-based detection system** that applies unsupervised anomaly detection, specifically Isolation Forest, to SSH authentication logs to identify brute-force attack patterns without requiring labeled attack data for training.",
        "**Design and implement an early prediction mechanism** using an EWMA-based dynamic threshold that adapts to real-time behavioral patterns, incorporating per-IP failure rates, username diversity, attempt rapidity, and session persistence to enable warnings before attacks reach the static thresholds used by conventional tools.",
        "**Conduct a rigorous comparative evaluation** of Isolation Forest, Local Outlier Factor (LOF), and One-Class SVM on the CIC-IDS-2017 benchmark dataset with SSH-specific feature optimization, including feature importance experiments and cross-validation.",
        "**Integrate the complete detection system** with Fail2Ban for automated IP blocking and with the ELK Stack (Elasticsearch, Logstash, Kibana) for log collection, storage, and real-time visualization of attack statistics and model performance metrics.",
        "**Validate the system** through comprehensive testing including 43 unit tests and 15 system integration tests covering all critical detection, alerting, and blocking scenarios.",
    ]
    for i, obj in enumerate(objectives, 1):
        add_formatted_paragraph(doc, f"{i}. {obj}")

    # 1.5 Significance
    doc.add_heading('1.5 Significance of the Study', level=2)
    add_formatted_paragraph(doc, "This study contributes to the field of cybersecurity and machine learning in several important ways.", first_line_indent=Cm(1.27))
    sig_sections = [
        ("Practical significance.", "From a practical perspective, the system provides an operational, deployable solution that enhances existing SSH security infrastructure by adding an AI-driven predictive layer. Organizations running Fail2Ban can augment their installations with the proposed AI detection module without replacing their current infrastructure. The modular architecture allows selective deployment; for example, the dynamic threshold engine can be used independently of the Kibana visualization components if the ELK Stack is not available. The system reduces the detection gap from 5+ failures (Fail2Ban default) to 2-3 failures, potentially preventing credential compromise in time-critical scenarios."),
        ("Research significance.", "This work addresses a specific gap in the literature regarding the integration of adaptive dynamic thresholds with unsupervised anomaly detection for SSH brute-force prediction. While individual components, specifically Isolation Forest for network intrusion detection [13], [20], [21], EWMA-based thresholding for anomaly detection [19], [22], and per-IP behavioral analysis for SSH monitoring [7], [23], have been studied independently, their synthesis into a cohesive early prediction system represents a novel contribution. The multi-factor severity classification mechanism, which combines anomaly scores with behavioral indicators (username diversity, attempt rapidity, persistence without success), has not been previously proposed for SSH defense."),
        ("Empirical significance.", "The rigorous comparison of three anomaly detection models on the standardized CIC-IDS-2017 benchmark dataset, supplemented by validation on real SSH logs from controlled laboratory experiments, provides empirical evidence that can guide both researchers and practitioners in selecting appropriate algorithms for SSH security applications. The feature importance experiment characterizing the optimal number of features for each algorithm type is particularly relevant for deployment optimization."),
    ]
    for title, desc in sig_sections:
        p = doc.add_paragraph()
        run = p.add_run(title + " ")
        run.font.bold = True; run.font.name = 'Times New Roman'; run.font.size = Pt(12)
        run = p.add_run(desc)
        run.font.name = 'Times New Roman'; run.font.size = Pt(12)

    # 1.6 Scope and Limitations
    doc.add_heading('1.6 Scope and Limitations', level=2)
    add_formatted_paragraph(doc, "The scope of this project encompasses the design, implementation, and evaluation of an AI-based SSH brute-force detection system with the following boundaries:", first_line_indent=Cm(1.27))

    p = doc.add_paragraph()
    run = p.add_run("In Scope:")
    run.font.bold = True; run.font.name = 'Times New Roman'; run.font.size = Pt(12)
    in_scope = [
        "Detection and early prediction of brute-force attacks targeting SSH services on TCP port 22.",
        "Analysis of authentication logs from /var/log/auth.log on Ubuntu Linux systems.",
        "Evaluation using the CIC-IDS-2017 benchmark dataset and real SSH logs generated from simulated attacks in a VMware-based laboratory.",
        "Three categories of simulated attacks: fast brute-force, slow brute-force, and distributed brute-force.",
        "Comparison of three unsupervised anomaly detection models: Isolation Forest, LOF, and One-Class SVM.",
        "Integration with Fail2Ban for automated IP blocking and ELK Stack for log management and visualization.",
        "Comprehensive testing with unit tests (43 tests) and system integration tests (15 tests).",
    ]
    for item in in_scope:
        p = doc.add_paragraph(item, style='List Bullet')
        for run in p.runs:
            run.font.name = 'Times New Roman'; run.font.size = Pt(12)

    p = doc.add_paragraph()
    run = p.add_run("Limitations:")
    run.font.bold = True; run.font.name = 'Times New Roman'; run.font.size = Pt(12)
    limitations = [
        "The system is designed specifically for SSH brute-force attacks and does not address other attack vectors such as SQL injection, cross-site scripting, denial-of-service, or SSH key theft attacks.",
        "The CIC-IDS-2017 dataset, while widely used as a benchmark, was generated in 2017 and contains known limitations including class imbalance (SSH-Patator at 0.21%), synthetic traffic patterns, and features that may not fully represent contemporary attack techniques [24].",
        "The laboratory SSH log data is generated from simulated attacks using Hydra and Paramiko rather than actual adversaries.",
        "The dynamic threshold parameters (alpha = 0.3, k = 2.5) are optimized on specific attack scenarios and may require re-calibration for production environments.",
        "The current implementation processes log entries sequentially in a single Python process and is not optimized for high-throughput production environments.",
        "The system does not implement concept drift adaptation through online model retraining.",
    ]
    for item in limitations:
        p = doc.add_paragraph(item, style='List Bullet')
        for run in p.runs:
            run.font.name = 'Times New Roman'; run.font.size = Pt(12)

    # 1.7 Thesis Structure
    doc.add_heading('1.7 Thesis Structure', level=2)
    chapters = [
        ("Chapter 1 (Introduction)", "provides the research background, articulates the problem statement through four identified gaps in current SSH defense mechanisms, formulates four research questions, defines five research objectives, and establishes the scope and limitations of the work."),
        ("Chapter 2 (Literature Review)", "presents a comprehensive review of the relevant literature organized into twelve thematic sections covering the SSH protocol, brute-force attack taxonomy, traditional defenses, anomaly detection algorithms (Isolation Forest, LOF, OCSVM), feature selection techniques, dynamic threshold mechanisms, and benchmark datasets."),
        ("Chapter 3 (Methodology)", "describes the research design, system architecture, laboratory environment, data collection methods, the eight-step preprocessing pipeline, model configurations, the EWMA-based dynamic threshold engine design, and evaluation metrics."),
        ("Chapter 4 (Experimental and Results)", "presents the experimental setup and results in eleven sections covering preprocessing outcomes, model comparison metrics, feature importance experiments, cross-validation results, dynamic threshold evaluation, hyperparameter tuning, and system integration test outcomes."),
        ("Chapter 5 (Discussion)", "interprets the findings in relation to the research objectives and existing literature, discusses practical implications for SSH security deployment, and acknowledges limitations and threats to validity."),
        ("Chapter 6 (Conclusion and Future Work)", "synthesizes the key contributions of the thesis and identifies eight directions for future research and development."),
    ]
    for title, desc in chapters:
        p = doc.add_paragraph()
        run = p.add_run(title + " ")
        run.font.bold = True; run.font.name = 'Times New Roman'; run.font.size = Pt(12)
        run = p.add_run(desc)
        run.font.name = 'Times New Roman'; run.font.size = Pt(12)

    doc.add_page_break()

    # ========== CHAPTER 2 ==========
    print("  Writing Chapter 2: Literature Review...")
    build_chapter2(doc)

    # ========== CHAPTER 3 ==========
    print("  Writing Chapter 3: Methodology...")
    build_chapter3(doc)

    # ========== CHAPTER 4 ==========
    print("  Writing Chapter 4: Experimental Results...")
    build_chapter4(doc)

    # ========== CHAPTER 5 ==========
    print("  Writing Chapter 5: Discussion...")
    build_chapter5(doc)

    # ========== CHAPTER 6 ==========
    print("  Writing Chapter 6: Conclusion...")
    build_chapter6(doc)

    # ========== REFERENCES ==========
    print("  Writing References...")
    build_references(doc)

    # ========== APPENDICES ==========
    print("  Writing Appendices...")
    build_appendices(doc)

    # ========== SAVE ==========
    doc.save(OUT_FILE)
    print(f"\nDocument saved to: {OUT_FILE}")
    print(f"Open in Microsoft Word to view the complete thesis with all figures.")


def read_md_section(start_marker, end_marker=None):
    """Read a section from the markdown file."""
    with open(MD_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    capture = False
    result = []
    for line in lines:
        if start_marker in line:
            capture = True
            continue
        if end_marker and end_marker in line and capture:
            break
        if capture:
            result.append(line.rstrip('\n'))
    return result


def parse_md_paragraphs(lines):
    """Parse markdown lines into paragraph blocks."""
    paragraphs = []
    current = []
    in_code = False
    in_table = False

    for line in lines:
        if line.startswith('```'):
            if in_code:
                paragraphs.append(('code', '\n'.join(current)))
                current = []
                in_code = False
            else:
                if current:
                    paragraphs.append(('text', ' '.join(current)))
                    current = []
                in_code = True
            continue

        if in_code:
            current.append(line)
            continue

        if line.startswith('|') and '|' in line[1:]:
            if not in_table:
                if current:
                    paragraphs.append(('text', ' '.join(current)))
                    current = []
                in_table = True
            current.append(line)
            continue
        elif in_table:
            paragraphs.append(('table', current))
            current = []
            in_table = False

        if line.strip() == '':
            if current:
                paragraphs.append(('text', ' '.join(current)))
                current = []
        elif line.startswith('- '):
            if current:
                paragraphs.append(('text', ' '.join(current)))
                current = []
            paragraphs.append(('bullet', line[2:].strip()))
        elif re.match(r'^\d+\.\s', line):
            if current:
                paragraphs.append(('text', ' '.join(current)))
                current = []
            paragraphs.append(('numbered', re.sub(r'^\d+\.\s+', '', line).strip()))
        else:
            current.append(line.strip())

    if current:
        if in_code:
            paragraphs.append(('code', '\n'.join(current)))
        elif in_table:
            paragraphs.append(('table', current))
        else:
            paragraphs.append(('text', ' '.join(current)))

    return paragraphs


def write_md_content(doc, lines, insert_figures=None):
    """Write parsed markdown content to the document with figure insertions."""
    insert_figures = insert_figures or {}
    paragraphs = parse_md_paragraphs(lines)

    for ptype, content in paragraphs:
        if ptype == 'text':
            if content.startswith('*Table') or content.startswith('*Note:') or content.startswith('*Figure'):
                p = doc.add_paragraph()
                run = p.add_run(content.strip('*'))
                run.font.italic = True; run.font.name = 'Times New Roman'; run.font.size = Pt(10)
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                add_formatted_paragraph(doc, content, first_line_indent=Cm(1.27))

            for fig_trigger, fig_key in insert_figures.items():
                if fig_trigger.lower() in content.lower():
                    fig_title_num = int(fig_key.split()[-1])
                    fig_titles = {
                        1: "Overall System Architecture", 2: "SSH Protocol Handshake Process",
                        3: "Three Phases of SSH Brute-Force Attacks", 4: "Taxonomy of Brute-Force Attack Strategies",
                        5: "Fail2Ban Static Threshold", 6: "Taxonomy of Anomaly Detection",
                        7: "Isolation Forest Tree Partitioning", 8: "Anomaly Score Computation",
                        9: "Extended IF Oblique Splits", 10: "LOF Local Density",
                        11: "OCSVM Decision Boundary", 12: "Dynamic Threshold Data Flow",
                        13: "EWMA Smoothing Behavior", 14: "Preprocessing Pipeline (8 Steps)",
                        15: "Laboratory Network Topology", 16: "CIC-IDS-2017 Class Distribution",
                        17: "CIC-IDS-2017 (Log Scale)", 18: "SSH-Patator Traffic",
                        19: "Correlation Heatmap (Before)", 20: "Correlation Heatmap (After)",
                        21: "Feature Kurtosis Ranking", 22: "Model Comparison",
                        23: "ROC Curves", 24: "CM - Isolation Forest",
                        25: "CM - LOF", 26: "CM - OCSVM",
                        27: "F1 vs Features", 28: "CV F1 Box Plot",
                        29: "Threshold Adaptation", 30: "Score vs Threshold",
                        31: "Severity Distribution", 32: "AI vs F2B Time",
                        33: "Detection Attempts", 34: "Hyperparameter Tuning",
                        35: "Kibana Monitoring", 36: "Kibana Performance",
                        37: "Kibana Early Prediction", 38: "Test Results",
                    }
                    add_figure(doc, fig_key, f"Figure {fig_title_num}: {fig_titles.get(fig_title_num, '')}")
                    del insert_figures[fig_trigger]
                    break

        elif ptype == 'bullet':
            p = doc.add_paragraph(style='List Bullet')
            parts = re.split(r'(\*\*.*?\*\*)', content)
            for part in parts:
                if part.startswith('**') and part.endswith('**'):
                    run = p.add_run(part[2:-2])
                    run.font.bold = True
                else:
                    run = p.add_run(part)
                run.font.name = 'Times New Roman'; run.font.size = Pt(12)

        elif ptype == 'numbered':
            p = doc.add_paragraph(style='List Number')
            parts = re.split(r'(\*\*.*?\*\*)', content)
            for part in parts:
                if part.startswith('**') and part.endswith('**'):
                    run = p.add_run(part[2:-2])
                    run.font.bold = True
                else:
                    run = p.add_run(part)
                run.font.name = 'Times New Roman'; run.font.size = Pt(12)

        elif ptype == 'table':
            rows_raw = [r for r in content if not re.match(r'^[\|\s\-:]+$', r)]
            if rows_raw:
                parsed_rows = []
                for r in rows_raw:
                    cells = [c.strip() for c in r.split('|') if c.strip()]
                    parsed_rows.append(cells)
                if len(parsed_rows) > 1:
                    headers = parsed_rows[0]
                    data = parsed_rows[1:]
                    max_cols = max(len(headers), max(len(r) for r in data) if data else 0)
                    while len(headers) < max_cols:
                        headers.append('')
                    for r in data:
                        while len(r) < max_cols:
                            r.append('')
                    add_table(doc, headers, data)

        elif ptype == 'code':
            add_code_block(doc, content)


def build_chapter2(doc):
    doc.add_heading('CHAPTER 2: LITERATURE REVIEW', level=1)
    add_formatted_paragraph(doc, "This chapter provides a comprehensive review of the existing body of research relevant to SSH brute-force attack detection and the application of AI-based anomaly detection with adaptive thresholding. The review is organized thematically into twelve sections, progressing from foundational concepts to the specific research gap addressed by this thesis.", first_line_indent=Cm(1.27))

    lines = read_md_section('### 2.1 Secure Shell', '## CHAPTER 3')
    subsections = re.split(r'### (\d+\.\d+ .+)', '\n'.join(lines))

    fig_map = {
        '2.1': {'SSH Protocol Handshake': 'Figure 2'},
        '2.2': {'SSHCure': 'Figure 3', 'Taxonomy of Brute-Force': 'Figure 4'},
        '2.3': {'Fail2Ban': 'Figure 5'},
        '2.4': {'Chandola et al': 'Figure 6'},
        '2.5': {'isolation-based approach': 'Figure 7', 'anomaly score': 'Figure 8', 'Extended Isolation Forest': 'Figure 9'},
        '2.6': {'Local Outlier Factor': 'Figure 10'},
        '2.7': {'One-Class SVM': 'Figure 11'},
        '2.9': {'EWMA-based dynamic': 'Figure 13'},
    }

    i = 1
    while i < len(subsections):
        if i < len(subsections):
            heading = subsections[i].strip()
            content_text = subsections[i + 1] if i + 1 < len(subsections) else ''
            doc.add_heading(heading, level=2)

            sec_num = heading.split()[0] if heading[0].isdigit() else ''
            figs_for_sec = fig_map.get(sec_num, {})

            content_lines = content_text.strip().split('\n')
            write_md_content(doc, content_lines, dict(figs_for_sec))

            if sec_num == '2.1':
                add_figure(doc, 'Figure 2', 'Figure 2: SSH Protocol Handshake Process')
            elif sec_num == '2.2':
                add_figure(doc, 'Figure 3', 'Figure 3: Three Phases of SSH Brute-Force Attacks (SSHCure Model)')
            elif sec_num == '2.4':
                add_figure(doc, 'Figure 6', 'Figure 6: Taxonomy of Anomaly Detection Approaches')
            elif sec_num == '2.5':
                add_figure(doc, 'Figure 7', 'Figure 7: Isolation Forest Tree Partitioning Mechanism')
                add_figure(doc, 'Figure 8', 'Figure 8: Anomaly Score Computation in Isolation Forest')
                add_figure(doc, 'Figure 9', 'Figure 9: Extended Isolation Forest Oblique Hyperplane Splits')
            elif sec_num == '2.6':
                add_figure(doc, 'Figure 10', 'Figure 10: LOF Local Density Computation')
            elif sec_num == '2.7':
                add_figure(doc, 'Figure 11', 'Figure 11: One-Class SVM Decision Boundary (RBF Kernel Space)')
            elif sec_num == '2.9':
                add_figure(doc, 'Figure 13', 'Figure 13: EWMA Smoothing Behavior at Different Alpha Values')
        i += 2

    doc.add_page_break()


def build_chapter3(doc):
    doc.add_heading('CHAPTER 3: METHODOLOGY', level=1)

    lines = read_md_section('### 3.1 Research Design', '## CHAPTER 4')
    subsections = re.split(r'### (\d+\.\d+ .+)', '\n'.join(lines))

    fig_map_ch3 = {
        '3.2': {'five interconnected modules': 'Figure 1'},
        '3.3': {'VMware Workstation': 'Figure 15'},
        '3.4': {'CIC-IDS-2017': 'Figure 16'},
        '3.5': {'eight steps': 'Figure 14'},
        '3.6': {'four tiers': 'Figure 21'},
        '3.8': {'EWMA Computation': 'Figure 12'},
    }

    i = 1
    while i < len(subsections):
        if i < len(subsections):
            heading = subsections[i].strip()
            content_text = subsections[i + 1] if i + 1 < len(subsections) else ''
            doc.add_heading(heading, level=2)

            sec_num = heading.split()[0]
            figs = fig_map_ch3.get(sec_num, {})

            content_lines = content_text.strip().split('\n')
            sub_subsections = re.split(r'#### (\d+\.\d+\.\d+ .+)', '\n'.join(content_lines))
            if len(sub_subsections) > 1:
                if sub_subsections[0].strip():
                    write_md_content(doc, sub_subsections[0].strip().split('\n'), dict(figs))
                j = 1
                while j < len(sub_subsections):
                    sub_heading = sub_subsections[j].strip()
                    sub_content = sub_subsections[j + 1] if j + 1 < len(sub_subsections) else ''
                    doc.add_heading(sub_heading, level=3)
                    write_md_content(doc, sub_content.strip().split('\n'))
                    j += 2
            else:
                write_md_content(doc, content_lines, dict(figs))

            if sec_num == '3.2':
                add_figure(doc, 'Figure 1', 'Figure 1: Overall System Architecture')
            elif sec_num == '3.3':
                add_figure(doc, 'Figure 15', 'Figure 15: Laboratory Network Topology')
            elif sec_num == '3.4':
                add_figure(doc, 'Figure 16', 'Figure 16: CIC-IDS-2017 Class Distribution')
            elif sec_num == '3.5':
                add_figure(doc, 'Figure 14', 'Figure 14: Data Preprocessing Pipeline (8 Steps)')
            elif sec_num == '3.6':
                add_figure(doc, 'Figure 21', 'Figure 21: Feature Importance Ranking by Kurtosis (Top 20)')
            elif sec_num == '3.8':
                add_figure(doc, 'Figure 12', 'Figure 12: Dynamic Threshold Engine Data Flow')
        i += 2

    doc.add_page_break()


def build_chapter4(doc):
    doc.add_heading('CHAPTER 4: EXPERIMENTAL AND RESULTS', level=1)

    lines = read_md_section('### 4.1 Experimental Setup', '## CHAPTER 5')
    subsections = re.split(r'### (\d+\.\d+ .+)', '\n'.join(lines))

    fig_map_ch4 = {
        '4.2': {'preprocessing pipeline': 'Figure 19'},
        '4.3': {'Model Comparison Results': 'Figure 22'},
        '4.4': {'F1 Score vs': 'Figure 27'},
        '4.5': {'cross-validation': 'Figure 28'},
        '4.6': {'warmup': 'Figure 29'},
        '4.7': {'Hyperparameter': 'Figure 34'},
        '4.8': {'15/15': 'Figure 38'},
        '4.9': {'Detection Time': 'Figure 32'},
        '4.10': {'State-of-the-Art': 'Figure 30'},
    }

    i = 1
    while i < len(subsections):
        if i < len(subsections):
            heading = subsections[i].strip()
            content_text = subsections[i + 1] if i + 1 < len(subsections) else ''
            doc.add_heading(heading, level=2)

            sec_num = heading.split()[0]
            figs = fig_map_ch4.get(sec_num, {})
            content_lines = content_text.strip().split('\n')
            write_md_content(doc, content_lines, dict(figs))

            if sec_num == '4.2':
                add_figure(doc, 'Figure 19', 'Figure 19: Feature Correlation Heatmap (Before Filtering)')
                add_figure(doc, 'Figure 17', 'Figure 17: CIC-IDS-2017 Class Distribution (Log Scale)')
                add_figure(doc, 'Figure 18', 'Figure 18: SSH-Patator Traffic Characteristics')
                add_figure(doc, 'Figure 20', 'Figure 20: Feature Correlation Heatmap (After Filtering)')
            elif sec_num == '4.3':
                add_figure(doc, 'Figure 22', 'Figure 22: Model Comparison Bar Chart')
                add_figure(doc, 'Figure 23', 'Figure 23: ROC Curves for Three Anomaly Detection Models')
                add_figure(doc, 'Figure 24', 'Figure 24: Confusion Matrix - Isolation Forest', 3.5)
                add_figure(doc, 'Figure 25', 'Figure 25: Confusion Matrix - LOF', 3.5)
                add_figure(doc, 'Figure 26', 'Figure 26: Confusion Matrix - One-Class SVM', 3.5)
            elif sec_num == '4.4':
                add_figure(doc, 'Figure 27', 'Figure 27: F1 Score vs. Number of Features')
            elif sec_num == '4.5':
                add_figure(doc, 'Figure 28', 'Figure 28: Cross-Validation F1 Distribution (Box Plot)')
            elif sec_num == '4.6':
                add_figure(doc, 'Figure 29', 'Figure 29: Dynamic Threshold Adaptation Over Time')
                add_figure(doc, 'Figure 30', 'Figure 30: Anomaly Score vs. Dynamic Threshold During Attack')
                add_figure(doc, 'Figure 31', 'Figure 31: Severity Level Distribution')
            elif sec_num == '4.7':
                add_figure(doc, 'Figure 34', 'Figure 34: Hyperparameter Tuning Results (Alpha x k Grid)')
            elif sec_num == '4.8':
                add_figure(doc, 'Figure 38', 'Figure 38: System Test Results Summary (15/15 PASS)')
            elif sec_num == '4.9':
                add_figure(doc, 'Figure 32', 'Figure 32: AI vs. Fail2Ban Detection Time')
                add_figure(doc, 'Figure 33', 'Figure 33: Detection Attempt Count: AI vs. Fail2Ban')
            elif sec_num == '4.10':
                add_figure(doc, 'Figure 35', 'Figure 35: Kibana Dashboard - Attack Monitoring')
                add_figure(doc, 'Figure 36', 'Figure 36: Kibana Dashboard - Model Performance')
                add_figure(doc, 'Figure 37', 'Figure 37: Kibana Dashboard - Early Prediction Analytics')
        i += 2

    doc.add_page_break()


def build_chapter5(doc):
    doc.add_heading('CHAPTER 5: DISCUSSION', level=1)
    lines = read_md_section('### 5.1 Restatement', '## CHAPTER 6')
    subsections = re.split(r'### (\d+\.\d+ .+)', '\n'.join(lines))

    i = 1
    while i < len(subsections):
        if i < len(subsections):
            heading = subsections[i].strip()
            content_text = subsections[i + 1] if i + 1 < len(subsections) else ''
            doc.add_heading(heading, level=2)
            content_lines = content_text.strip().split('\n')
            write_md_content(doc, content_lines)
        i += 2

    doc.add_page_break()


def build_chapter6(doc):
    doc.add_heading('CHAPTER 6: CONCLUSION AND FUTURE WORK', level=1)
    lines = read_md_section('### 6.1 Conclusion', '## REFERENCES')
    subsections = re.split(r'### (\d+\.\d+ .+)', '\n'.join(lines))

    i = 1
    while i < len(subsections):
        if i < len(subsections):
            heading = subsections[i].strip()
            content_text = subsections[i + 1] if i + 1 < len(subsections) else ''
            doc.add_heading(heading, level=2)
            content_lines = content_text.strip().split('\n')
            write_md_content(doc, content_lines)
        i += 2

    doc.add_page_break()


def build_references(doc):
    doc.add_heading('REFERENCES', level=1)
    lines = read_md_section('## REFERENCES', '## APPENDICES')

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith('[') and ']' in line:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.first_line_indent = Cm(-1.0)

            ref_match = re.match(r'\[(\d+)\]\s*(.*)', line)
            if ref_match:
                num = ref_match.group(1)
                text = ref_match.group(2)
                run = p.add_run(f"[{num}]  ")
                run.font.bold = True; run.font.name = 'Times New Roman'; run.font.size = Pt(10)
                run = p.add_run(text)
                run.font.name = 'Times New Roman'; run.font.size = Pt(10)

    doc.add_page_break()


def build_appendices(doc):
    doc.add_heading('APPENDICES', level=1)

    doc.add_heading('Appendix A: Project Source Code Structure', level=2)
    code_struct = """capstone-project/
  src/
    preprocessing/     # IDSPreprocessor class, feature_config.py
    models/            # isolation_forest.py, lof_model.py, ocsvm_model.py, model_compare.py
    detection/         # dynamic_threshold.py, log_parser.py, alert_engine.py
    prevention/        # fail2ban_integration.py
    monitor/           # ai_monitor.py (main orchestrator)
  notebooks/           # 01-05: exploration, preprocessing, training, comparison, threshold demo
  scripts/             # simulate_attack.py, setup_elk.sh, setup_fail2ban.sh
                       # hyperparameter_tuning.py, system_test_runner.py
  tests/               # test_preprocessing.py, test_models.py, test_threshold.py
  config/              # logstash/ssh-logs.conf, fail2ban/jail.local, elasticsearch/
  kibana/              # dashboard_export.ndjson"""
    add_code_block(doc, code_struct)

    doc.add_heading('Appendix B: Key Configuration Files', level=2)
    add_formatted_paragraph(doc, "Logstash SSH Log Pipeline configuration (config/logstash/ssh-logs.conf) parses auth.log entries using grok filters for four event types: Failed password, Accepted password, Accepted publickey, and Invalid user. Each parsed event is enriched with GeoIP data and indexed to Elasticsearch.")
    add_formatted_paragraph(doc, "Fail2Ban jail configuration (config/fail2ban/jail.local) defines two jails: the standard sshd jail (maxretry=5, bantime=3600) and an AI-enhanced sshd-ai jail (maxretry=10, bantime=7200) for events escalated by the AI detection module.")
    add_formatted_paragraph(doc, "Elasticsearch index template (config/elasticsearch/ssh-index-template.json) defines mappings for SSH log fields including AI detection metadata (anomaly_score, severity, dynamic_threshold) and IP behavioral metrics (fail_count_window, fail_rate, unique_users_tried).")

    doc.add_heading('Appendix C: Dynamic Threshold Algorithm Pseudocode', level=2)
    algo = """ALGORITHM: ProcessSSHEvent(ip, timestamp, anomaly_score, username)
INPUT: Source IP, event timestamp, IF anomaly score, attempted username
OUTPUT: DetectionResult with severity, prediction, and action recommendation

1. UPDATE IP behavioral profile:
   - Append timestamp to IP's failure history
   - Add username to IP's attempted usernames set
   - Compute window metrics: fail_count, fail_rate, avg_interval

2. UPDATE EWMA threshold:
   - mu <- alpha * score + (1-alpha) * mu
   - sigma^2 <- alpha * (score - mu)^2 + (1-alpha) * sigma^2
   - threshold <- mu + k * sqrt(sigma^2)

3. COMPUTE behavioral bonuses:
   - IF fail_rate > 0.05/sec: bonus += 0.3
   - IF unique_usernames >= 3: bonus += 0.3
   - IF total_failures >= 3 AND successes == 0: bonus += 0.2
   - IF avg_interval < 3.0 sec: bonus += 0.3
   - IF anomaly_score > 0.7: bonus += 0.2

4. CLASSIFY severity:
   - effective_ratio <- score/threshold + bonus
   - IF ratio >= 2.0: CRITICAL
   - ELIF ratio >= 1.3: HIGH
   - ELIF ratio >= 0.8: MEDIUM
   - ELIF ratio >= 0.5: LOW
   - ELSE: NORMAL

5. DETERMINE action:
   - IF severity in {HIGH, CRITICAL} AND fail_count >= min_threshold:
     is_attack_predicted <- TRUE
   - IF severity == CRITICAL:
     Execute: fail2ban-client set sshd banip <ip>

6. RETURN DetectionResult(severity, prediction, action, metrics)"""
    add_code_block(doc, algo)

    doc.add_heading('Appendix D: System Integration Test Log (Sample)', level=2)
    test_log = """2026-03-11 [INFO] ============================================================
2026-03-11 [INFO] SYSTEM TEST RUNNER - Starting all tests
2026-03-11 [INFO] ============================================================
2026-03-11 [WARNING] [ALERT][HIGH] IP=10.0.0.1 | Score=0.7000 | Action=block
2026-03-11 [INFO] [DRY RUN] Would ban IP 10.0.0.1 | Reason: Test
...
2026-03-11 [INFO] ========================================================
2026-03-11 [INFO] SYSTEM TEST REPORT
2026-03-11 [INFO] ========================================================
2026-03-11 [INFO] Results: 15/15 PASSED
2026-03-11 [INFO] TOTAL: 15/15 passed (100.0%)"""
    add_code_block(doc, test_log)


if __name__ == '__main__':
    build_document()
