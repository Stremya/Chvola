import aiosqlite
import logging

from aiogram import Router, F, html
from aiogram.types import CallbackQuery, Message
from keyboards.inline import services_keyboard, ServicesClick, DateClick, date_keyboard, TimeClick, time_keyboard
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext

from states.booking_states import Booking
from database import get_occupied_slots, save_user, add_appointment

router = Router()

logger = logging.getLogger(__name__)

@router.callback_query(F.data == "services")
async def button_services(callback: CallbackQuery):
    await callback.answer()

    # генерация клавиатуры из бд
    keyboard = await services_keyboard()
    await callback.message.edit_text("Выберите услугу из предложенных: ", reply_markup=keyboard)

# хендлер для выбора услуг
@router.callback_query(ServicesClick.filter())
async def choice_service(callback: CallbackQuery, callback_data: ServicesClick):
    await callback.answer()

    chosen_id = callback_data.id
    chosen_duration = callback_data.duration

    # Достаем название из бд по id
    async with aiosqlite.connect("salon.db") as db:
        async with db.execute("SELECT name FROM services WHERE id = ?", [chosen_id]) as cursor:
            row = await cursor.fetchone()
            chosen_name = row[0] if row else "Услуга"

    keyboard = date_keyboard(service_id=chosen_id, duration=chosen_duration)

    try:
        await callback.message.edit_text(
            text=f"Отлично! Вы выбрали {chosen_name}, услуга займет {chosen_duration} минут.\n"
                 f"Теперь выберите день записи:",
            reply_markup=keyboard
        )
    except TelegramBadRequest:
        pass

# хендлер для выбора даты
@router.callback_query(DateClick.filter())
async def choice_date(callback: CallbackQuery, callback_data: DateClick):
    await callback.answer()
    
    chosen_date = callback_data.date_str
    service_id=callback_data.s_id
    # достаем из бд занятые слоты
    occupied_list = await get_occupied_slots(chosen_date)

    logger.info("ВЫБРАННАЯ ДАТА: %s", chosen_date)
    logger.info("ЧТО ВЕРНУЛА БАЗА ДАННЫХ: %s", occupied_list)

    keyboard = time_keyboard(
        occupied_slots=occupied_list,
        service_id=service_id,
        date=chosen_date,
        duration=callback_data.duration
    )

    try:
        await callback.message.edit_text(
            text=f"Вы выбрали {chosen_date}.\nТеперь выберите время записи:",
            reply_markup=keyboard
        )
    except TelegramBadRequest:
        pass

# хендлер для выбора времени
@router.callback_query(TimeClick.filter())
async def choice_time(callback: CallbackQuery, callback_data: TimeClick, state: FSMContext):
    await callback.answer()

    chosen_time = callback_data.time_str.replace(':', '.')
    chosen_date = callback_data.date_str
    chosen_service = callback_data.s_id

    # сохранение в память FSM
    await state.update_data(
        time=chosen_time,
        service_id=chosen_service,
        date=chosen_date
    )

    # ожидание имени
    await state.set_state(Booking.waiting_for_name)

    try:
        await callback.message.edit_text(
            text=f"Вы записаны на {chosen_date} в {chosen_time}!\n"
                 f"Теперь введите <b>имя</b> для записи:"
        )
    except TelegramBadRequest:
        pass

# хендлер FSM состояния, который ждет имя 
@router.message(Booking.waiting_for_name, F.text)
async def booking_waiting_name(message: Message, state: FSMContext):
    await state.update_data(waiting_for_name=message.text)
    await state.set_state(Booking.waiting_for_phone)
    await message.answer(f"Теперь напишите ваш <b>номер телефона</b>,\nпо которому можно будет связаться:")

# хендлер FSM состояния, котоырй ждет номер телефона
@router.message(Booking.waiting_for_phone, F.text)
async def booking_waiting_phone(message: Message, state: FSMContext):
    await state.update_data(waiting_for_phone=message.text)

    data = await state.get_data()

    await save_user(
        user_id=message.from_user.id,
        name=data['waiting_for_name'],
        phone=data['waiting_for_phone']
    )

    await add_appointment(
        user_id=message.from_user.id,
        service_id=data['service_id'],
        date=data['date'],
        time=data['time']
    )

    safe_name = html.quote(data['waiting_for_name'])
    safe_phone = html.quote(data['waiting_for_phone'])

    try:
        await message.answer(f"<b>Готово! Вы записаны!</b>\n"
                             f"👤 Имя: {safe_name}\n"
                             f"📞 Телефон: {safe_phone}\n"
                             f"📅 Дата: {data['date']}\n"
                             f"⏰ Время: {data['time']}")
    except TelegramBadRequest:
        pass

    await state.clear()