# Задание: Хэширование паролей

## Проблема

Сейчас пароли хранятся в открытом виде:

```python
users_db = {
    1: UserInDB(id=1, name="Админ", email="admin@shop.com", password="admin123", roles={"admin"}),
}
```

Если злоумышленник получит доступ к БД — он увидит все пароли. Это критическая уязвимость.

## Что нужно сделать

### 1. Установить зависимости

```bash
pip install passlib[bcrypt] bcrypt
```

### 2. Настроить хэширование

```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
```

### 3. Хэшировать пароли при создании

```python
# Было
password = "mysecret"

# Станет
hashed_password = pwd_context.hash("mysecret")
# → '$2b$12$EixZxYK...'
```

### 4. Проверять пароли при логине

```python
# Было
if user.password == login_req.password:
    return {"access_token": user.email}

# Станет
if pwd_context.verify(login_req.password, user.password):
    return {"access_token": user.email}
```

### 5. Обновить начальные данные

```python
users_db = {
    1: UserInDB(
        id=1,
        name="Админ",
        email="admin@shop.com",
        password=pwd_context.hash("admin123"),  # хэш вместо plaintext
        roles={"admin"}
    ),
}
```

### 6. Обновить POST /users

При создании нового пользователя — хэшируй пароль перед сохранением:

```python
@app.post("/users")
def create_user(user: User):
    hashed = pwd_context.hash(user.password)
    new_user = UserInDB(..., password=hashed, ...)
    ...
```

## Критерии приёма

- [ ] `passlib[bcrypt]` добавлен в `requirements.txt`
- [ ] Начальные пароли хэшированы через `pwd_context.hash()`
- [ ] `POST /users` хэширует пароль перед сохранением
- [ ] `POST /login` использует `pwd_context.verify()` вместо `==`
- [ ] Тест `test_login_admin` проходит (логин с plaintext паролем работает)
- [ ] Пароль в БД не совпадает с оригиналом (проверка в тесте)

## Почему bcrypt?

- **Медленный** — это хорошо! Злоумышленник не сможет быстро перебрать пароли
- **Соль** — каждый хэш уникаен, даже для одинаковых паролей
- **Стандарт** — используется в production по всему миру

## Полезные команды

```python
# Создать хэш
hashed = pwd_context.hash("mysecret")

# Проверить пароль
pwd_context.verify("mysecret", hashed)  # True или False
```
