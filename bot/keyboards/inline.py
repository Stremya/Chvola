import aiosqlite
import os
from datetime import datetime, timedelta
from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from database import DB_NAME

# фабрика услуг
class ServicesClick(CallbackData, prefix="srvc"):
    id: int
    duration: int

# фабрика даты
class DateClick(CallbackData, prefix="date"):
    date_str: str
    s_id: int # id услуги
    duration: int # длительность услуги

# фабрика времени
class TimeClick(CallbackData, prefix="time"):
    time_str: str
    s_id: int
    date_str: str

# фабрика отмены услуги
class CancelAppointmentClick(CallbackData, prefix="cnclaptmt"):
    id: int

# клавиатура которая прикрепляется к команде start 
def start_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="🗓️ Записаться в парикмахерскую", callback_data="services")],
        [InlineKeyboardButton(text="❌ Отменить запись", callback_data="cancel_appointment")],
        [InlineKeyboardButton(text="💬 Поддержка", url="https://t.me/lxst3d")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# клавиатура услуг
async def services_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    # подключаемся к бд и достаем список услуг
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT id, name, price, duration FROM services") as cursor:
            services = await cursor.fetchall()

    # создаем кнопки через цикл
    for srv_id, name, price, duration in services:
        button_text = f"✂️ {name} - {price}руб. (⏳{duration} мин.)"

        builder.button(
            text=button_text,
            callback_data=ServicesClick(id=srv_id, duration=duration).pack()
        )

    builder.adjust(1)
    return builder.as_markup()

# клавиатура с датами
def date_keyboard(service_id: int, duration: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    # текущая дата на компьютере
    today = datetime.now()

    for i in range(14):
        # прибавление к текущей дате i дней для динамического календаря
        current_date = today + timedelta(days=i)

        # превращаем объекты дат в строку для бд 
        clean_date = current_date.strftime("%Y-%m-%d")

        # красивый текст на кнопку
        button_text = current_date.strftime("%d.%m")

        # сегодняшняя дата для удобства клиента
        if i == 0:
            button_text = f"📍Сегодня ({current_date.strftime('%d.%m')})"

        builder.button(
            text=button_text,
            callback_data=DateClick(date_str=clean_date, s_id=service_id, duration=duration).pack()
        )

    builder.adjust(4)
    return builder.as_markup()

# клавиатура со списком временем записи
def time_keyboard(occupied_slots: list, service_id: int, date: str, duration: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    # текущая дата и время прямо сейчас
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    current_time_str = now.strftime("%H:%M")

    # окончание рабочего дня
    end_work = datetime.strptime("21:00", "%H:%M")

    occupied_hours = ["08:00", "08:30", "09:00", "09:30", "10:00", "10:30",
                      "11:00", "11:30", "12:00", "12:30", "13:00", "13:30",
                      "14:00", "14:30", "15:00", "15:30", "16:00", "16:30",
                      "17:00", "17:30", "18:00", "18:30", "19:00", "19:30",
                      "20:00", "20:30", "21:00"]

    # сюда приходят интервалы, все занятые слоты с временем начала услуги
    occupied_intervals = []
    for occ_time_str, occ_duration in occupied_slots:
        # перевод из формата H.M в H:M для datetime 
        start_occ = datetime.strptime(occ_time_str.replace('.', ':'), "%H:%M")

        # конец чужой услуги
        end_occ = start_occ + timedelta(minutes=occ_duration)
        # добавление 
        occupied_intervals.append((start_occ, end_occ))

    # создание кнопок из списка
    for slot in occupied_hours:
        # перевод из формата H:M в H.M для того чтобы бд понимала
        slot_in_db_format = slot.replace(':', '.')

        # перевод проверенного слота в объект времени
        slot_time = datetime.strptime(slot, "%H:%M")

        # вычисление времени окончания услуги
        session_end = slot_time + timedelta(minutes=duration)

        # проверка чтобы услуга не оканчивалась позже рабочего дня
        if session_end > end_work:
            continue

        # этот фрагмент проверяет: можно ли занимать ближайшие слоты, чтобы не было конфликта
        # проверка идет через длительность услуги 
        is_overlapping = False
        for start_occ, end_occ in occupied_intervals:
            if slot_time < end_occ and session_end > start_occ:
                is_overlapping = True
                break 

        if is_overlapping:
            continue

        if date == today_str and slot < current_time_str:
            continue

        # если кнопка в забронированных слотах, пропускаем
        if slot_in_db_format in occupied_slots:
            continue

        # если сегодняшнее время кнопки прошло, пропускаем ее
        if date == today_str and slot < current_time_str:
            continue
        
        builder.button(
            text=slot,
            callback_data=TimeClick(time_str=slot_in_db_format, s_id=service_id, date_str=date).pack()
        )

    builder.adjust(3)
    return builder.as_markup()

# Клавиатура после успешной записи
def back_to_home_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🏠 Главная", callback_data="home")
    return builder.as_markup()

def cancel_appointments_keyboard(appointments: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    for appointment in appointments:
        appointment_id = appointment[0]      # id записи 
        service_name = appointment[1]    # название услуги
        appointment_date = appointment[2] # дата записи
        appointment_time = appointment[3] # время записи
        
        builder.button(
            text=f"❌ {service_name}: {appointment_date} в {appointment_time}",
            callback_data=CancelAppointmentClick(id=appointment_id).pack()
        )
    builder.button(text="🏠 Главная", callback_data="home")
    builder.adjust(1)
    return builder.as_markup()