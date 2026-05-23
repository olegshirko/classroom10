# Задание: Middleware и зависимости (Depends)

## Проблема

Сейчас авторизация повторяется в каждом эндпоинте:

```python
@app.get("/stats")
def get_stats(authorization: Optional[str] = Header(None)):
    require_admin(get_user_from_token(authorization))
    ...
```

Это дублирование кода. А ещё нет логирования запросов и мониторинга.

## Часть 1: Middleware для логирования и метрик

### Что такое Middleware?

Middleware — это функция, которая выполняется **до** и **после** каждого запроса:

```
Запрос → Middleware → Эндпоинт → Middleware → Ответ
```

### Что нужно сделать

Создай middleware, который:
1. **Логирует** каждый запрос (метод, путь, статус-код, время выполнения)
2. **Считает** количество запросов на каждый эндпоинт
3. **Замеряет** среднее время ответа

```python
import time
import logging
from fastapi import Request

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(message)s")
logger = logging.getLogger("shop-api")

# Хранилище метрик
request_count: dict[str, int] = {}
request_latencies: dict[str, list[float]] = {}

class MetricsMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"]
        method = scope.get("method", "UNKNOWN")
        key = f"{method} {path}"

        # Считаем запросы
        request_count[key] = request_count.get(key, 0) + 1

        # Замеряем время
        start = time.time()
        logger.info(f"{method} {path} — start")

        # Перехватываем ответ
        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                elapsed = round(time.time() - start, 4)
                status = message.get("status", 0)
                logger.info(f"{method} {path} — {status} ({elapsed}s)")

                if key not in request_latencies:
                    request_latencies[key] = []
                request_latencies[key].append(elapsed)

            await send(message)

        await self.app(scope, receive, send_wrapper)

# Подключаем middleware
app.add_middleware(MetricsMiddleware)
```

### Эндпоинт для мониторинга

```python
@app.get("/metrics")
def get_metrics(authorization: Optional[str] = Header(None)):
    require_admin(get_user_from_token(authorization))
    result = {}
    for key, count in request_count.items():
        latencies = request_latencies.get(key, [])
        avg_latency = round(sum(latencies) / len(latencies), 4) if latencies else 0
        result[key] = {
            "count": count,
            "avg_latency_sec": avg_latency,
        }
    return result
```

## Часть 2: FastAPI зависимости (Depends)

### Что такое Depends?

`Depends` позволяет вынести общую логику в отдельную функцию и переиспользовать:

```python
from fastapi import Depends

def get_current_user_dep(authorization: Optional[str] = Header(None)) -> UserInDB:
    """Извлекаем пользователя из заголовка."""
    user = get_user_from_token(authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Authorization required")
    return user

def require_admin_dep(user: UserInDB = Depends(get_current_user_dep)) -> UserInDB:
    """Проверяем что пользователь — админ."""
    if "admin" not in user.roles:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
```

### Использование

```python
# Было
@app.get("/stats")
def get_stats(authorization: Optional[str] = Header(None)):
    require_admin(get_user_from_token(authorization))
    ...

# Станет (можно использовать в новых эндпоинтах)
@app.get("/stats")
def get_stats(user: UserInDB = Depends(require_admin_dep)):
    ...
```

## Критерии приёма

- [ ] Middleware добавлен в приложение
- [ ] Каждый запрос логируется в консоль
- [ ] `GET /metrics` возвращает количество запросов и среднее время
- [ ] `GET /metrics` требует прав админа
- [ ] Созданы зависимости `get_current_user_dep` и `require_admin_dep`
- [ ] Написаны тесты на middleware (минимум 2)

## Что даёт этот подход?

| Было | Стало |
|------|-------|
| Код авторизации в каждом ручке | Одна зависимость на все ручки |
| Нет логирования | Каждый запрос записан в лог |
| Неизвестно что медленно | Метрики с замером времени |
| Нельзя отладить | Видно статус-коды и latency |
