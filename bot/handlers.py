"""Command and message handlers for the bot."""

import logging
from io import BytesIO

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.filters import Command, CommandStart
from aiogram.enums import ChatAction

from llm import LLMClient, ContextManager, ROLES
from llm.prompts import get_role_description, list_roles
from .keyboards import get_roles_keyboard, get_confirm_clear_keyboard, get_temperature_keyboard

logger = logging.getLogger(__name__)

router = Router()

# These will be injected from main.py
llm_client: LLMClient = None
context_manager: ContextManager = None


def setup_dependencies(llm: LLMClient, ctx_manager: ContextManager) -> None:
    """Inject dependencies into handlers module."""
    global llm_client, context_manager
    llm_client = llm
    context_manager = ctx_manager


# === Command Handlers ===

@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Handle /start command."""
    user = message.from_user
    context = await context_manager.get_context(user.id)

    welcome_text = (
        f"Привет, {user.first_name}! Я ContextAI Bot — AI-ассистент с памятью.\n\n"
        f"Я запоминаю наш разговор и могу менять роли.\n"
        f"Напиши /help для списка команд.\n\n"
        f"Текущая роль: {get_role_description(context.role)}"
    )
    await message.answer(welcome_text)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    """Handle /help command."""
    help_text = (
        "Список команд:\n\n"
        "/start — Приветствие и инструкция\n"
        "/help — Список команд\n"
        "/role [роль] — Сменить роль\n"
        "/roles — Показать доступные роли\n"
        "/clear — Очистить историю диалога\n"
        "/temp [0.0-1.0] — Установить температуру\n"
        "/stats — Статистика диалога\n"
        "/export — Экспортировать диалог в файл\n\n"
        "Просто напишите мне сообщение, и я отвечу!"
    )
    await message.answer(help_text)


@router.message(Command("roles"))
async def cmd_roles(message: Message) -> None:
    """Handle /roles command - show available roles."""
    text = f"Доступные роли:\n\n{list_roles()}\n\nИспользуйте /role [название] для смены роли."
    await message.answer(text, reply_markup=get_roles_keyboard())


@router.message(Command("role"))
async def cmd_role(message: Message) -> None:
    """Handle /role command - change bot role."""
    user_id = message.from_user.id
    args = message.text.split(maxsplit=1)

    if len(args) < 2:
        await message.answer(
            "Укажите роль после команды.\n"
            f"Доступные роли:\n{list_roles()}",
            reply_markup=get_roles_keyboard()
        )
        return

    role = args[1].lower().strip()

    if role not in ROLES:
        await message.answer(
            f"Роль '{role}' не найдена.\n"
            f"Доступные роли:\n{list_roles()}",
            reply_markup=get_roles_keyboard()
        )
        return

    await context_manager.set_role(user_id, role)
    await message.answer(f"Роль изменена на: {get_role_description(role)}")


@router.message(Command("clear"))
async def cmd_clear(message: Message) -> None:
    """Handle /clear command - clear conversation history."""
    await message.answer(
        "Вы уверены, что хотите очистить историю диалога?",
        reply_markup=get_confirm_clear_keyboard()
    )


@router.message(Command("temp"))
async def cmd_temp(message: Message) -> None:
    """Handle /temp command - set temperature."""
    user_id = message.from_user.id
    args = message.text.split(maxsplit=1)

    if len(args) < 2:
        context = await context_manager.get_context(user_id)
        await message.answer(
            f"Текущая температура: {context.temperature}\n\n"
            "Температура влияет на креативность ответов:\n"
            "• 0.0-0.2 — точные, предсказуемые ответы\n"
            "• 0.3-0.5 — сдержанные ответы\n"
            "• 0.6-0.7 — баланс точности и креативности\n"
            "• 0.8-1.0 — креативные ответы\n\n"
            "Используйте: /temp [значение]",
            reply_markup=get_temperature_keyboard()
        )
        return

    try:
        temp = float(args[1])
        if not 0.0 <= temp <= 1.0:
            raise ValueError("Temperature out of range")

        await context_manager.set_temperature(user_id, temp)
        await message.answer(f"Температура установлена: {temp}")

    except ValueError:
        await message.answer(
            "Укажите число от 0.0 до 1.0\n"
            "Пример: /temp 0.6",
            reply_markup=get_temperature_keyboard()
        )


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    """Handle /stats command - show dialog statistics."""
    user_id = message.from_user.id
    context = await context_manager.get_context(user_id)

    stats_text = (
        "Статистика диалога:\n\n"
        f"Роль: {get_role_description(context.role)}\n"
        f"Сообщений: {context.message_count}\n"
        f"Токенов использовано: {context.total_tokens_used:,}\n"
        f"Температура: {context.temperature}"
    )
    await message.answer(stats_text)


@router.message(Command("export"))
async def cmd_export(message: Message) -> None:
    """Handle /export command - export conversation to file."""
    user_id = message.from_user.id

    try:
        export_text = await context_manager.export_conversation(user_id)
        file_bytes = BytesIO(export_text.encode("utf-8"))
        file = BufferedInputFile(
            file_bytes.read(),
            filename=f"dialog_{user_id}.txt"
        )
        await message.answer_document(file, caption="Ваш диалог экспортирован")

    except Exception as e:
        logger.error(f"Export error: {e}")
        await message.answer("Не удалось экспортировать диалог. Попробуйте позже.")


# === Callback Handlers ===

@router.callback_query(F.data.startswith("role:"))
async def callback_role(callback: CallbackQuery) -> None:
    """Handle role selection from inline keyboard."""
    role = callback.data.split(":")[1]
    user_id = callback.from_user.id

    await context_manager.set_role(user_id, role)
    await callback.message.edit_text(f"Роль изменена на: {get_role_description(role)}")
    await callback.answer()


@router.callback_query(F.data.startswith("clear:"))
async def callback_clear(callback: CallbackQuery) -> None:
    """Handle clear confirmation."""
    action = callback.data.split(":")[1]
    user_id = callback.from_user.id

    if action == "confirm":
        await context_manager.clear_context(user_id)
        await callback.message.edit_text("История диалога очищена.")
    else:
        await callback.message.edit_text("Отменено.")

    await callback.answer()


@router.callback_query(F.data.startswith("temp:"))
async def callback_temp(callback: CallbackQuery) -> None:
    """Handle temperature selection from inline keyboard."""
    temp = float(callback.data.split(":")[1])
    user_id = callback.from_user.id

    await context_manager.set_temperature(user_id, temp)
    await callback.message.edit_text(f"Температура установлена: {temp}")
    await callback.answer()


# === Message Handler ===

@router.message(F.text)
async def handle_message(message: Message) -> None:
    """Handle regular text messages - main dialog logic."""
    user_id = message.from_user.id
    user_text = message.text

    # Show typing indicator
    await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)

    try:
        # Add user message to context
        await context_manager.add_message(user_id, "user", user_text)

        # Get context for LLM
        context = await context_manager.get_context(user_id)
        messages = context.messages

        # Generate response
        response = await llm_client.generate_response(
            messages=messages,
            temperature=context.temperature
        )

        # Add assistant response to context
        await context_manager.add_message(user_id, "assistant", response)

        # Send response
        await message.answer(response)

    except Exception as e:
        logger.error(f"Error handling message: {e}")
        await message.answer(
            "Произошла ошибка при обработке сообщения. "
            "Пожалуйста, попробуйте позже или используйте /clear для сброса диалога."
        )
