"""Small helpers on top of python-docx for the final report: styles, headings, paragraphs with
**bold** / *italic* markup, bullet lists, numbered figures and tables with captions, TOC field."""
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BODY_FONT = "Calibri"
HEAD_COLOR = RGBColor(0x1F, 0x3A, 0x5F)


class Report:
    def __init__(self):
        self.doc = Document()
        self.fig_no = 0
        self.tab_no = 0
        sec = self.doc.sections[0]
        sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
        for side in ("left_margin", "right_margin"):
            setattr(sec, side, Cm(2.3))
        sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.2)
        st = self.doc.styles
        normal = st["Normal"]
        normal.font.name, normal.font.size = BODY_FONT, Pt(11)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        pf = normal.paragraph_format
        pf.space_after, pf.line_spacing = Pt(6), 1.15
        for lvl, size, before in ((1, 16, 18), (2, 13, 12), (3, 11.5, 10)):
            s = st[f"Heading {lvl}"]
            s.font.name, s.font.size, s.font.bold = BODY_FONT, Pt(size), True
            s.font.color.rgb = HEAD_COLOR
            rf = s.element.rPr.find(qn("w:rFonts"))
            if rf is None:
                rf = OxmlElement("w:rFonts"); s.element.rPr.append(rf)
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                rf.set(qn(a), BODY_FONT)
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if rf.get(qn(a)) is not None:
                    del rf.attrib[qn(a)]
            s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(before), Pt(6)
            s.paragraph_format.keep_with_next = True
        cap = st["Caption"]
        cap.font.name, cap.font.size, cap.font.italic, cap.font.bold = BODY_FONT, Pt(9.5), False, False
        cap.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        cap.paragraph_format.space_after = Pt(10)
        self._footer_page_numbers(sec)

    # ------------------------------------------------------------------ basics
    def _footer_page_numbers(self, sec):
        p = sec.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._field(p, "PAGE", "1")

    @staticmethod
    def _field(paragraph, instr, placeholder=""):
        r = paragraph.add_run()
        for tag, attr in (("w:fldChar", {"w:fldCharType": "begin"}),
                          ("w:instrText", None), ("w:fldChar", {"w:fldCharType": "separate"})):
            el = OxmlElement(tag)
            if attr:
                for k, v in attr.items():
                    el.set(qn(k), v)
            else:
                el.set(qn("xml:space"), "preserve"); el.text = f" {instr} "
            r._r.append(el)
        r2 = paragraph.add_run(placeholder)
        end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
        r3 = paragraph.add_run(); r3._r.append(end)
        return r2

    def _runs(self, p, text):
        """Add text with **bold**, *italic* and `code` markup."""
        for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
            if not part:
                continue
            if part.startswith("**"):
                p.add_run(part[2:-2]).bold = True
            elif part.startswith("*"):
                p.add_run(part[1:-1]).italic = True
            elif part.startswith("`"):
                r = p.add_run(part[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9.5)
            else:
                p.add_run(part)
        return p

    def h1(self, t, new_page=True):
        if new_page:
            self.page_break()
        return self.doc.add_heading(t, level=1)

    def h2(self, t):
        return self.doc.add_heading(t, level=2)

    def h3(self, t):
        return self.doc.add_heading(t, level=3)

    def p(self, text, align_justify=True, style=None):
        p = self.doc.add_paragraph(style=style)
        if align_justify:
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        return self._runs(p, text)

    def bullets(self, items, numbered=False):
        for it in items:
            p = self.doc.add_paragraph(style="List Number" if numbered else "List Bullet")
            p.paragraph_format.space_after = Pt(3)
            self._runs(p, it)

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def toc(self):
        p = self.doc.add_paragraph()
        self._field(p, 'TOC \\o "1-2" \\h \\z \\u', "Right-click and choose Update Field to build the table of contents.")

    # ------------------------------------------------------------------ floats
    def figure(self, path, caption, width_cm=15.5):
        p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        self.fig_no += 1
        c = self.doc.add_paragraph(style="Caption")
        r = c.add_run(f"Figure {self.fig_no}. "); r.bold = True
        self._runs(c, caption)
        return self.fig_no

    def table(self, header, rows, caption, col_widths_cm=None, font_pt=9, align_first_left=True):
        self.tab_no += 1
        c = self.doc.add_paragraph(style="Caption")
        c.paragraph_format.keep_with_next = True
        r = c.add_run(f"Table {self.tab_no}. "); r.bold = True
        self._runs(c, caption)
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        t.style = "Light Grid Accent 1" if "Light Grid Accent 1" in [s.name for s in self.doc.styles] else "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate([header] + rows):
            for j, val in enumerate(row):
                cell = t.cell(i, j)
                cell.text = ""
                par = cell.paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                par.alignment = WD_ALIGN_PARAGRAPH.LEFT if (j == 0 and align_first_left) else WD_ALIGN_PARAGRAPH.CENTER
                self._runs(par, str(val))
                for run in par.runs:
                    run.font.size = Pt(font_pt)
                    if i == 0:
                        run.bold = True
                if col_widths_cm:
                    cell.width = Cm(col_widths_cm[j])
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return self.tab_no

    def save(self, path):
        self.doc.save(str(path))
