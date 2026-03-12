#!/usr/bin/env python3
"""
Generate thesis PDF from the markdown content using fpdf2.
Produces a professional-looking PDF with proper formatting.
"""

import os
import re
import sys

from fpdf import FPDF

THESIS_MD = os.path.join(os.path.dirname(__file__), "thesis_report.md")
OUTPUT_PDF = os.path.join(os.path.dirname(__file__), "thesis_report.pdf")


def sanitize_latin1(text):
    """Replace unicode characters that latin-1 cannot encode."""
    replacements = {
        "\u2013": "-", "\u2014": "--", "\u2018": "'", "\u2019": "'",
        "\u201c": '"', "\u201d": '"', "\u2022": "-", "\u00d7": "x",
        "\u2264": "<=", "\u2265": ">=", "\u03b1": "alpha", "\u03c8": "psi",
        "\u03bc": "mu", "\u03c3": "sigma", "\u03b8": "theta", "\u03bd": "nu",
        "\u03b3": "gamma", "\u221a": "sqrt", "\u2208": "in", "\u2260": "!=",
        "\u2192": "->", "\u2190": "<-",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    try:
        text.encode("latin-1")
    except UnicodeEncodeError:
        text = text.encode("ascii", errors="replace").decode("ascii")
    return text


class ThesisPDF(FPDF):

    def __init__(self):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=25)

    def header(self):
        if self.page_no() > 1:
            self.set_font("Helvetica", "I", 9)
            self.set_text_color(100, 100, 100)
            self.cell(0, 8, "FPT University - Capstone Project IAP491", align="L")
            self.cell(0, 8, f"Page {self.page_no()}", align="R", new_x="LMARGIN", new_y="NEXT")
            self.set_draw_color(180, 180, 180)
            self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
            self.ln(3)

    def footer(self):
        pass

    def chapter_title(self, title):
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(0, 51, 102)
        self.ln(5)
        self.multi_cell(0, 10, sanitize_latin1(title), align="L")
        self.set_draw_color(0, 51, 102)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(4)
        self.set_text_color(0, 0, 0)

    def section_title(self, title):
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(0, 70, 130)
        self.ln(3)
        self.multi_cell(0, 8, sanitize_latin1(title), align="L")
        self.ln(2)
        self.set_text_color(0, 0, 0)

    def subsection_title(self, title):
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(50, 50, 50)
        self.ln(2)
        self.multi_cell(0, 7, sanitize_latin1(title), align="L")
        self.ln(1)
        self.set_text_color(0, 0, 0)

    def body_text(self, text):
        self.set_font("Helvetica", "", 11)
        self.multi_cell(0, 6, sanitize_latin1(text), align="J")
        self.ln(2)

    def bold_text(self, text):
        self.set_font("Helvetica", "B", 11)
        self.multi_cell(0, 6, text)
        self.set_font("Helvetica", "", 11)

    def bullet_item(self, text, indent=10):
        x = self.get_x()
        self.set_x(x + indent)
        self.set_font("Helvetica", "", 11)
        bullet = "- "
        self.multi_cell(self.w - self.r_margin - self.get_x(), 6, bullet + sanitize_latin1(text))
        self.ln(1)

    def numbered_item(self, number, text, indent=10):
        x = self.get_x()
        self.set_x(x + indent)
        self.set_font("Helvetica", "", 11)
        self.multi_cell(self.w - self.r_margin - self.get_x(), 6, f"{number}. {sanitize_latin1(text)}")
        self.ln(1)

    def table_row(self, cells, widths, bold=False, header=False):
        style = "B" if (bold or header) else ""
        self.set_font("Helvetica", style, 9)
        if header:
            self.set_fill_color(0, 51, 102)
            self.set_text_color(255, 255, 255)
        else:
            self.set_fill_color(245, 245, 245)
            self.set_text_color(0, 0, 0)

        row_h = 7
        for i, cell in enumerate(cells):
            w = widths[i] if i < len(widths) else 30
            safe_text = sanitize_latin1(str(cell))[:int(w / 2)]
            self.cell(w, row_h, safe_text, border=1, fill=header, align="L")
        self.ln(row_h)
        self.set_text_color(0, 0, 0)

    def code_block(self, text):
        self.set_font("Courier", "", 8)
        self.set_fill_color(240, 240, 240)
        for line in text.split("\n"):
            self.cell(0, 5, "  " + sanitize_latin1(line[:100]), fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(3)
        self.set_font("Helvetica", "", 11)


def clean_md(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    text = re.sub(r"`(.+?)`", r"\1", text)
    text = text.replace("---", "")
    text = text.replace("\u2013", "-").replace("\u2014", "--")
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2022", "-").replace("\u00d7", "x")
    text = text.replace("\u2264", "<=").replace("\u2265", ">=")
    text = text.replace("\u03b1", "alpha").replace("\u03c8", "psi")
    text = text.replace("\u221a", "sqrt")
    try:
        text.encode("latin-1")
    except UnicodeEncodeError:
        text = text.encode("ascii", errors="replace").decode("ascii")
    return text.strip()


def build_pdf():
    with open(THESIS_MD, "r", encoding="utf-8") as f:
        content = f.read()

    pdf = ThesisPDF()
    pdf.set_margins(25, 25, 25)

    # ---- TITLE PAGE ----
    pdf.add_page()
    pdf.ln(30)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "MINISTRY OF EDUCATION AND TRAINING", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "FPT UNIVERSITY", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    pdf.set_draw_color(0, 51, 102)
    pdf.set_line_width(0.8)
    pdf.line(25, pdf.get_y(), pdf.w - 25, pdf.get_y())
    pdf.ln(15)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 10, "Capstone Project Document", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(0, 51, 102)
    pdf.multi_cell(0, 12, "Application of AI in Detecting and\nPreventing Brute-Force Attacks\non SSH Systems with Early Prediction", align="C")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(15)
    pdf.set_font("Helvetica", "", 11)
    info_lines = [
        "Group Members:  [Student 1], [Student 2], [Student 3], [Student 4]",
        "Supervisor:     [Supervisor Name]",
        "Project Code:   IAP491",
    ]
    for line in info_lines:
        pdf.cell(0, 8, line, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(20)
    pdf.line(25, pdf.get_y(), pdf.w - 25, pdf.get_y())
    pdf.ln(5)
    pdf.set_font("Helvetica", "I", 12)
    pdf.cell(0, 10, "Hanoi, 2026", align="C", new_x="LMARGIN", new_y="NEXT")

    lines = content.split("\n")
    i = 0
    in_table = False
    in_code = False
    code_buffer = []
    current_table_widths = []

    skip_patterns = [
        "# MINISTRY", "# FPT UNIVERSITY", "# Capstone Project Document",
        "## Application of AI", "**Group Members", "| Student Name",
        "||----", "| [Student", "**Supervisor:**", "**Capstone Project",
        "*Hanoi, 2026*",
    ]

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if any(stripped.startswith(p) for p in skip_patterns):
            i += 1
            continue

        if stripped == "---":
            i += 1
            continue

        if stripped.startswith("```") and not in_code:
            in_code = True
            code_buffer = []
            i += 1
            continue
        elif stripped.startswith("```") and in_code:
            in_code = False
            if code_buffer:
                pdf.code_block("\n".join(code_buffer))
            code_buffer = []
            i += 1
            continue
        elif in_code:
            code_buffer.append(stripped)
            i += 1
            continue

        if stripped.startswith("## CHAPTER") or stripped.startswith("## ABSTRACT") or stripped.startswith("## ACKNOWLEDGEMENT") or stripped.startswith("## LIST OF") or stripped.startswith("## ABBREVIATIONS") or stripped.startswith("## REFERENCES") or stripped.startswith("## APPENDICES") or stripped.startswith("## TABLE OF CONTENTS"):
            pdf.add_page()
            title_text = stripped.lstrip("#").strip()
            pdf.chapter_title(title_text)
            i += 1
            continue

        if stripped.startswith("### "):
            title_text = stripped.lstrip("#").strip()
            pdf.section_title(title_text)
            i += 1
            continue

        if stripped.startswith("#### "):
            title_text = stripped.lstrip("#").strip()
            pdf.subsection_title(title_text)
            i += 1
            continue

        if stripped.startswith("| ") and "---" not in stripped:
            cells = [c.strip() for c in stripped.split("|") if c.strip()]
            if cells:
                n_cols = len(cells)
                avail = pdf.w - pdf.l_margin - pdf.r_margin
                col_w = avail / n_cols
                widths = [col_w] * n_cols

                is_header = not in_table
                pdf.table_row(cells, widths, header=is_header)
                in_table = True
            i += 1
            continue
        elif stripped.startswith("|") and "---" in stripped:
            i += 1
            continue
        else:
            if in_table:
                in_table = False
                pdf.ln(3)

        if stripped.startswith("- **") or stripped.startswith("- "):
            text = clean_md(stripped.lstrip("- "))
            pdf.bullet_item(text)
            i += 1
            continue

        if re.match(r"^\d+\.\s", stripped):
            match = re.match(r"^(\d+)\.\s(.+)", stripped)
            if match:
                pdf.numbered_item(match.group(1), clean_md(match.group(2)))
            i += 1
            continue

        if stripped.startswith("*Table") or stripped.startswith("*Figure") or stripped.startswith("*Note:"):
            pdf.set_font("Helvetica", "I", 10)
            pdf.multi_cell(0, 5, clean_md(stripped.strip("*")))
            pdf.set_font("Helvetica", "", 11)
            pdf.ln(2)
            i += 1
            continue

        if stripped and not stripped.startswith("#") and not stripped.startswith("|"):
            para_lines = [stripped]
            j = i + 1
            while j < len(lines):
                next_line = lines[j].strip()
                if (not next_line or next_line.startswith("#") or
                    next_line.startswith("|") or next_line.startswith("- ") or
                    next_line.startswith("```") or next_line == "---" or
                    re.match(r"^\d+\.\s", next_line) or
                    next_line.startswith("*Table") or next_line.startswith("*Figure")):
                    break
                para_lines.append(next_line)
                j += 1
            full_para = " ".join(para_lines)
            pdf.body_text(clean_md(full_para))
            i = j
            continue

        i += 1

    pdf.output(OUTPUT_PDF)
    print(f"PDF generated: {OUTPUT_PDF}")
    print(f"Pages: {pdf.page_no()}")
    file_size = os.path.getsize(OUTPUT_PDF)
    print(f"File size: {file_size / 1024:.0f} KB")


if __name__ == "__main__":
    build_pdf()
