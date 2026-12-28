import asyncio
import logging
from aiogram import F, Router, html, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, StateFilter
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.fsm.context import FSMContext

from config import admin_id
from database import delete_service, insert_service, get_all_users
from keyboards.inline_admin import (
    admin_keyboard,
    delete_keyboard,
    DeleteServiceClick,
    AdminClick,
    BroadcastClick,
    broadcast_keyboard
)
from states.admin_states import NewService, Broadcast

router = Router()

# команда админа для настройки услуг
@router.message(StateFilter("*"), Command("admin"))
async def cmd_setting_srvc(message: Message):
    if message.from_user.id != admin_id:
        return await message.answer("У вас нет прав администратора")

    keyboard = await admin_keyboard()

    await message.answer(
        "<b>=============== АДМИН ПАНЕЛЬ ===============</b>\nВыберите настройку:",
        reply_markup=keyboard
    )

# выбор настройки
@router.callback_query(AdminClick.filter(F.name.in_({"insert", "delete", "broadcast"})))
async def setting_services_menu(callback: CallbackQuery, callback_data: AdminClick, state: FSMContext):
    await callback.answer()

    chosen_setting = callback_data.name

    if chosen_setting == "insert":
        try:
            await state.set_state(NewService.name)
            await callback.message.edit_text(f"Введите <b>название</b> для новой услуги:")
        except TelegramBadRequest:
            pass

    elif chosen_setting == "delete":
        try:
            keyboard = await delete_keyboard()
            await callback.message.edit_text(
                f"Выберите услугу для <b>удаления</b>:",
                reply_markup=keyboard
            )
        except TelegramBadRequest:
            pass

    elif chosen_setting == "broadcast":
        try:
            await state.set_state(Broadcast.text)
            await callback.message.edit_text(
                f"Введите текст для рассылки пользователям:"
            )
        except TelegramBadRequest:
            pass

# ожидание названия услуги
@router.message(NewService.name)
async def waiting_for_service_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(NewService.price)
    await message.answer("Введите <b>стоимость</b> в руб для новой услуги:")

# ожидание цены услуги
@router.message(NewService.price)
async def waiting_for_service_age(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Введите корректное число для стоимости услуги:")

    await state.update_data(price=int(message.text))
    await state.set_state(NewService.duration)
    await message.answer("Введите <b>длительность</b> услуги в минутах:")

# ожидание длительности
@router.message(NewService.duration)
async def waiting_for_service_duration(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Введите корректное число для длительности услуги:")

    await state.update_data(duration=int(message.text))

    data = await state.get_data()
    safe_name = html.quote(data['name'])
    price = data['price']
    duration = data['duration']

    await insert_service(
        name=safe_name,
        price=price,
        duration=duration
    )

    await state.clear()
    keyboard = await admin_keyboard()
    await message.answer(
        f"✅ Услуга {safe_name} успешно добавлена",
        reply_markup=keyboard
    )

# удаление услуги
@router.callback_query(DeleteServiceClick.filter())
async def process_delete_service(callback: CallbackQuery, callback_data: DeleteServiceClick):
    await delete_service(service_id=callback_data.id)
    await callback.answer("Услуга удалена!", show_alert=True)

    updated_keyboard = await delete_keyboard()
    # обновить только кнопки
    await callback.message.edit_reply_markup(reply_markup=updated_keyboard)

# выход из меню удаления 
@router.callback_query(StateFilter("*"), F.data == "close_delete_menu")
async def back_to_settings(callback: CallbackQuery):
    await callback.answer()
    keyboard = await admin_keyboard()
    await callback.message.edit_text(
        "<b>=============== АДМИН ПАНЕЛЬ ===============</b>\nВыберите настройку:",
        reply_markup=keyboard
    )

# выход из настроек 
@router.callback_query(StateFilter("*"), F.data == "leave")
async def leave_settings(callback: CallbackQuery):
    await callback.answer("Вы вышли из меню настроек услуг")
    await callback.message.delete()

# ======= Логика рассылки =========

@router.message(Broadcast.text)
async def waiting_for_broadcast_text(message: Message, state: FSMContext):
    # если админ отправил стикер или фото
    if not message.text:
        return await message.answer("Пожалуйста, отправьте именно текстовое сообщение.")
    
    await state.update_data(text=message.html_text)
    await state.set_state(Broadcast.confrimation)

    keyboard = broadcast_keyboard()
    await message.answer(
        f"Вот так выглядит сообщение для рассылки:\n\n{message.html_text}\n\nПодтверждаете рассылку?",
        reply_markup=keyboard
    )

@router.callback_query(Broadcast.confrimation, BroadcastClick.filter())
async def waiting_for_broadcast_confrimation(
    callback: CallbackQuery,
    state: FSMContext,
    callback_data: BroadcastClick,
    bot: Bot
):
    await callback.answer()
    admin_choice = callback_data.name

    if admin_choice == "cancel_broadcast":
        await state.clear()
        keyboard = await admin_keyboard()
        await callback.message.edit_text(
            "<b>=============== АДМИН ПАНЕЛЬ ===============</b>\nВыберите настройку:",
            reply_markup=keyboard
        )
    elif admin_choice == "confrim_broadcast":
        data = await state.get_data()
        broadcast_text = data['text']

        await state.clear()
        users = await get_all_users()

        success_count = 0 # сколько пользователей получит рассылку
        error_count = 0 # сколько пройдет мимо

        await callback.message.edit_text(f"Рассылка сделана на {len(users)} пользователей")

        for user_id in users:
            try:
                await bot.send_message(chat_id=user_id, text=broadcast_text)
                success_count += 1
                await asyncio.sleep(0.05) # чтобы тг не блокирвоал бота из за спама

            except TelegramForbiddenError:
                # пользователь заблокировал бота
                error_count += 1
            except TelegramRetryAfter as e:
                # превышен лимит запросов
                await asyncio.sleep(e.retry_after)
                await bot.send_message(chat_id=user_id, text=safe_broadcast_text)
                success_count += 1
            except Exception as e:
                logging.error("Ошибка при отправке пользователю %d: %s", user_id, e)
                error_count += 1

        keyboard = await admin_keyboard()
        await callback.message.edit_text(
            f"✅ <b>Рассылка завершена!</b>\n\n"
            f"Успешно - {success_count}\n"
            f"Не доставлено - {error_count}\n\n"
            f"<b>=============== АДМИН ПАНЕЛЬ ===============</b>\nВыберите настройку:",
            reply_markup=keyboard
        )





