import logging
from aiogram import F, Router, html
from aiogram.filters import Command, StateFilter
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest

from config import admin_id
from database import (
    get_users_pagination,
    get_total_pages,
    get_total_pages_services,
    get_services_pagination
)
from keyboards.inline_admin import (
    UsersPageClick,
    users_keyboard,
    AdminClick,
    admin_keyboard,
    services_info_keyboard,
    ServicesPageClick
)

router = Router()
logger = logging.getLogger(__name__)

def add_text_users(users: list, page: int) -> str:
    text = f"<b>Пользователи на странице {page}:</b>\n"
    for user_id, user_name, user_phone, srvc_name, app_date, app_time in users:
        safe_name = html.quote(user_name)
        safe_phone = html.quote(user_phone)
        safe_srvc_name = html.quote(srvc_name)
        text += (
            f"Id: {user_id};\n"
            f"👤 Имя: {safe_name};\n"
            f"📞 Номер телефона: {safe_phone};\n"
            f"📋 Выбранная услуга: {safe_srvc_name};\n"
            f"📅 Выбраная дата: {app_date};\n"
            f"⌚ Выбранное время: {app_time}.\n"
            "=====================================\n"
        )
    return text

def add_text_services(services: list, page: int) -> str:
    text = f"<b>Услуг на странице {page}:</b>\n"
    for service_id, name, price, duration in services:
        safe_name = html.quote(name)
        text += (
            f"Id: {service_id};\n"
            f"🖊️ Название: {safe_name};\n"
            f"💰 Стоимсть: {price};\n"
            f"⏳ Длительность: {duration};\n"
            "==============================\n"
        )
    return text

# все зарегестрированных пользователей
@router.callback_query(StateFilter("*"), AdminClick.filter(F.name == "usersinfo"))
async def show_users_info(callback: CallbackQuery):
    
    total_pages = await get_total_pages()
    if total_pages == 0:
        await callback.answer("В базе пока нет пользователей", show_alert=True)
        return 

    users = await get_users_pagination(page=1)

    text = add_text_users(users, page=1)
    keyboard = users_keyboard(
        current_page=1,
        total_pages=total_pages
    )

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=keyboard
        )
    except TelegramBadRequest:
        logger.exception(
            "Ошибка при редактировании сообщения с пагинацией"
        )

# глобальный перехватчик кнопок пагинации
@router.callback_query(UsersPageClick.filter())
async def users_pages_pagination(callback: CallbackQuery, callback_data: UsersPageClick):
    page = callback_data.page
    total_pages = await get_total_pages()

    if total_pages == 0:
        await callback.answer("Пользователей нет или удалены!", show_alert=True)
        await callback.message.delete()
        return

    if page < 1 or page > total_pages:
        await callback.answer("Эта страница больше недоступна!", show_alert=True)
        page=1
    else:
        await callback.answer()

    users = await get_users_pagination(page=page)
    text = add_text_users(users, page)

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=users_keyboard(current_page=page, total_pages=total_pages)
        )
    except TelegramBadRequest:
        logger.exception(
            "Ошибка при редактировании сообщения с пагинацией"
        )


@router.callback_query(StateFilter("*"), AdminClick.filter(F.name == "servicesinfo"))
async def show_services_info(callback: CallbackQuery):
    total_pages = await get_total_pages_services()
    if total_pages == 0:
        await callback.answer("В базе пока нет услуг", show_alert=True)
        return 

    services = await get_services_pagination(page=1)

    text = add_text_services(services, page=1)
    keyboard = services_info_keyboard(
        current_page=1,
        total_pages=total_pages
    )

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=keyboard
        )
    except TelegramBadRequest:
        logger.exception(
            "Ошибка при редактировании сообщения с пагинацией"
        )

# глобальный перехватчик кнопок пагинации
@router.callback_query(ServicesPageClick.filter())
async def services_pages_pagination(callback: CallbackQuery, callback_data: ServicesPageClick):
    page = callback_data.page
    total_pages = await get_total_pages_services()

    if total_pages == 0:
        await callback.answer("Услуг нет или удалены!", show_alert=True)
        await callback.message.delete()
        return

    if page < 1 or page > total_pages:
        await callback.answer("Эта страница больше недоступна!", show_alert=True)
        page=1
    else:
        await callback.answer()

    services = await get_services_pagination(page=page)
    text = add_text_services(services, page)

    try:
        await callback.message.edit_text(
            text=text,
            reply_markup=services_info_keyboard(current_page=page, total_pages=total_pages)
        )
    except TelegramBadRequest:
        logger.exception(
            "Ошибка при редактировании сообщения с пагинацией"
        )

# ===== кнопки выхода ======

@router.callback_query(StateFilter("*"), F.data == "close_users")
async def bttn_close_users(callback: CallbackQuery):
    await callback.answer("Вы закрыли информацию о пользователях", show_alert=False)
    keyboard = await admin_keyboard()
    await callback.message.edit_text(
        "<b>=============== АДМИН ПАНЕЛЬ ===============</b>\nВыберите настройку:",
        reply_markup=keyboard
    )

@router.callback_query(StateFilter("*"), F.data == "close_services")
async def bttn_close_users(callback: CallbackQuery):
    await callback.answer("Вы закрыли информацию об услугах", show_alert=False)
    keyboard = await admin_keyboard()
    await callback.message.edit_text(
        "<b>=============== АДМИН ПАНЕЛЬ ===============</b>\nВыберите настройку:",
        reply_markup=keyboard
    )

@router.callback_query(StateFilter("*"), F.data.in_({"empty_back", "empty", "empty_next"}))
async def button_empty_back(callback: CallbackQuery):
    await callback.answer()