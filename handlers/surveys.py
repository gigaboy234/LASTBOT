from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import FSInputFile, Message

from config import ADMIN_CHAT_ID
from db import Database
from handlers.keyboards import final_menu_keyboard, survey_score_keyboard
from services.survey_export_service import export_surveys_to_excel
from states import UserState
from texts import BTN_SURVEY

router = Router()
logger = logging.getLogger(__name__)

_db: Database | None = None
_bot = None


def set_dependencies(db: Database, bot) -> None:
    global _db, _bot
    _db = db
    _bot = bot


def get_db() -> Database:
    if _db is None:
        raise RuntimeError('Database is not initialized')
    return _db


async def _notify_admin(text: str) -> None:
    if ADMIN_CHAT_ID and _bot is not None:
        await _bot.send_message(chat_id=ADMIN_CHAT_ID, text=text)


async def start_survey_flow(bot, db: Database, telegram_user_id: int, stage_day: int, automatic: bool = False) -> None:
    db.save_temp_data(telegram_user_id, 'survey_stage', str(stage_day))
    db.update_user_state(telegram_user_id, UserState.WAITING_FOR_SURVEY_Q1)

    intro = (
        f'Пора пройти опрос по итогам {stage_day} дней адаптации.\n\n'
        'Оцени по шкале от 1 до 5, где 1 — очень плохо, 5 — отлично.'
        if automatic
        else
        f'Запускаю опрос по этапу {stage_day} дней.\n\n'
        'Оцени по шкале от 1 до 5, где 1 — очень плохо, 5 — отлично.'
    )

    await bot.send_message(chat_id=telegram_user_id, text=intro)
    await bot.send_message(
        chat_id=telegram_user_id,
        text='1/5. Как ты оцениваешь свою адаптацию в компании?',
        reply_markup=survey_score_keyboard(),
    )


@router.message(F.text == BTN_SURVEY)
async def manual_start_survey(message: Message) -> None:
    db = get_db()
    stage = db.get_first_incomplete_survey_stage(message.from_user.id, ignore_due_date=True)
    if stage is None:
        await message.answer('Все опросы уже пройдены.', reply_markup=final_menu_keyboard())
        return

    await start_survey_flow(message.bot, db, message.from_user.id, stage, automatic=False)


@router.message(F.text == '/export_surveys')
async def export_surveys(message: Message) -> None:
    db = get_db()

    if ADMIN_CHAT_ID is None or message.from_user.id != ADMIN_CHAT_ID:
        await message.answer('Эта команда доступна только администратору.')
        return

    rows = db.get_survey_export_rows()
    if not rows:
        await message.answer('Пока нет данных для выгрузки.')
        return

    file_path = export_surveys_to_excel(rows)
    await message.answer_document(FSInputFile(str(file_path)))