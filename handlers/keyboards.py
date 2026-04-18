from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from config import COMMUNITY_LINKS, USEFUL_LINKS
from texts import (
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
    CONTACT_BUTTON_TEXT,
    CONTINUE_BUTTON_TEXT,
)


def contact_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=CONTACT_BUTTON_TEXT, request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def continue_keyboard(callback_data: str = 'continue') -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=CONTINUE_BUTTON_TEXT, callback_data=callback_data)]]
    )


def final_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_ASK_QUESTION)],
            [KeyboardButton(text=BTN_CREATE_DOC)],
            [KeyboardButton(text=BTN_SURVEY)],
            [KeyboardButton(text=BTN_REPORT_OR_ASK)],
            [KeyboardButton(text=BTN_USEFUL_LINKS)],
            [KeyboardButton(text=BTN_REPORT_BUG)],
        ],
        resize_keyboard=True,
    )


def doc_type_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_DOC_RESIGNATION)],
            [KeyboardButton(text=BTN_DOC_VACATION)],
            [KeyboardButton(text=BTN_DOC_DAYOFF)],
            [KeyboardButton(text=BTN_DOC_BUSINESS_TRIP)],
            [KeyboardButton(text=BTN_DOC_EMPLOYMENT_CERT)],
            [KeyboardButton(text=BTN_DOC_MEMO)],
            [KeyboardButton(text=BTN_CANCEL_TO_MENU)],
        ],
        resize_keyboard=True,
    )


def doc_format_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_DOC_FORMAT_DOCX)],
            [KeyboardButton(text=BTN_DOC_FORMAT_PDF)],
            [KeyboardButton(text=BTN_DOC_FORMAT_BOTH)],
            [KeyboardButton(text=BTN_CANCEL_TO_MENU)],
        ],
        resize_keyboard=True,
    )


def survey_score_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text='1'), KeyboardButton(text='2'), KeyboardButton(text='3')],
            [KeyboardButton(text='4'), KeyboardButton(text='5')],
            [KeyboardButton(text=BTN_CANCEL_TO_MENU)],
        ],
        resize_keyboard=True,
    )


def survey_yes_no_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text='Да')],
            [KeyboardButton(text='Нет')],
            [KeyboardButton(text=BTN_CANCEL_TO_MENU)],
        ],
        resize_keyboard=True,
    )


def request_type_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_TELL_SOMETHING)],
            [KeyboardButton(text=BTN_MEETING)],
            [KeyboardButton(text=BTN_HR_QUESTION)],
            [KeyboardButton(text=BTN_CANCEL_TO_MENU)],
        ],
        resize_keyboard=True,
    )


def useful_links_keyboard() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=text, url=url)] for text, url in USEFUL_LINKS.items()]
    rows.append([InlineKeyboardButton(text=BACK_TO_MENU_TEXT, callback_data='back_to_menu')])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def communities_keyboard() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=item.text, url=item.url)] for item in COMMUNITY_LINKS]
    rows.append([InlineKeyboardButton(text=CONTINUE_BUTTON_TEXT, callback_data='continue_after_communities')])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_to_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BACK_TO_MENU_TEXT)],
            [KeyboardButton(text=BTN_MAIN_MENU)],
        ],
        resize_keyboard=True,
    )


def hr_escalation_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_YES_SEND)],
            [KeyboardButton(text=BTN_NO_BACK)],
        ],
        resize_keyboard=True,
    )