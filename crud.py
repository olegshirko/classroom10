from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

import models
import schemas


# --- Items ---

async def get_items(db: AsyncSession, category: str | None = None, offset: int = 0, limit: int = 100):
    query = select(models.Item)
    if category:
        query = query.where(models.Item.category == category)
    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_items_all(db: AsyncSession):
    result = await db.execute(select(models.Item))
    return result.scalars().all()


async def get_item(db: AsyncSession, item_id: int):
    result = await db.execute(select(models.Item).where(models.Item.id == item_id))
    return result.scalar_one_or_none()


async def create_item(db: AsyncSession, item: schemas.ItemCreate):
    db_item = models.Item(name=item.name, price=item.price, category=item.category)
    db.add(db_item)
    await db.commit()
    await db.refresh(db_item)
    return db_item


async def update_item(db: AsyncSession, db_item: models.Item, item: schemas.ItemCreate):
    db_item.name = item.name
    db_item.price = item.price
    db_item.category = item.category
    await db.commit()
    await db.refresh(db_item)
    return db_item


async def delete_item(db: AsyncSession, db_item: models.Item):
    await db.delete(db_item)
    await db.commit()


async def search_items(db: AsyncSession, name: str):
    result = await db.execute(
        select(models.Item).where(func.lower(models.Item.name).like(f"%{name.lower()}%"))
    )
    return result.scalars().all()


async def get_expensive_items(db: AsyncSession, min_price: float):
    result = await db.execute(select(models.Item).where(models.Item.price >= min_price))
    return result.scalars().all()


async def get_items_sorted(db: AsyncSession, category: str | None, sort_field: str, order: str, offset: int, limit: int):
    column = getattr(models.Item, sort_field)
    if order == "desc":
        column = column.desc()
    query = select(models.Item)
    if category:
        query = query.where(models.Item.category == category)
    query = query.order_by(column).offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


# --- Users ---

async def get_user(db: AsyncSession, user_id: int):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    return result.scalar_one_or_none()


async def get_user_by_email(db: AsyncSession, email: str):
    result = await db.execute(select(models.User).where(models.User.email == email))
    return result.scalar_one_or_none()


async def get_users(db: AsyncSession):
    result = await db.execute(select(models.User))
    return result.scalars().all()


async def create_user(db: AsyncSession, user: schemas.UserCreate):
    db_user = models.User(
        name=user.name,
        email=user.email,
        password=user.password,
        roles=user.roles,
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


# --- Ratings ---

async def add_rating(db: AsyncSession, item_id: int, score: int):
    db_rating = models.Rating(item_id=item_id, score=score)
    db.add(db_rating)
    await db.commit()
    await db.refresh(db_rating)
    return db_rating


async def get_rating_stats(db: AsyncSession, item_id: int):
    result = await db.execute(
        select(func.avg(models.Rating.score).label("avg"), func.count(models.Rating.id).label("cnt"))
        .where(models.Rating.item_id == item_id)
    )
    row = result.one_or_none()
    if row and row.cnt:
        return row.avg, row.cnt
    return 0.0, 0


# --- View counts ---

async def increment_view(db: AsyncSession, item_id: int):
    result = await db.execute(select(models.ViewCount).where(models.ViewCount.item_id == item_id))
    vc = result.scalar_one_or_none()
    if vc is None:
        vc = models.ViewCount(item_id=item_id, count=1)
        db.add(vc)
    else:
        vc.count += 1
    await db.commit()
    await db.refresh(vc)
    return vc.count


async def get_view_counts(db: AsyncSession):
    result = await db.execute(select(models.ViewCount))
    return {vc.item_id: vc.count for vc in result.scalars().all()}


async def get_popular_items(db: AsyncSession):
    result = await db.execute(
        select(models.Item, models.ViewCount.count)
        .join(models.ViewCount, models.Item.id == models.ViewCount.item_id)
        .order_by(models.ViewCount.count.desc())
        .limit(5)
    )
    return [row.Item for row in result.all()]


# --- Cart ---

async def get_cart(db: AsyncSession, user_email: str):
    result = await db.execute(
        select(models.CartItem).where(models.CartItem.user_email == user_email)
    )
    return result.scalars().all()


async def get_cart_item(db: AsyncSession, user_email: str, item_id: int):
    result = await db.execute(
        select(models.CartItem)
        .where(models.CartItem.user_email == user_email, models.CartItem.item_id == item_id)
    )
    return result.scalar_one_or_none()


async def add_or_update_cart(db: AsyncSession, user_email: str, item_id: int, quantity: int):
    cart_item = await get_cart_item(db, user_email, item_id)
    if cart_item:
        cart_item.quantity += quantity
    else:
        cart_item = models.CartItem(user_email=user_email, item_id=item_id, quantity=quantity)
        db.add(cart_item)
    await db.commit()
    await db.refresh(cart_item)
    return cart_item


async def delete_cart_item(db: AsyncSession, cart_item: models.CartItem):
    await db.delete(cart_item)
    await db.commit()


# --- Wishlist ---

async def get_wishlist(db: AsyncSession, user_email: str):
    result = await db.execute(
        select(models.Item)
        .join(models.WishlistItem, models.Item.id == models.WishlistItem.item_id)
        .where(models.WishlistItem.user_email == user_email)
    )
    return result.scalars().all()


async def get_wishlist_item(db: AsyncSession, user_email: str, item_id: int):
    result = await db.execute(
        select(models.WishlistItem)
        .where(models.WishlistItem.user_email == user_email, models.WishlistItem.item_id == item_id)
    )
    return result.scalar_one_or_none()


async def add_wishlist_item(db: AsyncSession, user_email: str, item_id: int):
    existing = await get_wishlist_item(db, user_email, item_id)
    if existing:
        return existing
    wl = models.WishlistItem(user_email=user_email, item_id=item_id)
    db.add(wl)
    await db.commit()
    await db.refresh(wl)
    return wl


async def delete_wishlist_item(db: AsyncSession, wl_item: models.WishlistItem):
    await db.delete(wl_item)
    await db.commit()


# --- Search history ---

async def get_search_history(db: AsyncSession, user_email: str):
    result = await db.execute(
        select(models.SearchHistory)
        .where(models.SearchHistory.user_email == user_email)
        .order_by(models.SearchHistory.id)
    )
    return [sh.query for sh in result.scalars().all()]


async def add_search_history(db: AsyncSession, user_email: str, query: str):
    sh = models.SearchHistory(user_email=user_email, query=query)
    db.add(sh)
    await db.commit()
    await db.refresh(sh)
    return sh


# --- Metrics ---

async def record_request(db: AsyncSession, endpoint: str, latency: float):
    result = await db.execute(select(models.Metric).where(models.Metric.endpoint == endpoint))
    metric = result.scalar_one_or_none()
    if metric is None:
        metric = models.Metric(endpoint=endpoint, count=1, total_latency=latency)
        db.add(metric)
    else:
        metric.count += 1
        metric.total_latency += latency
    await db.commit()
    await db.refresh(metric)


async def get_metrics(db: AsyncSession):
    result = await db.execute(select(models.Metric))
    metrics = result.scalars().all()
    return {
        m.endpoint: {
            "count": m.count,
            "avg_latency_sec": round(m.total_latency / m.count, 4) if m.count else 0.0,
        }
        for m in metrics
    }


# --- Stats ---

async def get_stats(db: AsyncSession):
    result = await db.execute(
        select(func.count(models.Item.id).label("cnt"), func.sum(models.Item.price).label("total"))
    )
    row = result.one()
    return row.cnt or 0, row.total or 0.0
