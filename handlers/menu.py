from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import FSInputFile, Message

from config import ADMIN_CHAT_ID
from db import Database
from handlers.keyboards import (
    back_to_menu_keyboard,
    doc_format_keyboard,
    doc_type_keyboard,
    final_menu_keyboard,
    hr_escalation_keyboard,
    request_type_keyboard,
    survey_score_keyboard,
    survey_yes_no_keyboard,
    useful_links_keyboard,
)
from handlers.surveys import start_survey_flow
from knowledge_base import CATEGORY_LABELS, classify_question, find_best_entry, should_escalate
from services.docx_service import (
    generate_business_trip_docx,
    generate_dayoff_docx,
    generate_employment_certificate_docx,
    generate_memo_docx,
    generate_resignation_docx,
    generate_vacation_docx,
)
from services.pdf_docs_service import (
    generate_business_trip_pdf,
    generate_dayoff_pdf,
    generate_employment_certificate_pdf,
    generate_memo_pdf,
    generate_resignation_pdf,
    generate_vacation_pdf,
)
from states import UserState
from texts import (
    ASK_QUESTION_TEXT,
    BACK_TO_MENU_TEXT,
    BTN_ASK_QUESTION,
    BTN_CANCEL_TO_MENU,
    BTN_CREATE_DOC,
    BTN_DOC_BUSINESS_TRIP,
    BTN_DOC_DAYOFF,
    BTN_DOC_EMPLOYMENT_CERT,
    BTN_DOC_FORMAT_BOTH,
    BTN_DOC_FORMAT_DOCX,
    BTN_DOC_FORMAT_PDF,
    BTN_DOC_MEMO,
    BTN_DOC_RESIGNATION,
    BTN_DOC_VACATION,
    BTN_HR_QUESTION,
    BTN_MAIN_MENU,
    BTN_MEETING,
    BTN_NO_BACK,
    BTN_REPORT_BUG,
    BTN_REPORT_OR_ASK,
    BTN_SURVEY,
    BTN_TELL_SOMETHING,
    BTN_USEFUL_LINKS,
    BTN_YES_SEND,
    CLARIFY_PROMPT_PREFIX,
    ERROR_PROMPT,
    ERROR_SAVED_TEXT,
    FINAL_MENU_TEXT,
    HR_ESCALATION_DONE_TEXT,
    HR_ESCALATION_TEXT,
    KB_ANSWER_FOOTER,
    REQUEST_SAVED_TEXT,
    REQUEST_TEXT_PROMPT,
    REQUEST_TYPE_PROMPT,
    UNKNOWN_QUESTION_TEXT,
    USEFUL_LINKS_TEXT,
)

router = Router()
logger = logging.getLogger(__name__)

_db: Database | None = None
_bot = None
_ai_service = None


def set_dependencies(db: Database, bot, ai_service=None) -> None:
    global _db, _bot, _ai_service
    _db = db
    _bot = bot
    _ai_service = ai_service


def get_db() -> Database:
    if _db is None:
        raise RuntimeError('Database is not initialized')
    return _db


async def _notify_admin(text: str) -> None:
    if ADMIN_CHAT_ID and _bot is not None:
        await _bot.send_message(chat_id=ADMIN_CHAT_ID, text=text)


async def _send_generated_files(message: Message, format_type: str, docx_path, pdf_path) -> None:
    if format_type == 'docx':
        await message.answer_document(FSInputFile(str(docx_path)))
    elif format_type == 'pdf':
        await message.answer_document(FSInputFile(str(pdf_path)))
    else:
        await message.answer_document(FSInputFile(str(docx_path)))
        await message.answer_document(FSInputFile(str(pdf_path)))


def _parse_score(text: str | None) -> int | None:
    if text in {'1', '2', '3', '4', '5'}:
        return int(text)
    return None


@router.message(F.text == BTN_CREATE_DOC)
async def start_doc_creation(message: Message) -> None:
    db = get_db()
    db.update_user_state(message.from_user.id, UserState.WAITING_FOR_DOC_TYPE)
    await message.answer('Выбери, какой документ нужно создать.', reply_markup=doc_type_keyboard())


@router.message(F.text == BTN_SURVEY)
async def start_survey_from_menu(message: Message) -> None:
    db = get_db()
    stage = db.get_first_incomplete_survey_stage(message.from_user.id, ignore_due_date=True)

    if stage is None:
        await message.answer('Все опросы уже пройдены.', reply_markup=final_menu_keyboard())
        return

    await start_survey_flow(message.bot, db, message.from_user.id, stage, automatic=False)


@router.message(F.text == BTN_ASK_QUESTION)
async def ask_question_entry(message: Message) -> None:
    db = get_db()
    db.update_user_state(message.from_user.id, UserState.WAITING_FOR_KB_QUESTION)
    await message.answer(ASK_QUESTION_TEXT, reply_markup=back_to_menu_keyboard())


@router.message(F.text == BTN_REPORT_OR_ASK)
async def report_or_ask(message: Message) -> None:
    db = get_db()
    db.update_user_state(message.from_user.id, UserState.ASK_REQUEST_TYPE)
    await message.answer(REQUEST_TYPE_PROMPT, reply_markup=request_type_keyboard())


@router.message(F.text.in_({BTN_TELL_SOMETHING, BTN_MEETING, BTN_HR_QUESTION}))
async def choose_request_type(message: Message) -> None:
    db = get_db()
    mapping = {
        BTN_TELL_SOMETHING: 'рассказать',
        BTN_MEETING: 'встреча',
        BTN_HR_QUESTION: 'HR',
    }
    request_type = mapping[message.text]
    db.update_user_state(message.from_user.id, UserState.WAITING_FOR_REQUEST_TEXT, request_type=request_type)
    await message.answer(REQUEST_TEXT_PROMPT)


@router.message(F.text.in_({BTN_CANCEL_TO_MENU, BACK_TO_MENU_TEXT, BTN_MAIN_MENU, BTN_NO_BACK}))
async def cancel_to_menu(message: Message) -> None:
    db = get_db()
    db.clear_temp_request_type(message.from_user.id)
    db.clear_temp_kb_question(message.from_user.id)
    db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
    await message.answer(FINAL_MENU_TEXT, reply_markup=final_menu_keyboard())


@router.message(F.text == BTN_USEFUL_LINKS)
async def useful_links(message: Message) -> None:
    db = get_db()
    db.update_user_state(message.from_user.id, UserState.USEFUL_LINKS)
    await message.answer(USEFUL_LINKS_TEXT, reply_markup=useful_links_keyboard())


@router.message(F.text == BTN_REPORT_BUG)
async def report_bug(message: Message) -> None:
    db = get_db()
    db.update_user_state(message.from_user.id, UserState.WAITING_FOR_ERROR_TEXT)
    await message.answer(ERROR_PROMPT)


@router.message()
async def catch_text_flows(message: Message) -> None:
    db = get_db()
    state = db.get_user_state(message.from_user.id)

    logger.info('Incoming message: user_id=%s state=%s text=%s', message.from_user.id, state, message.text)

    if state == UserState.WAITING_FOR_SURVEY_Q1:
        score = _parse_score(message.text)
        if score is None:
            await message.answer('Выбери оценку от 1 до 5.', reply_markup=survey_score_keyboard())
            return

        db.save_temp_data(message.from_user.id, 'survey_q1', str(score))
        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_SURVEY_Q2)
        await message.answer('2/5. Как ты оцениваешь поддержку со стороны руководителя?', reply_markup=survey_score_keyboard())
        return

    if state == UserState.WAITING_FOR_SURVEY_Q2:
        score = _parse_score(message.text)
        if score is None:
            await message.answer('Выбери оценку от 1 до 5.', reply_markup=survey_score_keyboard())
            return

        db.save_temp_data(message.from_user.id, 'survey_q2', str(score))
        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_SURVEY_Q3)
        await message.answer('3/5. Насколько тебе понятны задачи и ожидания по работе?', reply_markup=survey_score_keyboard())
        return

    if state == UserState.WAITING_FOR_SURVEY_Q3:
        score = _parse_score(message.text)
        if score is None:
            await message.answer('Выбери оценку от 1 до 5.', reply_markup=survey_score_keyboard())
            return

        db.save_temp_data(message.from_user.id, 'survey_q3', str(score))
        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_SURVEY_Q4)
        await message.answer(
            '4/5. Что бы ты хотел(а) улучшить в компании или в процессе адаптации?',
            reply_markup=back_to_menu_keyboard(),
        )
        return

    if state == UserState.WAITING_FOR_SURVEY_Q4:
        db.save_temp_data(message.from_user.id, 'survey_q4', message.text or '')
        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_SURVEY_Q5)
        await message.answer('5/5. Хочешь, чтобы с тобой связался HR?', reply_markup=survey_yes_no_keyboard())
        return

    if state == UserState.WAITING_FOR_SURVEY_Q5:
        text = (message.text or '').strip().lower()
        if text not in {'да', 'нет'}:
            await message.answer('Выбери: Да или Нет.', reply_markup=survey_yes_no_keyboard())
            return

        db.save_temp_data(message.from_user.id, 'survey_q5', text)

        if text == 'да':
            db.update_user_state(message.from_user.id, UserState.WAITING_FOR_SURVEY_CONTACT)
            await message.answer(
                'Оставь почту, Telegram или другой контакт для связи с HR.',
                reply_markup=back_to_menu_keyboard(),
            )
            return

        stage_day = int(db.get_temp_data(message.from_user.id, 'survey_stage') or '30')
        q1 = int(db.get_temp_data(message.from_user.id, 'survey_q1') or '0')
        q2 = int(db.get_temp_data(message.from_user.id, 'survey_q2') or '0')
        q3 = int(db.get_temp_data(message.from_user.id, 'survey_q3') or '0')
        q4 = db.get_temp_data(message.from_user.id, 'survey_q4') or ''
        wants_hr_contact = False
        risk_flag = any(score <= 2 for score in (q1, q2, q3))

        db.save_survey_response(
            telegram_user_id=message.from_user.id,
            stage_day=stage_day,
            adaptation_score=q1,
            manager_score=q2,
            task_clarity_score=q3,
            improve_text=q4,
            wants_hr_contact=wants_hr_contact,
            contact_text=None,
            risk_flag=risk_flag,
        )

        if risk_flag:
            await _notify_admin(
                f'⚠️ Тревожный сигнал по опросу\n'
                f'User ID: {message.from_user.id}\n'
                f'Имя: {message.from_user.full_name}\n'
                f'Этап: {stage_day} дней\n'
                f'Адаптация: {q1}\n'
                f'Руководитель: {q2}\n'
                f'Понятность задач: {q3}\n'
                f'Что улучшить: {q4}\n'
                f'Нужен HR: Нет\n'
                f'Контакт: -'
            )

        db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
        await message.answer('Спасибо, опрос сохранён.', reply_markup=final_menu_keyboard())
        return

    if state == UserState.WAITING_FOR_SURVEY_CONTACT:
        stage_day = int(db.get_temp_data(message.from_user.id, 'survey_stage') or '30')
        q1 = int(db.get_temp_data(message.from_user.id, 'survey_q1') or '0')
        q2 = int(db.get_temp_data(message.from_user.id, 'survey_q2') or '0')
        q3 = int(db.get_temp_data(message.from_user.id, 'survey_q3') or '0')
        q4 = db.get_temp_data(message.from_user.id, 'survey_q4') or ''
        contact_text = message.text or ''
        wants_hr_contact = True
        risk_flag = True

        db.save_survey_response(
            telegram_user_id=message.from_user.id,
            stage_day=stage_day,
            adaptation_score=q1,
            manager_score=q2,
            task_clarity_score=q3,
            improve_text=q4,
            wants_hr_contact=wants_hr_contact,
            contact_text=contact_text,
            risk_flag=risk_flag,
        )

        await _notify_admin(
            f'⚠️ Тревожный сигнал по опросу\n'
            f'User ID: {message.from_user.id}\n'
            f'Имя: {message.from_user.full_name}\n'
            f'Этап: {stage_day} дней\n'
            f'Адаптация: {q1}\n'
            f'Руководитель: {q2}\n'
            f'Понятность задач: {q3}\n'
            f'Что улучшить: {q4}\n'
            f'Нужен HR: Да\n'
            f'Контакт: {contact_text}'
        )

        db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
        await message.answer('Спасибо, опрос сохранён.', reply_markup=final_menu_keyboard())
        return

    if state == UserState.WAITING_FOR_DOC_TYPE:
        text = (message.text or '').strip()

        valid_doc_types = {
            BTN_DOC_RESIGNATION,
            BTN_DOC_VACATION,
            BTN_DOC_DAYOFF,
            BTN_DOC_BUSINESS_TRIP,
            BTN_DOC_EMPLOYMENT_CERT,
            BTN_DOC_MEMO,
        }

        if text not in valid_doc_types:
            await message.answer('Выбери тип документа кнопкой ниже.', reply_markup=doc_type_keyboard())
            return

        mapping = {
            BTN_DOC_RESIGNATION: 'resignation',
            BTN_DOC_VACATION: 'vacation',
            BTN_DOC_DAYOFF: 'dayoff',
            BTN_DOC_BUSINESS_TRIP: 'business_trip',
            BTN_DOC_EMPLOYMENT_CERT: 'employment_certificate',
            BTN_DOC_MEMO: 'memo',
        }
        db.save_temp_data(message.from_user.id, 'doc_type', mapping[text])

        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_DOC_FORMAT)
        await message.answer('Выбери формат документа.', reply_markup=doc_format_keyboard())
        return

    if state == UserState.WAITING_FOR_DOC_FORMAT:
        text = (message.text or '').strip()

        if text not in {BTN_DOC_FORMAT_DOCX, BTN_DOC_FORMAT_PDF, BTN_DOC_FORMAT_BOTH}:
            await message.answer('Выбери формат кнопкой ниже.', reply_markup=doc_format_keyboard())
            return

        mapping = {
            BTN_DOC_FORMAT_DOCX: 'docx',
            BTN_DOC_FORMAT_PDF: 'pdf',
            BTN_DOC_FORMAT_BOTH: 'both',
        }
        db.save_temp_data(message.from_user.id, 'doc_format', mapping[text])
        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_NAME)
        await message.answer('Введи ФИО полностью')
        return

    if state == UserState.WAITING_FOR_NAME:
        db.save_temp_data(message.from_user.id, 'name', message.text or '')
        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_POSITION)
        await message.answer('Введи должность')
        return

    if state == UserState.WAITING_FOR_POSITION:
        db.save_temp_data(message.from_user.id, 'position', message.text or '')

        doc_type = db.get_temp_data(message.from_user.id, 'doc_type')

        if doc_type in {'vacation', 'business_trip'}:
            db.update_user_state(message.from_user.id, UserState.WAITING_FOR_START_DATE)
            await message.answer('Введи дату начала (например 01.05.2026)')
            return

        if doc_type == 'employment_certificate':
            name = db.get_temp_data(message.from_user.id, 'name')
            position = db.get_temp_data(message.from_user.id, 'position')
            format_type = db.get_temp_data(message.from_user.id, 'doc_format') or 'both'

            docx_path = generate_employment_certificate_docx(name, position)
            pdf_path = generate_employment_certificate_pdf(name, position)

            await _send_generated_files(message, format_type, docx_path, pdf_path)

            db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
            await message.answer(FINAL_MENU_TEXT, reply_markup=final_menu_keyboard())
            return

        if doc_type == 'memo':
            db.update_user_state(message.from_user.id, UserState.WAITING_FOR_MEMO_TEXT)
            await message.answer('Введи текст служебной записки')
            return

        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_DATE)
        if doc_type == 'resignation':
            await message.answer('Введи дату увольнения (например 30.04.2026)')
        else:
            await message.answer('Введи дату отгула (например 30.04.2026)')
        return

    if state == UserState.WAITING_FOR_START_DATE:
        db.save_temp_data(message.from_user.id, 'start_date', message.text or '')
        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_END_DATE)

        doc_type = db.get_temp_data(message.from_user.id, 'doc_type')
        if doc_type == 'vacation':
            await message.answer('Введи дату окончания отпуска (например 14.05.2026)')
        else:
            await message.answer('Введи дату окончания командировки (например 14.05.2026)')
        return

    if state == UserState.WAITING_FOR_END_DATE:
        name = db.get_temp_data(message.from_user.id, 'name')
        position = db.get_temp_data(message.from_user.id, 'position')
        start_date = db.get_temp_data(message.from_user.id, 'start_date')
        end_date = message.text or ''
        format_type = db.get_temp_data(message.from_user.id, 'doc_format') or 'both'
        doc_type = db.get_temp_data(message.from_user.id, 'doc_type')

        if doc_type == 'vacation':
            docx_path = generate_vacation_docx(name, position, start_date, end_date)
            pdf_path = generate_vacation_pdf(name, position, start_date, end_date)
        else:
            docx_path = generate_business_trip_docx(name, position, start_date, end_date)
            pdf_path = generate_business_trip_pdf(name, position, start_date, end_date)

        await _send_generated_files(message, format_type, docx_path, pdf_path)

        db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
        await message.answer(FINAL_MENU_TEXT, reply_markup=final_menu_keyboard())
        return

    if state == UserState.WAITING_FOR_MEMO_TEXT:
        name = db.get_temp_data(message.from_user.id, 'name')
        position = db.get_temp_data(message.from_user.id, 'position')
        format_type = db.get_temp_data(message.from_user.id, 'doc_format') or 'both'
        memo_text = message.text or ''

        docx_path = generate_memo_docx(name, position, memo_text)
        pdf_path = generate_memo_pdf(name, position, memo_text)

        await _send_generated_files(message, format_type, docx_path, pdf_path)

        db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
        await message.answer(FINAL_MENU_TEXT, reply_markup=final_menu_keyboard())
        return

    if state == UserState.WAITING_FOR_DATE:
        name = db.get_temp_data(message.from_user.id, 'name')
        position = db.get_temp_data(message.from_user.id, 'position')
        doc_type = db.get_temp_data(message.from_user.id, 'doc_type')
        format_type = db.get_temp_data(message.from_user.id, 'doc_format') or 'both'
        date_value = message.text or ''

        if doc_type == 'resignation':
            docx_path = generate_resignation_docx(name, position, date_value)
            pdf_path = generate_resignation_pdf(name, position, date_value)
        else:
            docx_path = generate_dayoff_docx(name, position, date_value)
            pdf_path = generate_dayoff_pdf(name, position, date_value)

        await _send_generated_files(message, format_type, docx_path, pdf_path)

        db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
        await message.answer(FINAL_MENU_TEXT, reply_markup=final_menu_keyboard())
        return

    if state == UserState.WAITING_FOR_KB_QUESTION:
        question = (message.text or '').strip()
        if not question:
            await message.answer('Напиши вопрос текстом одним сообщением.')
            return

        if _ai_service is not None:
            try:
                ai_result = await _ai_service.answer_question(question)
            except Exception:
                logger.exception('AI service failed')
                ai_result = None

            if ai_result:
                ai_answer, chunks = ai_result
                pages = sorted({chunk.page for chunk in chunks})
                pages_text = ', '.join(str(page) for page in pages)

                await message.answer(
                    f'{ai_answer}\n\n<i>Источник: стр. {pages_text}</i>',
                    reply_markup=back_to_menu_keyboard(),
                )
                return

        entry = find_best_entry(question)
        category = classify_question(question)

        if not entry:
            db.save_employee_question(message.from_user.id, question, category, None, 'unknown')
            await message.answer(
                'AI-ответ по PDF не сработал, а в старой базе знаний точного ответа тоже нет.\n\nПроверь терминал: там должна быть причина ошибки.',
                reply_markup=back_to_menu_keyboard(),
            )
            return

        if entry.clarify:
            db.save_temp_kb_question(message.from_user.id, question)
            db.update_user_state(message.from_user.id, UserState.WAITING_FOR_KB_CLARIFICATION)
            db.save_employee_question(message.from_user.id, question, entry.category, None, 'clarification_requested')
            await message.answer(f'{CLARIFY_PROMPT_PREFIX}{entry.clarify}', reply_markup=back_to_menu_keyboard())
            return

        if should_escalate(question, entry):
            db.save_temp_kb_question(message.from_user.id, question)
            db.update_user_state(message.from_user.id, UserState.WAITING_FOR_HR_ESCALATION_CONFIRM)
            db.save_employee_question(message.from_user.id, question, entry.category, entry.answer, 'escalation_offered')
            await message.answer(HR_ESCALATION_TEXT, reply_markup=hr_escalation_keyboard())
            return

        answer = (
            'AI по PDF сейчас не отработал, поэтому показываю ответ из старой базы знаний.\n\n'
            f'Категория: {CATEGORY_LABELS.get(entry.category, entry.category)}\n\n'
            f'{entry.answer}{KB_ANSWER_FOOTER}'
        )
        db.save_employee_question(message.from_user.id, question, entry.category, entry.answer, 'answered_fallback')
        await message.answer(answer, reply_markup=back_to_menu_keyboard())
        return

    if state == UserState.WAITING_FOR_KB_CLARIFICATION:
        original_question = db.get_temp_kb_question(message.from_user.id) or ''
        clarification = (message.text or '').strip()
        full_question = f'{original_question}. Уточнение: {clarification}'.strip()
        entry = find_best_entry(full_question)
        category = classify_question(full_question)

        if not entry:
            db.save_employee_question(message.from_user.id, full_question, category, None, 'unknown_after_clarification')
            db.update_user_state(message.from_user.id, UserState.WAITING_FOR_HR_ESCALATION_CONFIRM)
            db.save_temp_kb_question(message.from_user.id, full_question)
            await message.answer(
                'Спасибо, теперь вопрос понятнее. Но для точного ответа лучше подключить HR или администратора процесса.',
                reply_markup=hr_escalation_keyboard(),
            )
            return

        if should_escalate(full_question, entry):
            db.save_temp_kb_question(message.from_user.id, full_question)
            db.update_user_state(message.from_user.id, UserState.WAITING_FOR_HR_ESCALATION_CONFIRM)
            db.save_employee_question(
                message.from_user.id,
                full_question,
                entry.category,
                entry.answer,
                'escalation_offered_after_clarification',
            )
            await message.answer(HR_ESCALATION_TEXT, reply_markup=hr_escalation_keyboard())
            return

        db.clear_temp_kb_question(message.from_user.id)
        db.update_user_state(message.from_user.id, UserState.WAITING_FOR_KB_QUESTION)
        answer = f'Категория: {CATEGORY_LABELS.get(entry.category, entry.category)}\n\n{entry.answer}{KB_ANSWER_FOOTER}'
        db.save_employee_question(message.from_user.id, full_question, entry.category, entry.answer, 'answered_after_clarification')
        await message.answer(answer, reply_markup=back_to_menu_keyboard())
        return

    if state == UserState.WAITING_FOR_HR_ESCALATION_CONFIRM:
        if message.text == BTN_YES_SEND:
            question = db.get_temp_kb_question(message.from_user.id) or 'Без текста'
            db.save_request(message.from_user.id, 'HR_ESCALATION', question)
            db.save_employee_question(message.from_user.id, question, 'hr', 'Передано в HR', 'escalated_to_hr')
            await _notify_admin(
                f'Эскалация в HR\n'
                f'User ID: {message.from_user.id}\n'
                f'Username: @{message.from_user.username if message.from_user.username else "-"}\n'
                f'Имя: {message.from_user.full_name}\n\n'
                f'Вопрос:\n{question}'
            )
            db.clear_temp_kb_question(message.from_user.id)
            db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
            await message.answer(HR_ESCALATION_DONE_TEXT, reply_markup=final_menu_keyboard())
            return

        if message.text == BTN_NO_BACK:
            db.clear_temp_kb_question(message.from_user.id)
            db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
            await message.answer('Хорошо, возвращаю в меню.', reply_markup=final_menu_keyboard())
            return

        await message.answer('Пожалуйста, выбери один из вариантов кнопками ниже.', reply_markup=hr_escalation_keyboard())
        return

    if state == UserState.WAITING_FOR_REQUEST_TEXT:
        request_type = db.get_current_request_type(message.from_user.id) or 'прочее'
        db.save_request(message.from_user.id, request_type, message.text or '')
        db.clear_temp_request_type(message.from_user.id)
        db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
        await _notify_admin(
            f'Новое обращение\nТип: {request_type}\nUser ID: {message.from_user.id}\n'
            f'Username: @{message.from_user.username if message.from_user.username else "-"}\n\n{message.text}'
        )
        await message.answer(REQUEST_SAVED_TEXT, reply_markup=final_menu_keyboard())
        return

    if state == UserState.WAITING_FOR_ERROR_TEXT:
        db.save_error(message.from_user.id, message.text or '')
        db.update_user_state(message.from_user.id, UserState.FINAL_MENU)
        await _notify_admin(
            f'Новое сообщение об ошибке\nUser ID: {message.from_user.id}\n'
            f'Username: @{message.from_user.username if message.from_user.username else "-"}\n\n{message.text}'
        )
        await message.answer(ERROR_SAVED_TEXT, reply_markup=final_menu_keyboard())
        return

    await message.answer('Не совсем понял сообщение.', reply_markup=final_menu_keyboard())