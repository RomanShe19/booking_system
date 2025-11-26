# PostgreSQL Driver - Инструкция по использованию

Драйвер для работы с базой данных PostgreSQL с поддержкой полного набора CRUD операций.

## Содержание

1. [Установка](#установка)
2. [Настройка](#настройка)
3. [Быстрый старт](#быстрый-старт)
4. [Подключение к базе данных](#подключение-к-базе-данных)
5. [CRUD операции](#crud-операции)
6. [Дополнительные методы](#дополнительные-методы)
7. [Примеры использования](#примеры-использования)
8. [Обработка ошибок](#обработка-ошибок)

## Установка

Установите необходимые зависимости:

```bash
pip install -r requirements.txt
```

Зависимости:
- `psycopg2-binary` - драйвер PostgreSQL для Python
- `python-dotenv` - загрузка переменных окружения из `.env` файла

## Настройка

1. Создайте файл `.env` на основе `.envexample`:

```bash
cp .envexample .env
```

2. Отредактируйте файл `.env` и укажите параметры подключения:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=your_database_name
DB_USER=your_username
DB_PASSWORD=your_password
```

## Быстрый старт

### Использование с контекстным менеджером (рекомендуется)

```python
from postgres_driver import PostgresDriver

with PostgresDriver() as db:
    # Ваш код здесь
    users = db.select('users', limit=10)
    print(users)
```

### Использование без контекстного менеджера

```python
from postgres_driver import PostgresDriver

db = PostgresDriver()
try:
    if db.connect():
        # Ваш код здесь
        users = db.select('users', limit=10)
        print(users)
finally:
    db.disconnect()
```

## Подключение к базе данных

### Способ 1: Использование переменных окружения (рекомендуется)

Драйвер автоматически загружает параметры подключения из файла `.env`:

```python
from postgres_driver import PostgresDriver

db = PostgresDriver()  # Параметры загружаются из .env
```

### Способ 2: Явное указание параметров

```python
from postgres_driver import PostgresDriver

db = PostgresDriver(
    host='localhost',
    port='5432',
    database='my_database',
    user='postgres',
    password='password'
)
```

### Параметры подключения

- `host` - адрес сервера PostgreSQL (по умолчанию: `localhost`)
- `port` - порт сервера (по умолчанию: `5432`)
- `database` - имя базы данных (по умолчанию: `postgres`)
- `user` - имя пользователя (по умолчанию: `postgres`)
- `password` - пароль пользователя (по умолчанию: `password`)
- `minconn` - минимальное количество соединений в пуле (по умолчанию: `1`)
- `maxconn` - максимальное количество соединений в пуле (по умолчанию: `10`)

## CRUD операции

### CREATE - Создание записей

#### Вставка одной записи

```python
new_user = {
    'name': 'Иван Иванов',
    'email': 'ivan@example.com',
    'age': 30
}

record_id = db.insert('users', new_user)
print(f"Создана запись с ID: {record_id}")
```

#### Массовая вставка записей

```python
users = [
    {'name': 'Иван', 'email': 'ivan@example.com', 'age': 30},
    {'name': 'Мария', 'email': 'maria@example.com', 'age': 25},
    {'name': 'Петр', 'email': 'petr@example.com', 'age': 35}
]

count = db.insert_many('users', users)
print(f"Вставлено записей: {count}")
```

### READ - Чтение записей

#### Выборка всех записей с условиями

```python
# Выборка всех записей
users = db.select('users')

# Выборка с условиями
users = db.select('users', where={'age': 30})

# Выборка определенных столбцов
users = db.select('users', columns=['id', 'name', 'email'])

# Выборка с сортировкой
users = db.select('users', order_by='name ASC')

# Выборка с лимитом и смещением (пагинация)
users = db.select('users', limit=10, offset=0)

# Комбинированный пример
users = db.select(
    'users',
    columns=['id', 'name', 'email'],
    where={'age': 30},
    order_by='name ASC',
    limit=10,
    offset=0
)
```

#### Выборка одной записи

```python
# Выборка по условиям
user = db.select_one('users', where={'email': 'ivan@example.com'})

# Выборка по ID
user = db.select_by_id('users', user_id=1)
```

### UPDATE - Обновление записей

#### Обновление по условиям

```python
updated = db.update(
    'users',
    data={'age': 31},
    where={'email': 'ivan@example.com'}
)
print(f"Обновлено записей: {updated}")
```

#### Обновление по ID

```python
updated = db.update_by_id('users', user_id=1, data={'age': 31})
print(f"Обновлено записей: {updated}")
```

### DELETE - Удаление записей

#### Удаление по условиям

```python
deleted = db.delete('users', where={'email': 'ivan@example.com'})
print(f"Удалено записей: {deleted}")
```

#### Удаление по ID

```python
deleted = db.delete_by_id('users', user_id=1)
print(f"Удалено записей: {deleted}")
```

#### Удаление всех записей

```python
deleted = db.delete_all('users')
print(f"Удалено записей: {deleted}")
```

**⚠️ Внимание:** Будьте осторожны с методом `delete_all()` - он удаляет все записи из таблицы!

## Дополнительные методы

### Подсчет записей

```python
# Подсчет всех записей
total = db.count('users')

# Подсчет с условиями
count = db.count('users', where={'age': 30})
```

### Проверка существования записи

```python
exists = db.exists('users', where={'email': 'ivan@example.com'})
if exists:
    print("Пользователь существует")
```

### Выполнение произвольного SQL запроса

```python
result = db.execute_raw(
    "SELECT * FROM users WHERE age > %s",
    params=(25,)
)
```

### Получение информации о подключении

```python
info = db.get_connection_info()
print(f"База данных: {info['current_database']}")
print(f"Пользователь: {info['current_user']}")
print(f"Версия PostgreSQL: {info['version']}")
```

### Управление транзакциями

```python
db = PostgresDriver()
try:
    db.connect()
    
    # Выполнение операций
    db.insert('users', {'name': 'User 1'})
    db.insert('users', {'name': 'User 2'})
    
    # Подтверждение транзакции
    db.commit()
    
except Exception as e:
    # Откат транзакции при ошибке
    db.rollback()
    print(f"Ошибка: {e}")
finally:
    db.disconnect()
```

## Примеры использования

### Пример 1: Простая работа с пользователями

```python
from postgres_driver import PostgresDriver

with PostgresDriver() as db:
    # Создание пользователя
    user_id = db.insert('users', {
        'name': 'Иван Иванов',
        'email': 'ivan@example.com',
        'age': 30
    })
    
    # Чтение пользователя
    user = db.select_by_id('users', user_id)
    print(f"Пользователь: {user}")
    
    # Обновление пользователя
    db.update_by_id('users', user_id, {'age': 31})
    
    # Удаление пользователя
    db.delete_by_id('users', user_id)
```

### Пример 2: Пагинация

```python
from postgres_driver import PostgresDriver

def get_users_page(page: int, page_size: int = 10):
    with PostgresDriver() as db:
        offset = (page - 1) * page_size
        users = db.select(
            'users',
            order_by='id ASC',
            limit=page_size,
            offset=offset
        )
        return users

# Получить первую страницу
users_page_1 = get_users_page(1, 10)
```

### Пример 3: Поиск и фильтрация

```python
from postgres_driver import PostgresDriver

with PostgresDriver() as db:
    # Поиск пользователей по возрасту
    young_users = db.select('users', where={'age': 25})
    
    # Поиск с несколькими условиями (все условия объединяются через AND)
    specific_users = db.select('users', where={
        'age': 30,
        'email': 'ivan@example.com'
    })
```

## Обработка ошибок

Драйвер обрабатывает следующие типы ошибок:

- `psycopg2.OperationalError` - ошибки подключения
- `psycopg2.Error` - ошибки базы данных
- `UnicodeDecodeError` - ошибки кодировки
- Общие исключения

Пример обработки ошибок:

```python
from postgres_driver import PostgresDriver

db = PostgresDriver()

try:
    if db.connect():
        # Ваш код
        users = db.select('users')
except Exception as e:
    print(f"Произошла ошибка: {e}")
    db.rollback()
finally:
    db.disconnect()
```

## Особенности

- ✅ Автоматическое управление подключением
- ✅ Поддержка пула соединений
- ✅ Безопасность от SQL-инъекций (параметризованные запросы)
- ✅ Обработка ошибок кодировки
- ✅ Поддержка транзакций
- ✅ Удобный интерфейс для CRUD операций
- ✅ Контекстный менеджер для автоматического закрытия соединения

## Требования

- Python 3.7+
- PostgreSQL 9.0+
- psycopg2-binary
- python-dotenv

## Лицензия

Этот драйвер предоставляется "как есть" для использования в ваших проектах.

