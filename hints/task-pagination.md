# Задание: Пагинация и сортировка

## Проблема

Сейчас `GET /items` возвращает все товары сразу. Если товаров 10 000 — это медленно и неудобно.

## Что нужно сделать

### 1. Пагинация

Добавь параметры `page` и `limit`:

```
GET /items?page=1&limit=10
```

**Логика:**

```python
def list_items(page: int = None, limit: int = None):
    items = list(db.values())

    if page is not None and limit is not None:
        start = (page - 1) * limit
        end = start + limit
        items = items[start:end]  # срез списка

    return items
```

**Валидация:**
- `page < 1` → 400 Bad Request
- `limit < 1` → 400 Bad Request

### 2. Сортировка

Добавь параметры `sort` и `order`:

```
GET /items?sort=price&order=desc
```

**Логика:**

```python
def list_items(sort: str = None, order: str = None):
    items = list(db.values())

    if sort:
        reverse = order == "desc"
        if sort == "price":
            items.sort(key=lambda x: x.price, reverse=reverse)
        elif sort == "name":
            items.sort(key=lambda x: x.name.lower(), reverse=reverse)
        elif sort == "category":
            items.sort(key=lambda x: x.category.lower(), reverse=reverse)
        else:
            raise HTTPException(status_code=400, detail="Invalid sort field")

    return items
```

**Допустимые поля сортировки:** `price`, `name`, `category`
**Направление:** `asc` (по возрастанию), `desc` (по убыванию)

### 3. Комбинация

Пагинация и сортировка должны работать вместе:

```
GET /items?category=Ноутбуки&sort=price&order=asc&page=1&limit=5
```

Порядок операций:
1. Фильтрация (category)
2. Сортировка (sort + order)
3. Пагинация (page + limit)

## Критерии приёма

- [ ] `GET /items?page=1&limit=2` возвращает 2 товара
- [ ] `GET /items?page=100&limit=2` возвращает пустой список
- [ ] `GET /items?sort=price&order=desc` — самый дорогой первый
- [ ] `GET /items?sort=invalid` → 400
- [ ] Фильтрация + сортировка + пагинация работают вместе

## Подсказки

```python
# Срез списка для пагинации
items = ["a", "b", "c", "d", "e"]
page, limit = 2, 2
start = (page - 1) * limit  # 2
end = start + limit          # 4
items[start:end]             # ["c", "d"]

# Сортировка
items.sort(key=lambda x: x.price, reverse=True)  # по убыванию цены
items.sort(key=lambda x: x.name.lower())         # по имени, без учёта регистра
```
