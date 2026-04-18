from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


OUTPUT_DIR = Path('generated_docs')
OUTPUT_DIR.mkdir(exist_ok=True)


def _find_font_path() -> str:
    candidates = [
        '/System/Library/Fonts/Supplemental/Arial.ttf',
        '/Library/Fonts/Arial.ttf',
        '/System/Library/Fonts/Supplemental/Times New Roman.ttf',
        '/Library/Fonts/Times New Roman.ttf',
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    raise FileNotFoundError('Не найден системный шрифт с кириллицей. Установи Arial.ttf или Times New Roman.ttf.')


def _register_font() -> str:
    font_name = 'HRDocFont'
    try:
        pdfmetrics.getFont(font_name)
        return font_name
    except KeyError:
        pass

    font_path = _find_font_path()
    pdfmetrics.registerFont(TTFont(font_name, font_path))
    return font_name


def _safe_filename(prefix: str, full_name: str) -> Path:
    safe_name = '_'.join((full_name or 'document').strip().split())
    return OUTPUT_DIR / f'{prefix}_{safe_name}.pdf'


def _build_styles(font_name: str) -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        'right': ParagraphStyle(
            'HRRight',
            parent=base['Normal'],
            fontName=font_name,
            fontSize=12,
            leading=16,
            alignment=TA_RIGHT,
            spaceAfter=2,
        ),
        'title': ParagraphStyle(
            'HRTitle',
            parent=base['Title'],
            fontName=font_name,
            fontSize=14,
            leading=18,
            alignment=TA_CENTER,
            spaceAfter=10,
        ),
        'body': ParagraphStyle(
            'HRBody',
            parent=base['Normal'],
            fontName=font_name,
            fontSize=12,
            leading=16,
            alignment=TA_JUSTIFY,
            firstLineIndent=10 * mm,
            spaceAfter=4,
        ),
        'sign': ParagraphStyle(
            'HRSign',
            parent=base['Normal'],
            fontName=font_name,
            fontSize=12,
            leading=16,
            alignment=TA_JUSTIFY,
            spaceBefore=12,
        ),
    }


def _build_story(full_name: str, position: str, title: str, body_text: str, with_header: bool = True) -> list:
    font_name = _register_font()
    styles = _build_styles(font_name)

    story = []
    if with_header:
        story.extend([
            Paragraph('Генеральному директору', styles['right']),
            Paragraph('ООО «Т Плюс»', styles['right']),
            Spacer(1, 6),
            Paragraph(f'от {full_name}', styles['right']),
            Paragraph(f'должность: {position}', styles['right']),
            Spacer(1, 16),
        ])

    story.extend([
        Paragraph(title, styles['title']),
        Paragraph(body_text, styles['body']),
        Spacer(1, 18),
        Paragraph(
            f"{datetime.now().strftime('%d.%m.%Y')} &nbsp;&nbsp;&nbsp;&nbsp; ________________ &nbsp;&nbsp;&nbsp;&nbsp; {full_name}",
            styles['sign'],
        ),
    ])
    return story


def _build_pdf(file_path: Path, story: list) -> Path:
    doc = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        leftMargin=25 * mm,
        rightMargin=15 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )
    doc.build(story)
    return file_path


def generate_resignation_pdf(full_name: str, position: str, date_value: str) -> Path:
    file_path = _safe_filename('resignation', full_name)
    story = _build_story(full_name, position, 'ЗАЯВЛЕНИЕ', f'Прошу уволить меня по собственному желанию с {date_value}.')
    return _build_pdf(file_path, story)


def generate_vacation_pdf(full_name: str, position: str, start_date: str, end_date: str) -> Path:
    file_path = _safe_filename('vacation', full_name)
    story = _build_story(full_name, position, 'ЗАЯВЛЕНИЕ', f'Прошу предоставить мне ежегодный оплачиваемый отпуск с {start_date} по {end_date}.')
    return _build_pdf(file_path, story)


def generate_dayoff_pdf(full_name: str, position: str, date_value: str) -> Path:
    file_path = _safe_filename('dayoff', full_name)
    story = _build_story(full_name, position, 'ЗАЯВЛЕНИЕ', f'Прошу предоставить мне отгул на {date_value}.')
    return _build_pdf(file_path, story)


def generate_business_trip_pdf(full_name: str, position: str, start_date: str, end_date: str) -> Path:
    file_path = _safe_filename('business_trip', full_name)
    story = _build_story(full_name, position, 'ЗАЯВЛЕНИЕ', f'Прошу направить меня в служебную командировку в период с {start_date} по {end_date}.')
    return _build_pdf(file_path, story)


def generate_employment_certificate_pdf(full_name: str, position: str) -> Path:
    file_path = _safe_filename('employment_certificate', full_name)
    story = _build_story(
        full_name,
        position,
        'СПРАВКА',
        f'Настоящая справка выдана {full_name} в том, что он(а) действительно работает в ООО «Т Плюс» в должности {position}. Справка выдана по месту требования.',
        with_header=False,
    )
    return _build_pdf(file_path, story)


def generate_memo_pdf(full_name: str, position: str, memo_text: str) -> Path:
    file_path = _safe_filename('memo', full_name)
    story = _build_story(full_name, position, 'СЛУЖЕБНАЯ ЗАПИСКА', memo_text)
    return _build_pdf(file_path, story)