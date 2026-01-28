"""Inline keyboards for the bot."""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from llm.prompts import ROLE_DESCRIPTIONS


def get_roles_keyboard() -> InlineKeyboardMarkup:
    """Create inline keyboard for role selection."""
    buttons = []
    for role, description in ROLE_DESCRIPTIONS.items():
        buttons.append([
            InlineKeyboardButton(
                text=f"{description}",
                callback_data=f"role:{role}"
            )
        ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_confirm_clear_keyboard() -> InlineKeyboardMarkup:
    """Create confirmation keyboard for clearing context."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Да, очистить", callback_data="clear:confirm"),
            InlineKeyboardButton(text="Отмена", callback_data="clear:cancel")
        ]
    ])


def get_temperature_keyboard() -> InlineKeyboardMarkup:
    """Create keyboard for common temperature values (YandexGPT: 0-1)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="0.1 (точный)", callback_data="temp:0.1"),
            InlineKeyboardButton(text="0.3 (сдержанный)", callback_data="temp:0.3"),
        ],
        [
            InlineKeyboardButton(text="0.6 (баланс)", callback_data="temp:0.6"),
            InlineKeyboardButton(text="1.0 (креатив)", callback_data="temp:1.0"),
        ]
    ])
