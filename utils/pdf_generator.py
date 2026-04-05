import os
from typing import Optional

# Language to Font Mapping
LANG_FONT_MAP = {
    'zh': 'UniFont_CN', # Chinese
    'ja': 'UniFont_JP', # Japanese
    'ko': 'UniFont_KR', # Korean
    'hi': 'UniFont_IN', # Hindi
    'mr': 'UniFont_IN', # Marathi
    'ar': 'UniFont_AR', # Arabic
    'ru': 'UniFont_RU', # Russian
    'auto': 'UniFont_IN', # Default to Indic font for auto as a safety fallback
    'default': 'UniFont_Latin'
}

class PDFGenerator:
    """
    Unicode-aware PDF generator.
    Automatically finds or downloads fonts that support all scripts:
    Hindi, Arabic, Chinese, Japanese, Korean, Cyrillic, Latin, etc.
    Uses ReportLab as primary backend.
    """

    def __init__(self):
        self._fonts_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts"
        )
        os.makedirs(self._fonts_dir, exist_ok=True)

        # Register all available system fonts for different languages
        self._registered_fonts = {}
        self._setup_fonts()
        self._backend = self._setup_backend()

    # ── Font discovery ─────────────────────────────────────────────────────────

    def _setup_fonts(self):
        """Find and register fonts for various language families."""
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        # Map internal font names to possible system paths
        font_definitions = {
            'UniFont_Latin': [
                r"C:\Windows\Fonts\arial.ttf",
                r"C:\Windows\Fonts\calibri.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/System/Library/Fonts/Helvetica.ttc"
            ],
            'UniFont_IN': [
                r"C:\Windows\Fonts\Nirmala.ttc",
                r"C:\Windows\Fonts\NirmalaUI.ttc",
                r"C:\Windows\Fonts\Nirmala.ttf",
                os.path.join(self._fonts_dir, "NotoSansDevanagari-Regular.ttf")
            ],
            'UniFont_CN': [
                r"C:\Windows\Fonts\msyh.ttc",   # Microsoft YaHei
                r"C:\Windows\Fonts\simsun.ttc", # SimSun
                r"C:\Windows\Fonts\msjh.ttc",   # Microsoft JhengHei
            ],
            'UniFont_JP': [
                r"C:\Windows\Fonts\msgothic.ttc",
                r"C:\Windows\Fonts\msmincho.ttc",
                r"C:\Windows\Fonts\YuGothR.ttc",
            ],
            'UniFont_KR': [
                r"C:\Windows\Fonts\malgun.ttf",
                r"C:\Windows\Fonts\batang.ttc",
            ],
            'UniFont_AR': [
                r"C:\Windows\Fonts\arial.ttf",    # Arial supports Arabic on Windows
                r"C:\Windows\Fonts\seguihis.ttf", # Segoe UI Historic
                r"C:\Windows\Fonts\times.ttf"
            ],
            'UniFont_RU': [
                r"C:\Windows\Fonts\arial.ttf", # Arial supports Cyrillic
                r"C:\Windows\Fonts\times.ttf"
            ]
        }

        for internal_name, paths in font_definitions.items():
            for path in paths:
                if os.path.exists(path):
                    try:
                        pdfmetrics.registerFont(TTFont(internal_name, path))
                        self._registered_fonts[internal_name] = internal_name
                        print(f"[PDF] Registered {internal_name} from {path}")
                        break
                    except Exception as e:
                        print(f"[PDF] Failed to register {internal_name} from {path}: {e}")
            
            if internal_name not in self._registered_fonts:
                self._registered_fonts[internal_name] = 'Helvetica' # Fallback

    # ── Backend setup ──────────────────────────────────────────────────────────

    def _setup_backend(self) -> Optional[str]:
        try:
            from reportlab.pdfbase import pdfmetrics
            return "reportlab"
        except ImportError:
            print("[PDF] ERROR: Install reportlab: pip install reportlab")
            return None

    # ── Public API ─────────────────────────────────────────────────────────────

    def create_pdf(self, text_content: str, output_path: str,
                   title: str = "Document", 
                   source_lang: str = 'en', 
                   target_lang: str = None) -> bool:
        """
        Creates a PDF. If target_lang is provided, it expects text_content
        to be a combined block with markers or handles it accordingly.
        """
        if not text_content or not text_content.strip():
            return False
        
        if self._backend == "reportlab":
            return self._create_reportlab(text_content, output_path, title, source_lang, target_lang)
        
        return False

    def is_available(self) -> bool:
        return self._backend is not None

    # ── ReportLab backend ──────────────────────────────────────────────────────

    @staticmethod
    def _xml_escape(text: str) -> str:
        return (
            text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    def _get_font_for_lang(self, lang_code: str) -> str:
        return self._registered_fonts.get(LANG_FONT_MAP.get(lang_code, 'UniFont_Latin'), 'Helvetica')

    def _create_reportlab(self, text_content: str, output_path: str,
                          title: str, source_lang: str = 'en', 
                          target_lang: str = None) -> bool:
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.lib.enums import TA_LEFT, TA_JUSTIFY
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

            doc = SimpleDocTemplate(
                output_path,
                pagesize=A4,
                rightMargin=55, leftMargin=55,
                topMargin=55, bottomMargin=55,
                title=title,
                author="Smart Document Extractor",
            )

            # Define dynamic style generator
            def get_style(name, lang, is_title=False):
                font = self._get_font_for_lang(lang)
                return ParagraphStyle(
                    name,
                    fontName=font,
                    fontSize=15 if is_title else 11,
                    leading=22 if is_title else 18,
                    spaceAfter=14 if is_title else 8,
                    alignment=TA_LEFT if is_title else TA_JUSTIFY,
                    textColor="#111827",
                    wordWrap="CJK" if lang in ['zh', 'ja', 'ko'] else None
                )

            story = [
                Paragraph(self._xml_escape(title), get_style("DocTitle", 'en', True)),
                Spacer(1, 0.12 * inch),
            ]

            # Detect segments based on markers added in main.py
            lines = text_content.split("\n")
            current_lang = source_lang
            
            for line in lines:
                line = line.strip()
                if not line:
                    story.append(Spacer(1, 0.08 * inch))
                    continue
                
                # Check for markers
                if "--- ORIGINAL TEXT" in line:
                    current_lang = source_lang
                    story.append(Paragraph(f"<b>{self._xml_escape(line)}</b>", get_style("SectionHeader", 'en')))
                    continue
                elif "--- TRANSLATED TEXT" in line:
                    current_lang = target_lang or 'en'
                    story.append(Paragraph(f"<b>{self._xml_escape(line)}</b>", get_style("SectionHeader", 'en')))
                    continue

                style = get_style(f"Body_{current_lang}", current_lang)
                story.append(Paragraph(self._xml_escape(line), style))

            doc.build(story)
            print(f"[PDF] Created with multi-font support: {output_path}")
            return True

        except Exception as e:
            print(f"[PDF] ReportLab error: {e}")
            return False

    # ── fpdf2 backend ──────────────────────────────────────────────────────────

    def _create_fpdf2(self, text_content: str, output_path: str,
                      title: str) -> bool:
        try:
            from fpdf import FPDF

            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.add_page()

            font_registered = False
            if self._font_path:
                try:
                    pdf.add_font("UniFont", style="", fname=self._font_path)
                    font_registered = True
                except Exception as e:
                    print(f"[PDF] fpdf2 font error: {e}")

            def set_font(size):
                if font_registered:
                    pdf.set_font("UniFont", size=size)
                else:
                    pdf.set_font("Helvetica", size=size)

            set_font(15)
            pdf.multi_cell(0, 10, txt=title, align="L", new_x="LMARGIN", new_y="NEXT")
            pdf.ln(5)

            set_font(11)
            for para in text_content.split("\n"):
                para = para.strip()
                if para:
                    pdf.multi_cell(0, 8, txt=para, align="J",
                                   new_x="LMARGIN", new_y="NEXT")
                    pdf.ln(1)
                else:
                    pdf.ln(4)

            pdf.output(output_path)
            print(f"[PDF] Created (fpdf2): {output_path}")
            return True

        except Exception as e:
            print(f"[PDF] fpdf2 error: {e}")
            return self._create_plain_text_fallback(text_content, output_path, title)

    # ── Plain text fallback ────────────────────────────────────────────────────

    @staticmethod
    def _create_plain_text_fallback(text_content: str, output_path: str,
                                    title: str) -> bool:
        """
        Last-resort: write content as UTF-8 text file instead of PDF.
        At least the user won't lose their data.
        """
        try:
            txt_path = output_path.replace(".pdf", "_fallback.txt")
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(f"# {title}\n\n")
                f.write(text_content)
            print(f"[PDF] Saved as plain text fallback: {txt_path}")
            return False
        except Exception:
            return False
