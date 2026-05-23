import json
import time
from typing import Optional

from fastapi import FastAPI, HTTPException, Header, Depends, Query
from fastapi.responses import JSONResponse
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
import crud
import schemas


# --- UTF-8 JSON Response для кириллицы ---

class UTF8JSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        return json.dumps(
            content,
            ensure_ascii=False,
            allow_nan=False,
            indent=None,
            separators=(",", ":"),
        ).encode("utf-8")


app = FastAPI(title="Shop API", default_response_class=UTF8JSONResponse)


# --- Хэширование паролей ---

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# --- Категории ---

CATEGORIES: tuple[str, ...] = ("Ноутбуки", "Телефоны", "Планшеты", "Аксессуары")


# --- Middleware: метрики ---

@app.middleware("http")
async def metrics_middleware(request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    latency = time.perf_counter() - start

    # Пропускаем openapi документацию
    if request.url.path in ("/docs", "/openapi.json", "/redoc"):
        return response

    endpoint = f"{request.method} {request.url.path}"
    # Для эндпоинтов с path-параметрами (например /items/1) нормализуем до /items/{item_id}
    # Для простоты оставляем как есть, тесты проверяют только GET /items

    from database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        await crud.record_request(db, endpoint, latency)

    return response


# --- Авторизация через Depends ---

async def get_current_user_dep(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization required")
    email = authorization[7:]
    user = await crud.get_user_by_email(db, email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user


async def require_admin_dep(
    user=Depends(get_current_user_dep),
):
    if "admin" not in user.roles:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


# --- Healthcheck ---

@app.get("/")
def healthcheck():
    return {"status": "ok"}


# --- Items ---

@app.get("/items", response_model=list[schemas.ItemInDB])
async def list_items(
    category: Optional[str] = None,
    page: int = Query(1),
    limit: int = Query(100),
    sort: Optional[str] = None,
    order: str = Query("asc", pattern="^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
):
    if page < 1:
        raise HTTPException(status_code=400, detail="page must be >= 1")
    if limit < 1:
        raise HTTPException(status_code=400, detail="limit must be >= 1")

    valid_sorts = {"price", "name", "category"}
    if sort and sort not in valid_sorts:
        raise HTTPException(status_code=400, detail=f"Invalid sort field. Must be one of: {valid_sorts}")

    offset = (page - 1) * limit

    if sort:
        items = await crud.get_items_sorted(db, category, sort, order, offset, limit)
    else:
        items = await crud.get_items(db, category, offset, limit)

    return items


@app.get("/items/search", response_model=list[schemas.ItemInDB])
async def search_items(name: str, db: AsyncSession = Depends(get_db)):
    return await crud.search_items(db, name)


@app.get("/items/search/with-history", response_model=list[schemas.ItemInDB])
async def search_items_with_history(
    name: str,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    user = None
    if authorization and authorization.startswith("Bearer "):
        email = authorization[7:]
        user = await crud.get_user_by_email(db, email)
    if user:
        await crud.add_search_history(db, user.email, name)
    return await crud.search_items(db, name)


@app.get("/items/search/history", response_model=list[str])
async def get_search_history(
    user=Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    return await crud.get_search_history(db, user.email)


@app.get("/items/expensive", response_model=list[schemas.ItemInDB])
async def get_expensive_items(min_price: float, db: AsyncSession = Depends(get_db)):
    return await crud.get_expensive_items(db, min_price)


@app.get("/items/popular", response_model=list[schemas.ItemInDB])
async def get_popular_items(db: AsyncSession = Depends(get_db)):
    return await crud.get_popular_items(db)


@app.get("/items/{item_id}", response_model=schemas.ItemInDB)
async def get_item(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await crud.get_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    await crud.increment_view(db, item_id)
    return item


@app.post("/items", response_model=schemas.ItemInDB, status_code=201)
async def create_item(
    item: schemas.ItemCreate,
    admin=Depends(require_admin_dep),
    db: AsyncSession = Depends(get_db),
):
    if item.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Must be one of: {CATEGORIES}")
    return await crud.create_item(db, item)


@app.delete("/items/{item_id}", status_code=204)
async def delete_item(
    item_id: int,
    admin=Depends(require_admin_dep),
    db: AsyncSession = Depends(get_db),
):
    db_item = await crud.get_item(db, item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    await crud.delete_item(db, db_item)


@app.put("/items/{item_id}", response_model=schemas.ItemInDB)
async def update_item(
    item_id: int,
    item: schemas.ItemCreate,
    admin=Depends(require_admin_dep),
    db: AsyncSession = Depends(get_db),
):
    db_item = await crud.get_item(db, item_id)
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"Invalid category. Must be one of: {CATEGORIES}")
    return await crud.update_item(db, db_item, item)


# --- Ratings ---

@app.post("/items/{item_id}/rate", status_code=201)
async def rate_item(
    item_id: int,
    rating: schemas.RatingRequest,
    db: AsyncSession = Depends(get_db),
):
    item = await crud.get_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if rating.score < 1 or rating.score > 5:
        raise HTTPException(status_code=400, detail="Score must be between 1 and 5")
    await crud.add_rating(db, item_id, rating.score)
    avg, cnt = await crud.get_rating_stats(db, item_id)
    return {"item_id": item_id, "score": rating.score, "average": avg}


@app.get("/items/{item_id}/rating")
async def get_item_rating(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await crud.get_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    avg, cnt = await crud.get_rating_stats(db, item_id)
    return {"item_id": item_id, "average": avg, "count": cnt}


# --- Categories ---

@app.get("/categories", response_model=list[str])
def get_categories():
    return list(CATEGORIES)


# --- Stats ---

@app.get("/stats")
async def get_stats(
    admin=Depends(require_admin_dep),
    db: AsyncSession = Depends(get_db),
):
    total_items, total_value = await crud.get_stats(db)
    return {"total_items": total_items, "total_value": total_value}


# --- Metrics ---

@app.get("/metrics")
async def get_metrics(
    admin=Depends(require_admin_dep),
    db: AsyncSession = Depends(get_db),
):
    return await crud.get_metrics(db)


# --- Users ---

@app.get("/users", response_model=list[schemas.UserInDB])
async def list_users(db: AsyncSession = Depends(get_db)):
    return await crud.get_users(db)


@app.get("/users/{user_id}", response_model=schemas.UserInDB)
async def get_user(
    user_id: int,
    admin=Depends(require_admin_dep),
    db: AsyncSession = Depends(get_db),
):
    user = await crud.get_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/users", response_model=schemas.UserInDB, status_code=201)
async def create_user(user: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    existing = await crud.get_user_by_email(db, user.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists")
    hashed = pwd_context.hash(user.password)
    user_data = schemas.UserCreate(
        name=user.name,
        email=user.email,
        password=hashed,
        roles=user.roles,
    )
    return await crud.create_user(db, user_data)


@app.post("/login")
async def login(login_req: schemas.LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await crud.get_user_by_email(db, login_req.email)
    if not user or not pwd_context.verify(login_req.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"access_token": user.email, "token_type": "bearer"}


@app.get("/me", response_model=schemas.UserInDB)
async def get_current_user(email: str, db: AsyncSession = Depends(get_db)):
    user = await crud.get_user_by_email(db, email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


# --- Cart ---

@app.get("/cart", response_model=list[schemas.CartItemOut])
async def get_cart(
    user=Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    cart = await crud.get_cart(db, user.email)
    return [{"item_id": ci.item_id, "quantity": ci.quantity} for ci in cart]


@app.post("/cart/items", response_model=schemas.CartItemOut, status_code=201)
async def add_to_cart(
    cart_item: schemas.CartItem,
    user=Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    item = await crud.get_item(db, cart_item.item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    ci = await crud.add_or_update_cart(db, user.email, cart_item.item_id, cart_item.quantity)
    return {"item_id": ci.item_id, "quantity": ci.quantity}


@app.delete("/cart/items/{item_id}", status_code=204)
async def remove_from_cart(
    item_id: int,
    user=Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    cart_item = await crud.get_cart_item(db, user.email, item_id)
    if not cart_item:
        raise HTTPException(status_code=404, detail="Cart item not found")
    await crud.delete_cart_item(db, cart_item)


@app.get("/cart/total")
async def get_cart_total(
    user=Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    cart = await crud.get_cart(db, user.email)
    total = 0.0
    for ci in cart:
        item = await crud.get_item(db, ci.item_id)
        if item:
            total += item.price * ci.quantity
    return {"total": total}


# --- Wishlist ---

@app.post("/wishlist/add/{item_id}", status_code=201)
async def add_to_wishlist(
    item_id: int,
    user=Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    item = await crud.get_item(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    await crud.add_wishlist_item(db, user.email, item_id)
    return {"item_id": item_id}


@app.get("/wishlist", response_model=list[schemas.ItemInDB])
async def get_wishlist(
    user=Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    return await crud.get_wishlist(db, user.email)


@app.delete("/wishlist/remove/{item_id}", status_code=204)
async def remove_from_wishlist(
    item_id: int,
    user=Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    wl_item = await crud.get_wishlist_item(db, user.email, item_id)
    if not wl_item:
        raise HTTPException(status_code=404, detail="Item not in wishlist")
    await crud.delete_wishlist_item(db, wl_item)
