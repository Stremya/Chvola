import aiosqlite
import os
from aiogram import html
from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database import DB_NAME

# фабрика для настройки услуг
class AdminClick(CallbackData, prefix="settsrvc"):
    name: str

class DeleteServiceClick(CallbackData, prefix="delsrvc"):
    id: int

# фабрика для пагинации
class UsersPageClick(CallbackData, prefix="uspg"):
    page: int

class ServicesPageClick(CallbackData, prefix="srvcpg"):
    page: int

class BroadcastClick(CallbackData, prefix="brdcst"):
    name: str

async def admin_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text="➕ Добавить услугу", callback_data=AdminClick(name="insert").pack())
    builder.button(text="🗑️ Удалить услугу", callback_data=AdminClick(name="delete").pack())
    builder.button(text="👤 Пользователи", callback_data=AdminClick(name="usersinfo").pack())
    builder.button(text="📋 Доступные услуги", callback_data=AdminClick(name="servicesinfo").pack())
    builder.button(text="📢 Рассылка", callback_data=AdminClick(name="broadcast").pack())
    builder.button(text="↩️ Выйти из настроек услуг", callback_data="leave")
    builder.adjust(2)
    return builder.as_markup()

# клавиатура удаления услуг
async def delete_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT id, name, price FROM services") as cursor:
            services = await cursor.fetchall()

    for srv_id, name, price in services:
        button_text = f"🗑️ {name} - {price} руб"

        builder.button(
            text = button_text,
            callback_data=DeleteServiceClick(id=srv_id).pack()
        )  

    builder.button(text="↩️ Назад", callback_data="close_delete_menu")
    builder.adjust(1)
    return builder.as_markup()

# клавиатура для вывода пользователей пагинацией
def users_keyboard(current_page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    if current_page > 1:
        builder.button(
            text="⬅️ Назад",
            callback_data=UsersPageClick(page=current_page-1).pack()
        )
    else:
        builder.button(
            text="\u2800",
            callback_data="empty_back"
        )

    builder.button(text=f"{current_page}/{total_pages}", callback_data="empty")

    if current_page < total_pages:
        builder.button(
            text="Далее ➡️",
            callback_data=UsersPageClick(page=current_page+1).pack()
        )
    else:
        builder.button(
            text="\u2800",
            callback_data="empty_next"
        )

    builder.button(text="❌ Закрыть пользователей", callback_data="close_users")
    builder.adjust(3, 1)
    return builder.as_markup()

def services_info_keyboard(current_page: int, total_pages: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    if current_page > 1:
        builder.button(
            text="⬅️ Назад",
            callback_data=ServicesPageClick(page=current_page-1).pack()
        )
    else:
        builder.button(
            text="\u2800",
            callback_data="empty_back"
        )

    builder.button(text=f"{current_page}/{total_pages}", callback_data="empty")

    if current_page < total_pages:
        builder.button(
            text="Далее ➡️",
            callback_data=ServicesPageClick(page=current_page+1).pack()
        )
    else:
        builder.button(
            text="\u2800",
            callback_data="empty_next"
        )

    builder.button(text="❌ Закрыть услуги", callback_data="close_services")
    builder.adjust(3, 1)
    return builder.as_markup()

# клавиатура для подтверждения рассылки
def broadcast_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    builder.button(text="✅ Начать рассылку", callback_data=BroadcastClick(name="confrim_broadcast").pack())
    builder.button(text="❌ Отмена", callback_data=BroadcastClick(name="cancel_broadcast").pack())

    builder.adjust(1)
    return builder.as_markup()