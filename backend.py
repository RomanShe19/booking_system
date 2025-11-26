from postgres_driver import PostgresDriver
from models.user import User, USERS_TABLE_NAME
from models.tables import Table, TABLES_TABLE_NAME
from models.booking import Booking, BOOKINGS_TABLE_NAME
from typing import List, Optional
from datetime import datetime


# ==================== Инициализация схемы БД ====================


def create_tables() -> None:
    """
    Создание таблиц users, tables, bookings, если они ещё не существуют.
    """
    with PostgresDriver() as db:
        db.create_table_if_not_exists_from_model(USERS_TABLE_NAME, User)
        db.create_table_if_not_exists_from_model(TABLES_TABLE_NAME, Table)
        db.create_table_if_not_exists_from_model(BOOKINGS_TABLE_NAME, Booking)


# ==================== CRUD для пользователей ====================


def create_user(user: User) -> Optional[int]:
    """
    Создание пользователя в таблице users.
    Возвращает id созданной записи или None при ошибке.
    """
    with PostgresDriver() as db:
        return db.insert(USERS_TABLE_NAME, user.to_db_dict())


def get_user_by_id(user_id: int) -> Optional[User]:
    """
    Получение пользователя по id.
    """
    with PostgresDriver() as db:
        row = db.select_by_id(USERS_TABLE_NAME, user_id)
        return User.from_db_row(row) if row else None


def get_all_users(limit: int = 100, offset: int = 0) -> List[User]:
    """
    Получение списка пользователей с пагинацией.
    """
    with PostgresDriver() as db:
        rows = db.select(USERS_TABLE_NAME, order_by="id ASC", limit=limit, offset=offset)
        return [User.from_db_row(r) for r in rows]


def update_user(user_id: int, data: dict) -> int:
    """
    Обновление пользователя по id.
    Возвращает количество обновлённых строк.
    """
    with PostgresDriver() as db:
        return db.update_by_id(USERS_TABLE_NAME, user_id, data)


def delete_user(user_id: int) -> int:
    """
    Удаление пользователя по id.
    Возвращает количество удалённых строк.
    """
    with PostgresDriver() as db:
        return db.delete_by_id(USERS_TABLE_NAME, user_id)


# ==================== CRUD для столов ====================


def create_table_record(table: Table) -> Optional[int]:
    """
    Создание записи стола в таблице tables.
    """
    with PostgresDriver() as db:
        return db.insert(TABLES_TABLE_NAME, table.to_db_dict())


def get_table_by_id(table_id: int) -> Optional[Table]:
    """
    Получение стола по id.
    """
    with PostgresDriver() as db:
        row = db.select_by_id(TABLES_TABLE_NAME, table_id)
        return Table.from_db_row(row) if row else None


def get_all_tables(limit: int = 100, offset: int = 0) -> List[Table]:
    """
    Получение списка столов.
    """
    with PostgresDriver() as db:
        rows = db.select(TABLES_TABLE_NAME, order_by="id ASC", limit=limit, offset=offset)
        return [Table.from_db_row(r) for r in rows]


def update_table(table_id: int, data: dict) -> int:
    """
    Обновление стола по id.
    """
    with PostgresDriver() as db:
        return db.update_by_id(TABLES_TABLE_NAME, table_id, data)


def delete_table(table_id: int) -> int:
    """
    Удаление стола по id.
    """
    with PostgresDriver() as db:
        return db.delete_by_id(TABLES_TABLE_NAME, table_id)


# ==================== CRUD для бронирований ====================


def create_booking(booking: Booking) -> Optional[int]:
    """
    Создание нового бронирования.

    Перед вставкой выполняется проверка доступности стола с помощью
    функции check_table_availability. Если стол уже занят в указанный
    интервал времени, будет возбуждено исключение ValueError.
    """
    # Запрет пересекающихся бронирований по одному столу
    if not check_table_availability(booking.table_id, booking.start_time, booking.end_time):
        raise ValueError("Стол уже забронирован на этот интервал времени")

    with PostgresDriver() as db:
        return db.insert(BOOKINGS_TABLE_NAME, booking.to_db_dict())


def get_booking_by_id(booking_id: int) -> Optional[Booking]:
    """
    Получение бронирования по id.
    """
    with PostgresDriver() as db:
        row = db.select_by_id(BOOKINGS_TABLE_NAME, booking_id)
        return Booking.from_db_row(row) if row else None


def get_all_bookings(limit: int = 100, offset: int = 0) -> List[Booking]:
    """
    Получение списка всех бронирований.
    """
    with PostgresDriver() as db:
        rows = db.select(BOOKINGS_TABLE_NAME, order_by="id ASC", limit=limit, offset=offset)
        return [Booking.from_db_row(r) for r in rows]


def update_booking(booking_id: int, data: dict) -> int:
    """
    Обновление бронирования по id.
    """
    with PostgresDriver() as db:
        return db.update_by_id(BOOKINGS_TABLE_NAME, booking_id, data)


def delete_booking(booking_id: int) -> int:
    """
    Удаление бронирования по id.
    """
    with PostgresDriver() as db:
        return db.delete_by_id(BOOKINGS_TABLE_NAME, booking_id)


def check_table_availability(table_id: int, start_time: datetime, end_time: datetime) -> bool:
    """
    Проверка доступности стола в указанный интервал времени.

    Стол считается **занятым**, если существует хотя бы одно активное бронирование
    по этому столу, у которого интервал [start_time_db, end_time_db] пересекается
    с запрашиваемым интервалом [start_time, end_time].

    Логика пересечения:
        пересечение есть, если НЕ выполняется условие
        (end_time_db <= start_time) OR (start_time_db >= end_time)

    Возвращает:
        True  — если стол свободен в указанный интервал (пересечений нет)
        False — если есть пересекающиеся бронирования (стол занят)
    """
    if end_time <= start_time:
        raise ValueError("end_time должен быть позже start_time")

    query = f"""
        SELECT COUNT(*) AS cnt
        FROM {BOOKINGS_TABLE_NAME}
        WHERE table_id = %s
          AND status IN ('pending', 'confirmed')
          AND NOT (
                end_time <= %s  -- бронирование заканчивается до начала нашего интервала
            OR  start_time >= %s  -- бронирование начинается после окончания нашего интервала
          )
    """

    params = (table_id, start_time, end_time)

    with PostgresDriver() as db:
        result = db.execute_raw(query, params)
        # result -> [{'cnt': <число>}] либо []
        overlaps = 0
        if result and isinstance(result[0], dict):
            overlaps = result[0].get("cnt", 0)
        elif result:
            overlaps = result[0][0]

        # Нет пересечений -> стол свободен
        return overlaps == 0


if __name__ == "__main__":
    create_tables()