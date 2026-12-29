import aiosqlite
import logging
import math
import os
from config import DB_NAME

logger = logging.getLogger(__name__)

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        # активация внешних ключей
        await db.execute("PRAGMA foreign_keys = ON;")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                price INTEGER NOT NULL,
                duration INTEGER NOT NULL
            );
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                phone TEXT NOT NULL
            );
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                service_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                status TEXT DEFAULT 'свободно' CHECK(status IN ('свободно', 'занято')),

                CONSTRAINT fk_appointments_users
                    FOREIGN KEY (user_id) REFERENCES users(user_id)
                    ON DELETE CASCADE,

                CONSTRAINT fk_appointments_services
                    FOREIGN KEY (service_id) REFERENCES services(id)
                    ON DELETE CASCADE
            );
        """)
        await db.commit()
        logger.info("База данных salon.db успешно создана")

# заполнение данных для таблицы услуг 
async def add_services():
    async with aiosqlite.connect(DB_NAME) as db:
        # функция на проверку есть ли в базе услуги
        async with db.execute("SELECT COUNT(*) FROM services") as cursor:
            row = await cursor.fetchone()
            if row and row[0] > 0:
                logger.warning("Услуги уже есть в базе!")
                return

            # сразу заполняем константными данными
            initial_services = [
                ("Простая стрижка", 500, 30),
                ("Сложная стрижка", 750, 60),
                ("Стрижка бороды", 600, 30),
                ("Окрашивание в один тон", 2000, 120)
            ]

            await db.executemany(
                "INSERT INTO services (name, price, duration) VALUES (?, ?, ?)",
                initial_services
            )
            await db.commit()
            logger.info("Таблица услуг успешно заполнена!")

# заполнение данных для таблицы пользователей 
async def save_user(user_id: int, name: str, phone: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            INSERT INTO users (user_id, name, phone)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                name = excluded.name,
                phone = excluded.phone
            """,
            (user_id, name, phone)
        )       
        await db.commit()
        logger.info("Пользователь %s успешно сохранен в базе данных", user_id)   

# заполнение данных для таблицы записей
async def add_appointment(user_id: int, service_id: int, date: str, time: str):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO appointments (user_id, service_id, date, time, status) VALUES (?, ?, ?, ?, 'занято')",
            (user_id, service_id, date, time)
        )
        await db.commit()
        logger.info("Пользователь %d успешно записан на %s в %s", user_id, date, time)

# проверка какие слоты заняты, чтобо обозначить их
async def get_occupied_slots(date: str) -> list:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
            """
            SELECT a.time, s.duration
            FROM appointments a
            JOIN services s ON a.service_id = s.id
            WHERE date = ? AND status = 'занято'
            """,
            [date]
        ) as cursor:
            rows = await cursor.fetchall()
            return rows

# ---- ПАГИНАЦИЯ -----------------------------

# выводит пользователей страницами для пагинации
async def get_users_pagination(page: int, limit: int = 5):
    offset = (page - 1) * limit 

    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT u.user_id, u.name, u.phone, s.name, a.date, a.time
            FROM users u
            JOIN appointments a ON a.user_id = u.user_id
            JOIN services s ON s.id = a.service_id
            ORDER BY date ASC
            LIMIT ? OFFSET ?
        """, (limit, offset)) as cursor:
            return await cursor.fetchall()

# сколько всего страниц пользователей 
async def get_total_pages(limit: int = 5):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT COUNT(*) FROM appointments") as cursor:
            row = await cursor.fetchone()
            total_pages = row[0] if row else 0
            return math.ceil(total_pages/limit)

async def get_services_pagination(page: int, limit: int = 5):
    offset = (page - 1) * limit

    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT id, name, price, duration
            FROM services
            ORDER BY id ASC
            LIMIT ? OFFSET ?
        """, (limit, offset)) as cursor:
            return await cursor.fetchall()

async def get_total_pages_services(limit: int = 5):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT COUNT(*) FROM services") as cursor:
            row = await cursor.fetchone()
            total_pages = row[0] if row else 0
            return math.ceil(total_pages/limit)

# --------------------------------------

# функция добавления услуг в базу
async def insert_service(name: str, price: int, duration: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("INSERT INTO services (name, price, duration) VALUES (?, ?, ?)",
                          (name, price, duration))
        await db.commit()
        logger.info("Администратор добавил новую услугу в базу данных")

# функция удаления услуг из базы
async def delete_service(service_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DELETE FROM services WHERE id = ?", [service_id])
        await db.commit()
        logger.info("Администратор удалил услугу (id - %d)", service_id)

async def get_all_users():
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT user_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

async def get_user_appointments(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("""
            SELECT a.id, s.name, a.date, a.time
            FROM appointments a
            JOIN services s ON a.service_id = s.id
            WHERE a.status = 'занято' AND a.user_id = ?""",
            (user_id,)
        ) as cursor:
            return await cursor.fetchall()

async def delete_appointment(appointment_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DELETE FROM appointments WHERE id = ?", (appointment_id,))
        await db.commit()
        logger.info("Пользователь отменил запись (id - %d)", appointment_id)

# Достаем название из бд по id
async def get_service_name(service_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT name FROM services WHERE id = ?", (service_id,)) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else "Услуга"