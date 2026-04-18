from __future__ import annotations

from enum import StrEnum


class UserState(StrEnum):
    NEW = 'new'
    WAITING_FOR_CONTACT = 'waiting_for_contact'
    AFTER_CONTACT = 'after_contact'
    WHO_WE_ARE = 'who_we_are'
    PRESENTATION_BLOCK_1 = 'presentation_block_1'
    PRESENTATION_BLOCK_2 = 'presentation_block_2'
    PRESENTATION_BLOCK_3 = 'presentation_block_3'
    PRESENTATION_BLOCK_4 = 'presentation_block_4'
    PRESENTATION_BLOCK_5 = 'presentation_block_5'
    PRESENTATION_BLOCK_6 = 'presentation_block_6'
    COMMUNITIES = 'communities'
    FINAL_MENU = 'final_menu'
    ASK_REQUEST_TYPE = 'ask_request_type'
    WAITING_FOR_REQUEST_TEXT = 'waiting_for_request_text'
    USEFUL_LINKS = 'useful_links'
    WAITING_FOR_ERROR_TEXT = 'waiting_for_error_text'
    WAITING_FOR_KB_QUESTION = 'waiting_for_kb_question'
    WAITING_FOR_KB_CLARIFICATION = 'waiting_for_kb_clarification'
    WAITING_FOR_HR_ESCALATION_CONFIRM = 'waiting_for_hr_escalation_confirm'

    CREATE_DOC = 'create_doc'
    WAITING_FOR_DOC_TYPE = 'waiting_for_doc_type'
    WAITING_FOR_DOC_FORMAT = 'waiting_for_doc_format'
    WAITING_FOR_NAME = 'waiting_for_name'
    WAITING_FOR_POSITION = 'waiting_for_position'
    WAITING_FOR_DATE = 'waiting_for_date'
    WAITING_FOR_START_DATE = 'waiting_for_start_date'
    WAITING_FOR_END_DATE = 'waiting_for_end_date'
    WAITING_FOR_MEMO_TEXT = 'waiting_for_memo_text'

    WAITING_FOR_SURVEY_Q1 = 'waiting_for_survey_q1'
    WAITING_FOR_SURVEY_Q2 = 'waiting_for_survey_q2'
    WAITING_FOR_SURVEY_Q3 = 'waiting_for_survey_q3'
    WAITING_FOR_SURVEY_Q4 = 'waiting_for_survey_q4'
    WAITING_FOR_SURVEY_Q5 = 'waiting_for_survey_q5'
    WAITING_FOR_SURVEY_CONTACT = 'waiting_for_survey_contact'


PRESENTATION_STATE_ORDER = [
    UserState.PRESENTATION_BLOCK_1,
    UserState.PRESENTATION_BLOCK_2,
    UserState.PRESENTATION_BLOCK_3,
    UserState.PRESENTATION_BLOCK_4,
    UserState.PRESENTATION_BLOCK_5,
    UserState.PRESENTATION_BLOCK_6,
]