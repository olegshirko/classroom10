# Практическая работа: Middleware, безопасность и мониторинг

Улучшаем REST API для магазина Apple-техники: добавляем хэширование паролей, пагинацию, сортировку, middleware и мониторинг.

---

## Структура проекта

```
classroom7/
├── main.py          # API - здесь весь твой код
├── Dockerfile       # описание образа
├── requirements.txt # зависимости
├── tests/           # тесты
│   └── test_main.py
└── hints/           # шпаргалки
    ├── dict.md
    ├── types.md
    ├── task-passwords.md      # хэширование паролей
    ├── task-pagination.md     # пагинация + сортировка
    └── task-middleware.md     # middleware + Depends
```

---

## Часть 1: Хэширование паролей

### Зачем

Сейчас пароли хранятся в открытом виде. Если кто-то получит доступ к данным — увидит все пароли. Это критическая уязвимость.

### Что нужно сделать

1. Установить `passlib[bcrypt]` и `bcrypt`
2. Создать `CryptContext` для хэширования
3. Обновить начальные данные — хэшировать пароли через `pwd_context.hash()`
4. Обновить `POST /users` — хэшировать пароль при создании пользователя
5. Обновить `POST /login` — использовать `pwd_context.verify()` вместо `==`

### Критерии

- [ ] Пароли в `users_db` хэшированы
- [ ] `POST /users` сохраняет хэш, а не plaintext
- [ ] `POST /login` работает с хэшированными паролями
- [ ] Старые тесты на логин проходят (admin123 / user123)
- [ ] Новый тест: пароль в БД не совпадает с оригиналом

📖 **Шпаргалка:** `hints/task-passwords.md`

---

## Часть 2: Пагинация и сортировка

### Зачем

`GET /items` возвращает все товары сразу. При большом количестве товаров это медленно и неудобно.

### Что нужно сделать

#### Пагинация

Добавить параметры `page` и `limit` в `GET /items`:

```
GET /items?page=1&limit=10
```

- `page < 1` → 400
- `limit < 1` → 400
- Без параметров — возвращать всё (обратная совместимость)

#### Сортировка

Добавить параметры `sort` и `order`:

```
GET /items?sort=price&order=desc
```

- Поля: `price`, `name`, `category`
- Направление: `asc`, `desc` (по умолчанию `asc`)
- Неизвестное поле → 400

#### Комбинация

Фильтрация → Сортировка → Пагинация:

```
GET /items?category=Ноутбуки&sort=price&order=asc&page=1&limit=5
```

### Критерии

- [ ] `GET /items?page=1&limit=2` возвращает 2 товара
- [ ] `GET /items?sort=price&order=desc` — самый дорогой первый
- [ ] Фильтрация + сортировка + пагинация работают вместе
- [ ] Написаны тесты (минимум 4)

📖 **Шпаргалка:** `hints/task-pagination.md`

---

## Часть 3: Middleware и мониторинг

### Зачем

Нет логирования запросов, неизвестно какие эндпоинты медленные, нет метрик.

### Что нужно сделать

#### Middleware

Создать класс `MetricsMiddleware`, который:
1. Логирует каждый запрос (метод, путь, статус-код, время)
2. Считает количество запросов на эндпоинт
3. Замеряет среднее время ответа

```python
import time
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")
logger = logging.getLogger("shop-api")

request_count: dict[str, int] = {}
request_latencies: dict[str, list[float]] = {}

class MetricsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        # ... логирование + метрики
        await self.app(scope, receive, send_wrapper)

app.add_middleware(MetricsMiddleware)
```

#### Эндпоинт /metrics

```
GET /metrics
```

Возвращает:
```json
{
  "GET /items": {"count": 15, "avg_latency_sec": 0.0012},
  "POST /items": {"count": 3, "avg_latency_sec": 0.0034}
}
```

Требует прав админа.

### Критерии

- [ ] Middleware логирует запросы в консоль
- [ ] `request_count` увеличивается при запросах
- [ ] `GET /metrics` возвращает метрики
- [ ] `GET /metrics` требует прав админа
- [ ] Написаны тесты (минимум 2)

📖 **Шпаргалка:** `hints/task-middleware.md`

---

## Часть 4: Зависимости (Depends)

### Зачем

Код авторизации дублируется в каждом эндпоинте.

### Что нужно сделать

Создать переиспользуемые зависимости:

```python
from fastapi import Depends

def get_current_user_dep(authorization: Optional[str] = Header(None)) -> UserInDB:
    user = get_user_from_token(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Authorization required")
    return user

def require_admin_dep(user: UserInDB = Depends(get_current_user_dep)) -> UserInDB:
    if "admin" not in user.roles:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
```

Использовать в эндпоинтах:

```python
@app.get("/stats")
def get_stats(user: UserInDB = Depends(require_admin_dep)):
    ...
```

### Критерии

- [ ] Создана `get_current_user_dep`
- [ ] Создана `require_admin_dep`
- [ ] Зависимости работают (старые тесты проходят)
- [ ] Написаны тесты на зависимости (минимум 2)

📖 **Шпаргалка:** `hints/task-middleware.md`

---

## Критерии приёма работы (чек-лист)

**Часть 1 (хэширование):**
- [ ] `passlib[bcrypt]` в `requirements.txt`
- [ ] Пароли хэшированы при создании и в начальных данных
- [ ] `POST /login` использует `pwd_context.verify()`
- [ ] Старые тесты проходят

**Часть 2 (пагинация + сортировка):**
- [ ] `GET /items?page=&limit=` работает
- [ ] `GET /items?sort=&order=` работает
- [ ] Комбинация с фильтрацией
- [ ] Тесты написаны

**Часть 3 (middleware + мониторинг):**
- [ ] Middleware логирует запросы
- [ ] `GET /metrics` возвращает метрики
- [ ] Требует прав админа
- [ ] Тесты написаны

**Часть 4 (зависимости):**
- [ ] `get_current_user_dep` и `require_admin_dep` созданы
- [ ] Работают корректно
- [ ] Тесты написаны

---

## Запуск

```bash
# Создать виртуальное окружение
python -m venv .venv
source .venv/bin/activate

# Установить зависимости
pip install -r requirements.txt

# Запустить
uvicorn main:app --reload
```

После запуска:
- `http://localhost:8000/items` — товары
- `http://localhost:8000/items?page=1&limit=2&sort=price&order=asc` — с пагинацией и сортировкой
- `http://localhost:8000/metrics` — метрики (нужен admin)

### Запуск тестов

```bash
pytest tests/test_main.py -v
```
