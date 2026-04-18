from __future__ import annotations

import asyncio
import logging

from db import Database
from handlers.surveys import start_survey_flow

logger = logging.getLogger(__name__)


async def survey_scheduler_loop(bot, db: Database) -> None:
    while True:
        try:
            targets = db.get_due_survey_targets()
            if targets:
                logger.info('Survey scheduler found %s due users', len(targets))

            for item in targets:
                telegram_user_id = item['telegram_user_id']
                stage_day = item['stage_day']

                try:
                    await start_survey_flow(bot, db, telegram_user_id, stage_day, automatic=True)
                    db.save_survey_notification(telegram_user_id, stage_day)
                    logger.info('Survey sent: user_id=%s stage=%s', telegram_user_id, stage_day)
                except Exception:
                    logger.exception('Failed to send survey: user_id=%s stage=%s', telegram_user_id, stage_day)

        except Exception:
            logger.exception('Survey scheduler loop failed')

        await asyncio.sleep(1800)