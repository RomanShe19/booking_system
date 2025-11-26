from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any


USERS_TABLE_NAME = "users"


@dataclass
class User:
    """
    Модель пользователя мини‑системы бронирования.

    Эта модель описывает будущую таблицу `users` в БД PostgreSQL.
    Предполагается, что таблица будет иметь как минимум следующие поля:

    - id            SERIAL PRIMARY KEY
    - full_name     VARCHAR(255) NOT NULL
    - email         VARCHAR(255) UNIQUE NOT NULL
    - phone         VARCHAR(32)  UNIQUE
    - password_hash VARCHAR(255) NOT NULL
    - is_active     BOOLEAN      NOT NULL DEFAULT TRUE
    - role          VARCHAR(32)  NOT NULL DEFAULT 'user'
    - created_at    TIMESTAMP    NOT NULL DEFAULT NOW()
    - updated_at    TIMESTAMP    NOT NULL DEFAULT NOW()
    """

    id: Optional[int] = None
    full_name: str = ""
    email: str = ""
    phone: Optional[str] = None
    password_hash: str = ""
    is_active: bool = True
    role: str = "user"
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
    def from_db_row(cls, row: Dict[str, Any]) -> "User":
        """
        Создание объекта User из строки результата запроса PostgresDriver
        (каждая строка возвращается как dict).
        """
        return cls(**row)


__all__ = ["User", "USERS_TABLE_NAME"]

