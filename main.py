from __future__ import annotations

import asyncio
import contextlib
import logging

from dotenv import load_dotenv

load_dotenv()

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import (
    BOT_TOKEN,
    DB_PATH,
    GENAPI_API_KEY,
    GENAPI_BASE_URL,
    GENAPI_MODEL,
    KNOWLEDGE_PDF_PATH,
    LOG_LEVEL,
)
from db import Database
from handlers import common, menu, onboarding, surveys
from services.ai_service import GenApiPdfQAService
from services.rag_service import LocalPdfKnowledgeBase
from services.survey_service import survey_scheduler_loop


def setup_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format='%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    )


async def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)

    if not BOT_TOKEN:
        raise RuntimeError('BOT_TOKEN is empty. Fill .env before запуск.')

    db = Database(DB_PATH)
    db.init()
    logger.info('Database initialized: %s', DB_PATH)

    knowledge_base = LocalPdfKnowledgeBase(KNOWLEDGE_PDF_PATH)
    knowledge_base.load()
    logger.info(
        'PDF knowledge base loaded: path=%s chunks=%s',
        KNOWLEDGE_PDF_PATH,
        knowledge_base.chunk_count(),
    )

    if not GENAPI_API_KEY:
        logger.warning('GENAPI_API_KEY is empty. AI answers will not work.')
    else:
        masked_key = f'{GENAPI_API_KEY[:12]}...' if len(GENAPI_API_KEY) >= 12 else 'set'
        logger.info('GenAPI key detected: %s', masked_key)

    logger.info('GenAPI model: %s', GENAPI_MODEL)
    logger.info('GenAPI base url: %s', GENAPI_BASE_URL)

    ai_service = GenApiPdfQAService(
        api_key=GENAPI_API_KEY,
        model=GENAPI_MODEL,
        base_url=GENAPI_BASE_URL,
        knowledge_base=knowledge_base,
    )

    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    onboarding.set_db(db)
    surveys.set_dependencies(db, bot)
    menu.set_dependencies(db, bot, ai_service)

    dp.include_router(onboarding.router)
    dp.include_router(surveys.router)
    dp.include_router(menu.router)
    dp.include_router(common.router)

    scheduler_task = asyncio.create_task(survey_scheduler_loop(bot, db))

    logger.info('Bot polling started')
    try:
        await dp.start_polling(bot)
    finally:
        scheduler_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await scheduler_task


if __name__ == '__main__':
    asyncio.run(main())