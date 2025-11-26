"""
Драйвер для работы с PostgreSQL
Модуль для использования во внешних проектах с поддержкой CRUD операций
"""

import psycopg2
from psycopg2 import sql
from psycopg2.extras import RealDictCursor
from psycopg2 import pool
import os
from dotenv import load_dotenv
from typing import Optional, List, Dict, Any, Tuple, Type, get_type_hints
from contextlib import contextmanager

# Загрузка переменных окружения из .env файла с обработкой ошибок кодировки
try:
    load_dotenv(encoding='utf-8')
except Exception as e:
    # Попытка загрузить без указания кодировки, если UTF-8 не работает
    try:
        load_dotenv()
    except Exception:
        pass  # Продолжаем работу, используя значения по умолчанию


def _safe_getenv(key: str, default: str = '') -> str:
    """
    Безопасное получение переменной окружения с обработкой ошибок кодировки
    
    Args:
        key: Ключ переменной окружения
        default: Значение по умолчанию
        
    Returns:
        str: Значение переменной окружения или значение по умолчанию
    """
    try:
        value = os.getenv(key, default)
        if value is None:
            return default
        # Убеждаемся, что значение - строка
        if isinstance(value, bytes):
            value = value.decode('utf-8', errors='ignore')
        return str(value)
    except (UnicodeDecodeError, AttributeError):
        return default


class PostgresDriver:
    """Драйвер для работы с базой данных PostgreSQL"""
    
    def __init__(self, host: Optional[str] = None, port: Optional[str] = None,
                 database: Optional[str] = None, user: Optional[str] = None,
                 password: Optional[str] = None, minconn: int = 1, maxconn: int = 10):
        """
        Инициализация драйвера PostgreSQL
        
        Args:
            host: Хост базы данных (по умолчанию из DB_HOST)
            port: Порт базы данных (по умолчанию из DB_PORT)
            database: Имя базы данных (по умолчанию из DB_NAME)
            user: Имя пользователя (по умолчанию из DB_USER)
            password: Пароль (по умолчанию из DB_PASSWORD)
            minconn: Минимальное количество соединений в пуле
            maxconn: Максимальное количество соединений в пуле
        """
        # Безопасное получение параметров с обработкой кодировки
        self.config = {
            'host': host if host is not None else _safe_getenv('DB_HOST', 'localhost'),
            'port': port if port is not None else _safe_getenv('DB_PORT', '5432'),
            'database': database if database is not None else _safe_getenv('DB_NAME', 'postgres'),
            'user': user if user is not None else _safe_getenv('DB_USER', 'postgres'),
            'password': password if password is not None else _safe_getenv('DB_PASSWORD', 'password')
        }
        
        # Валидация и очистка параметров от проблемных символов
        for key, value in self.config.items():
            if isinstance(value, bytes):
                try:
                    self.config[key] = value.decode('utf-8', errors='ignore')
                except Exception:
                    self.config[key] = str(value)
            elif not isinstance(value, str):
                self.config[key] = str(value)
            # Удаление возможных проблемных символов из начала/конца строки
            if isinstance(self.config[key], str):
                self.config[key] = self.config[key].strip()
        
        self.connection = None
        self.cursor = None
        self.connection_pool = None
        self._use_pool = False
        
        # Инициализация пула соединений
        try:
            self.connection_pool = pool.SimpleConnectionPool(
                minconn, maxconn, **self.config
            )
            self._use_pool = True
        except (UnicodeDecodeError, UnicodeError) as e:
            print(f"Предупреждение: ошибка кодировки при создании пула соединений: {e}")
            print("Будет использоваться прямое подключение")
        except Exception as e:
            print(f"Предупреждение: не удалось создать пул соединений: {e}")
            print("Будет использоваться прямое подключение")
    
    def connect(self) -> bool:
        """
        Установка подключения к базе данных
        
        Returns:
            bool: True если подключение успешно, False в противном случае
        """
        try:
            if self._use_pool and self.connection_pool:
                self.connection = self.connection_pool.getconn()
            else:
                # Убеждаемся, что все параметры подключения - корректные строки
                safe_config = {}
                for key, value in self.config.items():
                    if isinstance(value, bytes):
                        safe_config[key] = value.decode('utf-8', errors='ignore')
                    else:
                        safe_config[key] = str(value)
                self.connection = psycopg2.connect(**safe_config)
            
            self.cursor = self.connection.cursor(cursor_factory=RealDictCursor)
            return True
        except (UnicodeDecodeError, UnicodeError) as e:
            print(f"Ошибка кодировки при подключении к базе данных: {e}")
            return False
        except psycopg2.OperationalError as e:
            print(f"Ошибка подключения к базе данных: {e}")
            return False
        except Exception as e:
            print(f"Неожиданная ошибка при подключении: {e}")
            return False
    
    def disconnect(self):
        """Закрытие подключения к базе данных"""
        try:
            if self.cursor:
                try:
                    self.cursor.close()
                except Exception as e:
                    print(f"Предупреждение: ошибка при закрытии курсора: {e}")
                finally:
                    self.cursor = None
            
            if self.connection:
                try:
                    if self._use_pool and self.connection_pool:
                        self.connection_pool.putconn(self.connection)
                    else:
                        self.connection.close()
                except Exception as e:
                    print(f"Предупреждение: ошибка при закрытии соединения: {e}")
                finally:
                    self.connection = None
        except Exception as e:
            print(f"Предупреждение: ошибка при отключении: {e}")
    
    def commit(self):
        """Подтверждение транзакции"""
        if self.connection:
            self.connection.commit()
    
    def rollback(self):
        """Откат транзакции"""
        if self.connection:
            self.connection.rollback()
    
    def execute_query(self, query: str, params: Optional[Tuple] = None) -> Optional[List[Dict[str, Any]]]:
        """
        Выполнение SQL запроса с возвратом результатов
        
        Args:
            query: SQL запрос
            params: Параметры для запроса (для защиты от SQL инъекций)
            
        Returns:
            List[Dict]: Список словарей с результатами запроса или None при ошибке
        """
        if not self.connection:
            if not self.connect():
                return None
        
        try:
            self.cursor.execute(query, params)
            if self.cursor.description:
                return self.cursor.fetchall()
            return []
        except psycopg2.Error as e:
            print(f"Ошибка выполнения запроса: {e}")
            self.rollback()
            return None
    
    def execute_update(self, query: str, params: Optional[Tuple] = None) -> int:
        """
        Выполнение SQL запроса на изменение данных (INSERT, UPDATE, DELETE)
        
        Args:
            query: SQL запрос
            params: Параметры для запроса
            
        Returns:
            int: Количество затронутых строк или -1 при ошибке
        """
        if not self.connection:
            if not self.connect():
                return -1
        
        try:
            self.cursor.execute(query, params)
            self.commit()
            return self.cursor.rowcount
        except psycopg2.Error as e:
            print(f"Ошибка выполнения обновления: {e}")
            self.rollback()
            return -1
    
    # ==================== CREATE операции ====================
    
    def insert(self, table: str, data: Dict[str, Any]) -> Optional[int]:
        """
        Вставка новой записи в таблицу
        
        Args:
            table: Имя таблицы
            data: Словарь с данными для вставки (ключ - имя столбца, значение - значение)
            
        Returns:
            int: ID вставленной записи (если есть) или None при ошибке
        """
        if not data:
            return None
        
        columns = list(data.keys())
        values = list(data.values())
        placeholders = ', '.join(['%s'] * len(values))
        
        # Используем sql.SQL для безопасного формирования запроса с идентификаторами
        query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING id").format(
            sql.Identifier(table),
            sql.SQL(', ').join(map(sql.Identifier, columns)),
            sql.SQL(placeholders)
        )
        
        try:
            if not self.connection:
                if not self.connect():
                    return None
            
            self.cursor.execute(query, tuple(values))
            self.commit()
            
            result = self.cursor.fetchone()
            if result:
                return result.get('id') if isinstance(result, dict) else result[0]
            return self.cursor.rowcount
        except psycopg2.Error as e:
            print(f"Ошибка при вставке данных: {e}")
            self.rollback()
            return None
    
    def insert_many(self, table: str, data_list: List[Dict[str, Any]]) -> int:
        """
        Массовая вставка записей в таблицу
        
        Args:
            table: Имя таблицы
            data_list: Список словарей с данными для вставки
            
        Returns:
            int: Количество вставленных записей или -1 при ошибке
        """
        if not data_list:
            return 0
        
        # Определяем столбцы из первой записи
        columns = list(data_list[0].keys())
        
        # Формируем значения для всех записей
        values_list = []
        for data in data_list:
            values_list.append([data.get(col) for col in columns])
        
        query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))})"
        
        try:
            if not self.connection:
                if not self.connect():
                    return -1
            
            self.cursor.executemany(query, values_list)
            self.commit()
            return self.cursor.rowcount
        except psycopg2.Error as e:
            print(f"Ошибка при массовой вставке данных: {e}")
            self.rollback()
            return -1
    
    # ==================== READ операции ====================
    
    def select(self, table: str, columns: Optional[List[str]] = None,
               where: Optional[Dict[str, Any]] = None, order_by: Optional[str] = None,
               limit: Optional[int] = None, offset: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Выборка данных из таблицы
        
        Args:
            table: Имя таблицы
            columns: Список столбцов для выборки (None - все столбцы)
            where: Словарь условий WHERE (ключ - имя столбца, значение - значение для сравнения)
            order_by: Поле для сортировки (например, "id DESC")
            limit: Максимальное количество записей
            offset: Смещение для пагинации
            
        Returns:
            List[Dict]: Список словарей с результатами выборки
        """
        # Формирование списка столбцов
        cols = ', '.join(columns) if columns else '*'
        
        # Формирование запроса
        query = f"SELECT {cols} FROM {table}"
        params = []
        
        # Добавление условий WHERE
        if where:
            conditions = []
            for key, value in where.items():
                if isinstance(value, (list, tuple)):
                    placeholders = ', '.join(['%s'] * len(value))
                    conditions.append(f"{key} IN ({placeholders})")
                    params.extend(value)
                else:
                    conditions.append(f"{key} = %s")
                    params.append(value)
            query += " WHERE " + " AND ".join(conditions)
        
        # Добавление сортировки
        if order_by:
            query += f" ORDER BY {order_by}"
        
        # Добавление LIMIT
        if limit:
            query += f" LIMIT {limit}"
        
        # Добавление OFFSET
        if offset:
            query += f" OFFSET {offset}"
        
        result = self.execute_query(query, tuple(params) if params else None)
        return result if result else []
    
    def select_one(self, table: str, columns: Optional[List[str]] = None,
                   where: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Выборка одной записи из таблицы
        
        Args:
            table: Имя таблицы
            columns: Список столбцов для выборки (None - все столбцы)
            where: Словарь условий WHERE
            
        Returns:
            Dict: Словарь с данными записи или None если не найдено
        """
        results = self.select(table, columns, where, limit=1)
        return results[0] if results else None
    
    def select_by_id(self, table: str, record_id: Any, columns: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """
        Выборка записи по ID
        
        Args:
            table: Имя таблицы
            record_id: ID записи
            columns: Список столбцов для выборки (None - все столбцы)
            
        Returns:
            Dict: Словарь с данными записи или None если не найдено
        """
        return self.select_one(table, columns, where={'id': record_id})
    
    # ==================== UPDATE операции ====================
    
    def update(self, table: str, data: Dict[str, Any], where: Dict[str, Any]) -> int:
        """
        Обновление записей в таблице
        
        Args:
            table: Имя таблицы
            data: Словарь с данными для обновления
            where: Словарь условий WHERE для определения обновляемых записей
            
        Returns:
            int: Количество обновленных записей или -1 при ошибке
        """
        if not data:
            return 0
        
        # Формирование SET части
        set_parts = []
        params = []
        for key, value in data.items():
            set_parts.append(f"{key} = %s")
            params.append(value)
        
        # Формирование WHERE части
        where_parts = []
        for key, value in where.items():
            where_parts.append(f"{key} = %s")
            params.append(value)
        
        query = f"UPDATE {table} SET {', '.join(set_parts)} WHERE {' AND '.join(where_parts)}"
        
        return self.execute_update(query, tuple(params))
    
    def update_by_id(self, table: str, record_id: Any, data: Dict[str, Any]) -> int:
        """
        Обновление записи по ID
        
        Args:
            table: Имя таблицы
            record_id: ID записи
            data: Словарь с данными для обновления
            
        Returns:
            int: Количество обновленных записей или -1 при ошибке
        """
        return self.update(table, data, where={'id': record_id})
    
    # ==================== DELETE операции ====================
    
    def delete(self, table: str, where: Dict[str, Any]) -> int:
        """
        Удаление записей из таблицы
        
        Args:
            table: Имя таблицы
            where: Словарь условий WHERE для определения удаляемых записей
            
        Returns:
            int: Количество удаленных записей или -1 при ошибке
        """
        if not where:
            raise ValueError("Условие WHERE обязательно для операции DELETE")
        
        # Формирование WHERE части
        where_parts = []
        params = []
        for key, value in where.items():
            where_parts.append(f"{key} = %s")
            params.append(value)
        
        query = f"DELETE FROM {table} WHERE {' AND '.join(where_parts)}"
        
        return self.execute_update(query, tuple(params))
    
    def delete_by_id(self, table: str, record_id: Any) -> int:
        """
        Удаление записи по ID
        
        Args:
            table: Имя таблицы
            record_id: ID записи
            
        Returns:
            int: Количество удаленных записей или -1 при ошибке
        """
        return self.delete(table, where={'id': record_id})
    
    def delete_all(self, table: str) -> int:
        """
        Удаление всех записей из таблицы
        
        Args:
            table: Имя таблицы
            
        Returns:
            int: Количество удаленных записей или -1 при ошибке
        """
        query = f"DELETE FROM {table}"
        return self.execute_update(query)
    
    # ==================== Дополнительные методы ====================
    
    def count(self, table: str, where: Optional[Dict[str, Any]] = None) -> int:
        """
        Подсчет количества записей в таблице
        
        Args:
            table: Имя таблицы
            where: Словарь условий WHERE (опционально)
            
        Returns:
            int: Количество записей или -1 при ошибке
        """
        query = f"SELECT COUNT(*) as count FROM {table}"
        params = []
        
        if where:
            conditions = []
            for key, value in where.items():
                conditions.append(f"{key} = %s")
                params.append(value)
            query += " WHERE " + " AND ".join(conditions)
        
        result = self.execute_query(query, tuple(params) if params else None)
        if result and len(result) > 0:
            return result[0].get('count', 0) if isinstance(result[0], dict) else result[0][0]
        return -1
    
    def exists(self, table: str, where: Dict[str, Any]) -> bool:
        """
        Проверка существования записи
        
        Args:
            table: Имя таблицы
            where: Словарь условий WHERE
            
        Returns:
            bool: True если запись существует, False в противном случае
        """
        return self.count(table, where) > 0

    # ==================== Модель → таблица ====================

    def create_table_if_not_exists_from_model(self, table_name: str, model_cls: Type[Any]) -> int:
        """
        Создание таблицы по dataclass‑модели, если она ещё не существует.

        Ожидается модель формата, аналогичного `models/user.py` (dataclass с type hints).

        Пример использования:
            from models.user import User, USERS_TABLE_NAME
            with PostgresDriver() as db:
                db.create_table_if_not_exists_from_model(USERS_TABLE_NAME, User)

        Args:
            table_name: Имя таблицы в базе данных (например, "users").
            model_cls: Класс dataclass модели (например, User).

        Returns:
            int: Результат выполнения SQL (количество затронутых строк или -1 при ошибке).
        """
        annotations = get_type_hints(model_cls)
        if not annotations:
            raise ValueError("У переданной модели нет type hints, нечем описывать таблицу")

        columns_definitions = []

        for field_name, field_type in annotations.items():
            # Первичный ключ id
            if field_name == "id":
                columns_definitions.append("id SERIAL PRIMARY KEY")
                continue

            sql_type = "TEXT"

            # Простейшее сопоставление Python типов с типами PostgreSQL
            origin = getattr(field_type, "__origin__", None)
            args = getattr(field_type, "__args__", ())

            # Обработка Optional[...] (Union[..., NoneType])
            if origin is getattr(__import__("typing"), "Union", None) and type(None) in args:
                inner_type = [t for t in args if t is not type(None)][0]
            else:
                inner_type = field_type

            if inner_type is int:
                sql_type = "INTEGER"
            elif inner_type is str:
                sql_type = "VARCHAR(255)"
            elif inner_type is bool:
                sql_type = "BOOLEAN"
            elif inner_type is getattr(__import__("datetime"), "datetime"):
                sql_type = "TIMESTAMP"

            columns_definitions.append(f"{field_name} {sql_type}")

        if not columns_definitions:
            raise ValueError("Не удалось сформировать описание полей таблицы")

        columns_sql = ", ".join(columns_definitions)
        query = f"CREATE TABLE IF NOT EXISTS {table_name} ({columns_sql})"

        # Используем execute_update, т.к. это DDL‑запрос
        return self.execute_update(query)

    def execute_raw(self, query: str, params: Optional[Tuple] = None) -> Optional[List[Dict[str, Any]]]:
        """
        Выполнение произвольного SQL запроса
        
        Args:
            query: SQL запрос
            params: Параметры для запроса
            
        Returns:
            List[Dict]: Результаты запроса или None при ошибке
        """
        return self.execute_query(query, params)
    
    def get_connection_info(self) -> Dict[str, str]:
        """
        Получение информации о текущем подключении
        
        Returns:
            Dict: Информация о подключении
        """
        if not self.connection:
            return {}
        
        info = {
            'host': self.config['host'],
            'port': self.config['port'],
            'database': self.config['database'],
            'user': self.config['user']
        }
        
        # Получение дополнительной информации
        result = self.execute_query("SELECT version(), current_database(), current_user")
        if result:
            info['version'] = result[0].get('version', '')
            info['current_database'] = result[0].get('current_database', '')
            info['current_user'] = result[0].get('current_user', '')
        
        return info
    
    # ==================== Контекстный менеджер ====================
    
    def __enter__(self):
        """Вход в контекстный менеджер"""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Выход из контекстного менеджера"""
        self.disconnect()
        return False
    
    def close(self):
        """Закрытие всех соединений и пула"""
        self.disconnect()
        if self.connection_pool:
            self.connection_pool.closeall()
            self.connection_pool = None

