from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any


BOOKINGS_TABLE_NAME = "bookings"


@dataclass
class Booking:
    """
    Модель объекта бронирования стола в ресторане.

    Описывает будущую таблицу `bookings` в БД PostgreSQL.
    Ключевые связи:
    - user_id  → users.id   (кто бронирует)
    - table_id → tables.id  (какой стол забронирован)

    Рекомендуемая структура таблицы:
    - id             SERIAL PRIMARY KEY
    - user_id        INTEGER      NOT NULL  REFERENCES users(id)
    - table_id       INTEGER      NOT NULL  REFERENCES tables(id)
    - start_time     TIMESTAMP    NOT NULL  -- начало бронирования
    - end_time       TIMESTAMP    NOT NULL  -- окончание бронирования
    - guests_count   INTEGER      NOT NULL  -- количество гостей
    - status         VARCHAR(32)  NOT NULL DEFAULT 'pending'  -- pending/confirmed/cancelled/finished
    - comment        TEXT                  -- комментарий к брони
    - created_at     TIMESTAMP    NOT NULL DEFAULT NOW()
    - updated_at     TIMESTAMP    NOT NULL DEFAULT NOW()
    """

    id: Optional[int] = None

    # Внешние ключи
    user_id: int = 0
    table_id: int = 0

    # Основные параметры бронирования
    start_time: datetime = field(default_factory=datetime.utcnow)
    end_time: datetime = field(default_factory=datetime.utcnow)
    guests_count: int = 1
    status: str = "pending"
    comment: Optional[str] = None

    # Служебные поля
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_db_dict(self) -> Dict[str, Any]:
        """
        Преобразование модели в словарь для вставки/обновления через PostgresDriver.

        Поле id не включаем, т.к. обычно его генерирует БД (SERIAL / IDENTITY).
        """
        data = asdict(self)
        data.pop("id", None)
        return data

    @classmethod
    def from_db_row(cls, row: Dict[str, Any]) -> "Booking":
        """
        Создание объекта Booking из строки результата запроса PostgresDriver
        (каждая строка возвращается как dict).
        """
        return cls(**row)


__all__ = ["Booking", "BOOKINGS_TABLE_NAME"]

