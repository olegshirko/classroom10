from sqlalchemy import Column, Integer, String, Float, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB

from database import Base


class Item(Base):
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    category = Column(String, nullable=False)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password = Column(String, nullable=False)
    roles = Column(JSONB, default=list, nullable=False)


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True)
    user_email = Column(String, nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)

    __table_args__ = (UniqueConstraint("user_email", "item_id", name="uq_cart"),)


class WishlistItem(Base):
    __tablename__ = "wishlist"

    id = Column(Integer, primary_key=True)
    user_email = Column(String, nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False)

    __table_args__ = (UniqueConstraint("user_email", "item_id", name="uq_wishlist"),)


class Rating(Base):
    __tablename__ = "ratings"

    id = Column(Integer, primary_key=True)
    item_id = Column(Integer, ForeignKey("items.id"), nullable=False, index=True)
    score = Column(Integer, nullable=False)


class ViewCount(Base):
    __tablename__ = "view_counts"

    item_id = Column(Integer, ForeignKey("items.id"), primary_key=True)
    count = Column(Integer, nullable=False, default=0)


class SearchHistory(Base):
    __tablename__ = "search_history"

    id = Column(Integer, primary_key=True)
    user_email = Column(String, nullable=False, index=True)
    query = Column(String, nullable=False)


class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True)
    endpoint = Column(String, nullable=False, unique=True, index=True)
    count = Column(Integer, nullable=False, default=0)
    total_latency = Column(Float, nullable=False, default=0.0)
