from aiogram import Router, html
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.types import Message
from keyboards.inline import start_keyboard

router = Router()

@router.message(StateFilter("*"), CommandStart())
async def cmd_start(message: Message):
    user_name = message.from_user.first_name
    safe_user_name = html.quote(user_name)
    await message.answer(f"Приветствую в нашей парикмахерской, {safe_user_name}!", reply_markup=start_keyboard())
    


