from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


OUTPUT_DIR = Path('generated_docs')
OUTPUT_DIR.mkdir(exist_ok=True)


HEADERS = [
    'Telegram User ID',
    'ФИО',
    'Username',
    'Телефон',
    'Этап (дни)',
    'Адаптация',
    'Поддержка руководителя',
    'Понятность задач',
    'Что улучшить',
    'Нужен HR',
    'Контакт',
    'Риск',
    'Дата ответа',
]


def _style_header(ws) -> None:
    header_fill = PatternFill(fill_type='solid', fgColor='1F4E78')
    header_font = Font(color='FFFFFF', bold=True)

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)


def _autosize_and_format(ws) -> None:
    for column_cells in ws.columns:
        max_length = 0
        col_letter = get_column_letter(column_cells[0].column)

        for cell in column_cells:
            value = '' if cell.value is None else str(cell.value)
            if len(value) > max_length:
                max_length = len(value)
            cell.alignment = Alignment(vertical='top', wrap_text=True)

        ws.column_dimensions[col_letter].width = min(max_length + 2, 40)

    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions


def _append_rows(ws, rows: list[dict]) -> None:
    ws.append(HEADERS)

    for row in rows:
        ws.append([
            row.get('telegram_user_id'),
            row.get('full_name'),
            row.get('username'),
            row.get('phone'),
            row.get('stage_day'),
            row.get('adaptation_score'),
            row.get('manager_score'),
            row.get('task_clarity_score'),
            row.get('improve_text'),
            'Да' if row.get('wants_hr_contact') else 'Нет',
            row.get('contact_text'),
            'Да' if row.get('risk_flag') else 'Нет',
            row.get('created_at'),
        ])

    _style_header(ws)
    _autosize_and_format(ws)


def export_surveys_to_excel(rows: list[dict]) -> Path:
    wb = Workbook()

    # Лист 1: все ответы
    ws_all = wb.active
    ws_all.title = 'All Responses'
    _append_rows(ws_all, rows)

    # Лист 2: только риски
    ws_risks = wb.create_sheet(title='Risks')
    risk_rows = [row for row in rows if row.get('risk_flag')]
    _append_rows(ws_risks, risk_rows)

    file_path = OUTPUT_DIR / 'survey_export.xlsx'
    wb.save(file_path)
    return file_path