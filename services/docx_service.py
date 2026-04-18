from __future__ import annotations

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt


OUTPUT_DIR = Path('generated_docs')
OUTPUT_DIR.mkdir(exist_ok=True)


def _safe_filename(prefix: str, full_name: str) -> Path:
    safe_name = '_'.join((full_name or 'document').strip().split())
    return OUTPUT_DIR / f'{prefix}_{safe_name}.docx'


def _apply_base_style(doc: Document) -> None:
    style = doc.styles['Normal']
    style.font.name = 'Times New Roman'
    style.font.size = Pt(12)

    for section in doc.sections:
        section.top_margin = Pt(56)
        section.bottom_margin = Pt(56)
        section.left_margin = Pt(85)
        section.right_margin = Pt(42)


def _add_header_block(doc: Document, full_name: str, position: str) -> None:
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.add_run('Генеральному директору\n')
    p1.add_run('ООО «Т Плюс»')

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p2.add_run(f'от {full_name}\n')
    p2.add_run(f'должность: {position}')

    doc.add_paragraph('')


def _add_title(doc: Document, title: str = 'ЗАЯВЛЕНИЕ') -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(title)
    run.bold = True
    run.font.name = 'Times New Roman'
    run.font.size = Pt(14)


def _add_body_paragraph(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Pt(28)
    p.add_run(text)


def _add_signature_block(doc: Document, full_name: str) -> None:
    doc.add_paragraph('')
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.add_run(f'{datetime.now().strftime("%d.%m.%Y")}    ________________    {full_name}')


def generate_resignation_docx(full_name: str, position: str, date_value: str) -> Path:
    doc = Document()
    _apply_base_style(doc)
    _add_header_block(doc, full_name, position)
    _add_title(doc)
    _add_body_paragraph(doc, f'Прошу уволить меня по собственному желанию с {date_value}.')
    _add_signature_block(doc, full_name)

    file_path = _safe_filename('resignation', full_name)
    doc.save(file_path)
    return file_path


def generate_vacation_docx(full_name: str, position: str, start_date: str, end_date: str) -> Path:
    doc = Document()
    _apply_base_style(doc)
    _add_header_block(doc, full_name, position)
    _add_title(doc)
    _add_body_paragraph(doc, f'Прошу предоставить мне ежегодный оплачиваемый отпуск с {start_date} по {end_date}.')
    _add_signature_block(doc, full_name)

    file_path = _safe_filename('vacation', full_name)
    doc.save(file_path)
    return file_path


def generate_dayoff_docx(full_name: str, position: str, date_value: str) -> Path:
    doc = Document()
    _apply_base_style(doc)
    _add_header_block(doc, full_name, position)
    _add_title(doc)
    _add_body_paragraph(doc, f'Прошу предоставить мне отгул на {date_value}.')
    _add_signature_block(doc, full_name)

    file_path = _safe_filename('dayoff', full_name)
    doc.save(file_path)
    return file_path


def generate_business_trip_docx(full_name: str, position: str, start_date: str, end_date: str) -> Path:
    doc = Document()
    _apply_base_style(doc)
    _add_header_block(doc, full_name, position)
    _add_title(doc)
    _add_body_paragraph(doc, f'Прошу направить меня в служебную командировку в период с {start_date} по {end_date}.')
    _add_signature_block(doc, full_name)

    file_path = _safe_filename('business_trip', full_name)
    doc.save(file_path)
    return file_path


def generate_employment_certificate_docx(full_name: str, position: str) -> Path:
    doc = Document()
    _apply_base_style(doc)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('СПРАВКА')
    run.bold = True
    run.font.name = 'Times New Roman'
    run.font.size = Pt(14)

    _add_body_paragraph(
        doc,
        f'Настоящая справка выдана {full_name} в том, что он(а) действительно работает в ООО «Т Плюс» в должности {position}.'
    )
    _add_body_paragraph(doc, 'Справка выдана по месту требования.')

    _add_signature_block(doc, full_name)

    file_path = _safe_filename('employment_certificate', full_name)
    doc.save(file_path)
    return file_path


def generate_memo_docx(full_name: str, position: str, memo_text: str) -> Path:
    doc = Document()
    _apply_base_style(doc)
    _add_header_block(doc, full_name, position)
    _add_title(doc, 'СЛУЖЕБНАЯ ЗАПИСКА')
    _add_body_paragraph(doc, memo_text)
    _add_signature_block(doc, full_name)

    file_path = _safe_filename('memo', full_name)
    doc.save(file_path)
    return file_path