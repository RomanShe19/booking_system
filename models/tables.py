from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any


TABLES_TABLE_NAME = "tables"


@dataclass
class Table:
    """
    Модель стола в ресторане для системы бронирования.

    Эта модель описывает будущую таблицу `tables` в БД PostgreSQL.
    Предполагается, что таблица будет иметь как минимум следующие поля:

    - id             SERIAL PRIMARY KEY
    - number         INTEGER       NOT NULL        -- номер стола в зале
    - seats          INTEGER       NOT NULL        -- количество посадочных мест
    - location       VARCHAR(64)   NOT NULL        -- зона/расположение (зал, терраса и т.п.)
    - is_active      BOOLEAN       NOT NULL DEFAULT TRUE  -- участвует ли в бронировании
    - description    TEXT                          -- описание, комментарии
    - created_at     TIMESTAMP     NOT NULL DEFAULT NOW()
    - updated_at     TIMESTAMP     NOT NULL DEFAULT NOW()
    """

    id: Optional[int] = None
    number: int = 0
    seats: int = 2
    location: str = "main_hall"
    is_active: bool = True
    description: Optional[str] = None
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
    def from_db_row(cls, row: Dict[str, Any]) -> "Table":
        """
        Создание объекта Table из строки результата запроса PostgresDriver
        (каждая строка возвращается как dict).
        """
        return cls(**row)


__all__ = ["Table", "TABLES_TABLE_NAME"]

