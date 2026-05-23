import pytest

# Все фикстуры определены в conftest.py


# --- healthcheck ---

async def test_healthcheck(client):
    response = await client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --- list_items ---

async def test_list_items_returns_all(client):
    response = await client.get("/items")
    assert response.status_code == 200
    assert len(response.json()) == 18


async def test_list_items_structure(client):
    response = await client.get("/items")
    item = response.json()[0]
    assert "id" in item
    assert "name" in item
    assert "price" in item
    assert "category" in item


async def test_list_items_filter_by_category(client):
    response = await client.get("/items?category=Ноутбуки")
    assert response.status_code == 200
    assert len(response.json()) == 3
    names = [i["name"] for i in response.json()]
    assert "Макбук Эйр M2" in names


async def test_list_items_filter_by_category_no_results(client):
    response = await client.get("/items?category=Несуществующая")
    assert response.status_code == 200
    assert len(response.json()) == 0


# --- Пагинация ---

async def test_list_items_pagination_page_1(client):
    response = await client.get("/items?page=1&limit=2")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_list_items_pagination_page_2(client):
    response = await client.get("/items?page=2&limit=2")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_list_items_pagination_last_partial(client):
    response = await client.get("/items?page=4&limit=5")
    assert response.status_code == 200
    assert len(response.json()) == 3


async def test_list_items_pagination_invalid_page(client):
    response = await client.get("/items?page=0&limit=2")
    assert response.status_code == 400


async def test_list_items_pagination_invalid_limit(client):
    response = await client.get("/items?page=1&limit=0")
    assert response.status_code == 400


async def test_list_items_pagination_with_category(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    await client.post("/items", json={
        "name": "Макбук Эйр", "price": 149900, "category": "Ноутбуки"
    }, headers=headers)
    response = await client.get("/items?category=Ноутбуки&page=1&limit=1")
    assert response.status_code == 200
    assert len(response.json()) == 1


# --- Сортировка ---

async def test_list_items_sort_by_price_asc(client):
    response = await client.get("/items?sort=price&order=asc")
    assert response.status_code == 200
    data = response.json()
    assert data[0]["price"] <= data[-1]["price"]


async def test_list_items_sort_by_price_desc(client):
    response = await client.get("/items?sort=price&order=desc")
    assert response.status_code == 200
    data = response.json()
    assert data[0]["price"] >= data[-1]["price"]


async def test_list_items_sort_by_name(client):
    response = await client.get("/items?sort=name&order=asc")
    assert response.status_code == 200
    names = [item["name"] for item in response.json()]
    assert names == sorted(names, key=str.lower)


async def test_list_items_sort_invalid_field(client):
    response = await client.get("/items?sort=invalid")
    assert response.status_code == 400


async def test_list_items_sort_and_filter_combined(client):
    response = await client.get("/items?category=Ноутбуки&sort=price&order=desc")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    assert data[0]["name"] == "Макбук Про 16"


# --- get_item ---

async def test_get_item_exists(client):
    response = await client.get("/items/1")
    assert response.status_code == 200
    assert response.json()["name"] == "Макбук Эйр M2"


async def test_get_item_not_found(client):
    response = await client.get("/items/999")
    assert response.status_code == 404


async def test_get_item_increments_views(client):
    await client.get("/items/1")
    await client.get("/items/1")
    response = await client.get("/items/popular")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Макбук Эйр M2"


# --- create_item ---

async def test_create_item_status_code(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.post("/items", json={
        "name": "Клавиатура", "price": 3500, "category": "Аксессуары"
    }, headers=headers)
    assert response.status_code == 201


async def test_create_item_returns_created_object(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.post("/items", json={
        "name": "Клавиатура", "price": 3500, "category": "Аксессуары"
    }, headers=headers)
    data = response.json()
    assert data["name"] == "Клавиатура"
    assert data["price"] == 3500
    assert data["category"] == "Аксессуары"
    assert "id" in data


async def test_create_item_appears_in_list(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    await client.post("/items", json={
        "name": "Клавиатура", "price": 3500, "category": "Аксессуары"
    }, headers=headers)
    response = await client.get("/items")
    names = [i["name"] for i in response.json()]
    assert "Клавиатура" in names


async def test_create_item_id_is_unique(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    r1 = await client.post("/items", json={
        "name": "Товар 1", "price": 100, "category": "Аксессуары"
    }, headers=headers)
    r2 = await client.post("/items", json={
        "name": "Товар 2", "price": 200, "category": "Аксессуары"
    }, headers=headers)
    assert r1.json()["id"] != r2.json()["id"]


async def test_create_item_missing_field(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.post("/items", json={"name": "Без цены"}, headers=headers)
    assert response.status_code == 422


async def test_create_item_invalid_category(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.post("/items", json={
        "name": "Товар", "price": 100, "category": "Несуществующая"
    }, headers=headers)
    assert response.status_code == 400


# --- delete_item ---

async def test_delete_item_status_code(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.delete("/items/1", headers=headers)
    assert response.status_code == 204


async def test_delete_item_removed_from_list(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    await client.delete("/items/1", headers=headers)
    response = await client.get("/items/1")
    assert response.status_code == 404


async def test_delete_item_not_found(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.delete("/items/999", headers=headers)
    assert response.status_code == 404


async def test_delete_item_others_remain(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    await client.delete("/items/1", headers=headers)
    response = await client.get("/items/2")
    assert response.status_code == 200


# --- update_item ---

async def test_update_item_status_code(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.put("/items/1", json={
        "name": "Макбук Про", "price": 199900, "category": "Ноутбуки"
    }, headers=headers)
    assert response.status_code == 200


async def test_update_item_returns_updated(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.put("/items/1", json={
        "name": "Макбук Про", "price": 199900, "category": "Ноутбуки"
    }, headers=headers)
    data = response.json()
    assert data["name"] == "Макбук Про"
    assert data["price"] == 199900
    assert data["id"] == 1


async def test_update_item_not_found(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.put("/items/999", json={
        "name": "Тест", "price": 100, "category": "Аксессуары"
    }, headers=headers)
    assert response.status_code == 404


async def test_update_item_persists(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    await client.put("/items/1", json={
        "name": "Макбук Про", "price": 199900, "category": "Ноутбуки"
    }, headers=headers)
    response = await client.get("/items/1")
    assert response.json()["name"] == "Макбук Про"


async def test_update_item_invalid_category(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.put("/items/1", json={
        "name": "Тест", "price": 100, "category": "Несуществующая"
    }, headers=headers)
    assert response.status_code == 400


# --- search_items ---

async def test_search_items_found(client):
    response = await client.get("/items/search?name=айфон")
    assert response.status_code == 200
    assert len(response.json()) >= 1
    names = [i["name"] for i in response.json()]
    assert "Айфон 15" in names


async def test_search_items_not_found(client):
    response = await client.get("/items/search?name=несуществующий")
    assert response.status_code == 200
    assert len(response.json()) == 0


async def test_search_items_case_insensitive(client):
    response = await client.get("/items/search?name=АЙФОН")
    assert len(response.json()) >= 1


async def test_search_items_multiple(client):
    response = await client.get("/items/search?name=айпад")
    assert len(response.json()) == 4


# --- get_expensive_items ---

async def test_expensive_items_some_found(client):
    response = await client.get("/items/expensive?min_price=100000")
    assert response.status_code == 200
    assert len(response.json()) == 6


async def test_expensive_items_all_found(client):
    response = await client.get("/items/expensive?min_price=10000")
    assert len(response.json()) == 18


async def test_expensive_items_none_found(client):
    response = await client.get("/items/expensive?min_price=500000")
    assert len(response.json()) == 0


# --- get_stats ---

async def test_stats_total_items(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/stats", headers=headers)
    assert response.status_code == 200
    assert response.json()["total_items"] == 18


async def test_stats_total_value(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/stats", headers=headers)
    data = response.json()
    assert data["total_value"] > 0


async def test_stats_structure(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/stats", headers=headers)
    data = response.json()
    assert "total_items" in data
    assert "total_value" in data


# --- Категории ---

async def test_get_categories(client):
    response = await client.get("/categories")
    assert response.status_code == 200
    data = response.json()
    assert "Ноутбуки" in data
    assert "Телефоны" in data
    assert "Планшеты" in data
    assert "Аксессуары" in data
    assert len(data) == 4


# --- Популярные товары ---

async def test_popular_items_empty_initially(client):
    response = await client.get("/items/popular")
    assert response.status_code == 200
    assert len(response.json()) == 0


async def test_popular_items_with_views(client):
    await client.get("/items/1")
    await client.get("/items/1")
    await client.get("/items/4")
    response = await client.get("/items/popular")
    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["name"] == "Макбук Эйр M2"


# --- Рейтинг ---

async def test_rate_item(client):
    response = await client.post("/items/1/rate", json={"score": 5})
    assert response.status_code == 201
    data = response.json()
    assert data["item_id"] == 1
    assert data["score"] == 5
    assert data["average"] == 5.0


async def test_rate_item_not_found(client):
    response = await client.post("/items/999/rate", json={"score": 5})
    assert response.status_code == 404


async def test_rate_item_invalid_score(client):
    response = await client.post("/items/1/rate", json={"score": 6})
    assert response.status_code == 400


async def test_get_item_rating_empty(client):
    response = await client.get("/items/1/rating")
    assert response.status_code == 200
    assert response.json()["average"] == 0
    assert response.json()["count"] == 0


async def test_get_item_rating_with_scores(client):
    await client.post("/items/1/rate", json={"score": 5})
    await client.post("/items/1/rate", json={"score": 3})
    response = await client.get("/items/1/rating")
    assert response.status_code == 200
    assert response.json()["average"] == 4.0
    assert response.json()["count"] == 2


# --- Пользователи ---

async def test_list_users(client):
    response = await client.get("/users")
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_get_user_exists(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/users/1", headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Админ"


async def test_get_user_not_found(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/users/999", headers=headers)
    assert response.status_code == 404


async def test_create_user(client):
    response = await client.post("/users", json={
        "name": "Пётр", "email": "petr@example.com", "password": "pass123"
    })
    assert response.status_code == 201
    assert response.json()["name"] == "Пётр"


async def test_create_user_password_is_hashed(client):
    response = await client.post("/users", json={
        "name": "Тест", "email": "test@example.com", "password": "mysecret"
    })
    assert response.status_code == 201
    # Логин с правильным паролем работает
    login = await client.post("/login", json={
        "email": "test@example.com", "password": "mysecret"
    })
    assert login.status_code == 200
    # Логин с хэшем как паролем не работает
    user = response.json()
    login_hash = await client.post("/login", json={
        "email": "test@example.com", "password": user["password"]
    })
    assert login_hash.status_code == 401


async def test_create_user_duplicate_email(client):
    await client.post("/users", json={
        "name": "Пётр", "email": "petr@example.com", "password": "pass123"
    })
    response = await client.post("/users", json={
        "name": "Пётр 2", "email": "petr@example.com", "password": "pass456"
    })
    assert response.status_code == 400


async def test_create_user_with_roles(client):
    response = await client.post("/users", json={
        "name": "Модератор", "email": "mod@shop.com",
        "password": "mod123", "roles": ["moderator", "customer"]
    })
    assert response.status_code == 201
    data = response.json()
    assert "moderator" in data["roles"]
    assert "customer" in data["roles"]


# --- Аутентификация ---

async def test_login_admin(client):
    response = await client.post("/login", json={
        "email": "admin@shop.com", "password": "admin123"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"] == "admin@shop.com"
    assert data["token_type"] == "bearer"


async def test_login_customer(client):
    response = await client.post("/login", json={
        "email": "customer@shop.com", "password": "user123"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"] == "customer@shop.com"


async def test_login_wrong_email(client):
    response = await client.post("/login", json={
        "email": "unknown@example.com", "password": "admin123"
    })
    assert response.status_code == 401


async def test_login_wrong_password(client):
    response = await client.post("/login", json={
        "email": "admin@shop.com", "password": "wrongpass"
    })
    assert response.status_code == 401


async def test_get_current_user(client):
    response = await client.get("/me?email=admin@shop.com")
    assert response.status_code == 200
    assert response.json()["name"] == "Админ"


async def test_get_current_user_not_found(client):
    response = await client.get("/me?email=unknown@example.com")
    assert response.status_code == 404


# --- Авторизация ---

async def test_create_item_no_auth(client):
    response = await client.post("/items", json={
        "name": "Товар", "price": 100, "category": "Аксессуары"
    })
    assert response.status_code == 401


async def test_create_item_customer_forbidden(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.post("/items", json={
        "name": "Товар", "price": 100, "category": "Аксессуары"
    }, headers=headers)
    assert response.status_code == 403


async def test_create_item_admin_success(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.post("/items", json={
        "name": "Товар", "price": 100, "category": "Аксессуары"
    }, headers=headers)
    assert response.status_code == 201


async def test_delete_item_no_auth(client):
    response = await client.delete("/items/1")
    assert response.status_code == 401


async def test_delete_item_customer_forbidden(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.delete("/items/1", headers=headers)
    assert response.status_code == 403


async def test_delete_item_admin_success(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.delete("/items/1", headers=headers)
    assert response.status_code == 204


async def test_get_stats_no_auth(client):
    response = await client.get("/stats")
    assert response.status_code == 401


async def test_get_stats_admin_success(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/stats", headers=headers)
    assert response.status_code == 200


# --- Корзина ---

async def test_get_cart_no_auth(client):
    response = await client.get("/cart")
    assert response.status_code == 401


async def test_get_cart_with_auth(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/cart", headers=headers)
    assert response.status_code == 200


async def test_add_to_cart_no_auth(client):
    response = await client.post("/cart/items", json={"item_id": 1, "quantity": 1})
    assert response.status_code == 401


async def test_add_to_cart_with_auth(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.post("/cart/items", json={"item_id": 1, "quantity": 1}, headers=headers)
    assert response.status_code == 201


async def test_get_cart_total_no_auth(client):
    response = await client.get("/cart/total")
    assert response.status_code == 401


async def test_get_cart_total_with_auth(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/cart/total", headers=headers)
    assert response.status_code == 200


async def test_get_cart_empty(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/cart", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 0


async def test_add_to_cart(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.post("/cart/items", json={"item_id": 1, "quantity": 2}, headers=headers)
    assert response.status_code == 201
    assert response.json()["item_id"] == 1
    assert response.json()["quantity"] == 2


async def test_add_to_cart_appears_in_list(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/cart/items", json={"item_id": 1, "quantity": 1}, headers=headers)
    response = await client.get("/cart", headers=headers)
    assert len(response.json()) == 1


async def test_add_to_cart_same_item_twice(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/cart/items", json={"item_id": 1, "quantity": 2}, headers=headers)
    await client.post("/cart/items", json={"item_id": 1, "quantity": 3}, headers=headers)
    response = await client.get("/cart", headers=headers)
    assert len(response.json()) == 1
    assert response.json()[0]["quantity"] == 5


async def test_remove_from_cart(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/cart/items", json={"item_id": 1, "quantity": 1}, headers=headers)
    await client.delete("/cart/items/1", headers=headers)
    response = await client.get("/cart", headers=headers)
    assert len(response.json()) == 0


async def test_remove_from_cart_not_found(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.delete("/cart/items/999", headers=headers)
    assert response.status_code == 404


async def test_cart_total_empty(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/cart/total", headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 0


async def test_cart_total_with_items(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/cart/items", json={"item_id": 1, "quantity": 2}, headers=headers)
    response = await client.get("/cart/total", headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 299800


async def test_cart_total_multiple_items(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/cart/items", json={"item_id": 1, "quantity": 1}, headers=headers)
    await client.post("/cart/items", json={"item_id": 2, "quantity": 2}, headers=headers)
    response = await client.get("/cart/total", headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 629700


async def test_cart_separate_per_user(client):
    customer_headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/cart/items", json={"item_id": 1, "quantity": 1}, headers=customer_headers)

    admin_headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/cart", headers=admin_headers)
    assert len(response.json()) == 0


# --- Избранное ---

async def test_add_to_wishlist(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.post("/wishlist/add/1", headers=headers)
    assert response.status_code == 201
    assert response.json()["item_id"] == 1


async def test_add_to_wishlist_not_found(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.post("/wishlist/add/999", headers=headers)
    assert response.status_code == 404


async def test_add_to_wishlist_no_auth(client):
    response = await client.post("/wishlist/add/1")
    assert response.status_code == 401


async def test_get_wishlist(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/wishlist/add/1", headers=headers)
    await client.post("/wishlist/add/2", headers=headers)
    response = await client.get("/wishlist", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 2


async def test_get_wishlist_empty(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/wishlist", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 0


async def test_get_wishlist_no_auth(client):
    response = await client.get("/wishlist")
    assert response.status_code == 401


async def test_remove_from_wishlist(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/wishlist/add/1", headers=headers)
    await client.delete("/wishlist/remove/1", headers=headers)
    response = await client.get("/wishlist", headers=headers)
    assert len(response.json()) == 0


async def test_remove_from_wishlist_not_found(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.delete("/wishlist/remove/1", headers=headers)
    assert response.status_code == 404


async def test_wishlist_no_duplicates(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.post("/wishlist/add/1", headers=headers)
    await client.post("/wishlist/add/1", headers=headers)
    response = await client.get("/wishlist", headers=headers)
    assert len(response.json()) == 1


# --- История поиска ---

async def test_search_with_history(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.get("/items/search/with-history?name=айфон", headers=headers)
    response = await client.get("/items/search/history", headers=headers)
    assert response.status_code == 200
    assert "айфон" in response.json()


async def test_search_history_no_auth(client):
    response = await client.get("/items/search/history")
    assert response.status_code == 401


async def test_search_history_empty(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/items/search/history", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 0


async def test_search_with_history_saves_multiple(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    await client.get("/items/search/with-history?name=айфон", headers=headers)
    await client.get("/items/search/with-history?name=айпад", headers=headers)
    response = await client.get("/items/search/history", headers=headers)
    assert len(response.json()) == 2
    assert response.json()[0] == "айфон"
    assert response.json()[1] == "айпад"


async def test_search_with_history_returns_results(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/items/search/with-history?name=айфон", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) >= 1
    names = [i["name"] for i in response.json()]
    assert "Айфон 15" in names


# ============================================================
# Middleware + Metrics
# ============================================================

async def test_metrics_endpoint(client):
    await client.get("/items")
    await client.get("/items")
    await client.get("/items/1")

    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/metrics", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "GET /items" in data or any("items" in k for k in data.keys())


async def test_metrics_requires_admin(client):
    response = await client.get("/metrics")
    assert response.status_code == 401

    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/metrics", headers=headers)
    assert response.status_code == 403


async def test_metrics_count_increases(client):
    await client.get("/items")
    await client.get("/items")

    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/metrics", headers=headers)
    assert response.status_code == 200
    data = response.json()
    key = "GET /items"
    assert key in data
    assert data[key]["count"] >= 2


# ============================================================
# Хеширование паролей
# ============================================================

async def test_password_is_hashed_on_create(client):
    response = await client.post("/users", json={
        "name": "Хэш-тест", "email": "hash@test.com", "password": "secret123"
    })
    assert response.status_code == 201

    login_ok = await client.post("/login", json={
        "email": "hash@test.com", "password": "secret123"
    })
    assert login_ok.status_code == 200

    user = response.json()
    login_fail = await client.post("/login", json={
        "email": "hash@test.com", "password": user["password"]
    })
    assert login_fail.status_code == 401


async def test_login_with_hashed_password(client):
    await client.post("/users", json={
        "name": "Логин-тест", "email": "login@test.com", "password": "mypass"
    })
    response = await client.post("/login", json={
        "email": "login@test.com", "password": "mypass"
    })
    assert response.status_code == 200
    assert response.json()["access_token"] == "login@test.com"


async def test_login_fails_with_plaintext_stored_password(client):
    await client.post("/users", json={
        "name": "Тест", "email": "hack@test.com", "password": "realpass"
    })
    response = await client.post("/login", json={
        "email": "hack@test.com", "password": "realpass"
    })
    assert response.status_code == 200

    # Получаем хэш из ответа create_user (он возвращается в поле password)
    user_response = await client.get("/me?email=hack@test.com")
    user_hash = user_response.json()["password"]
    fail = await client.post("/login", json={
        "email": "hack@test.com", "password": user_hash
    })
    assert fail.status_code == 401


# ============================================================
# Зависимости (Depends)
# ============================================================

async def test_get_current_user_dep_unauthorized(client):
    response = await client.get("/cart")
    assert response.status_code == 401


async def test_require_admin_dep_forbidden(client):
    headers = {"Authorization": "Bearer customer@shop.com"}
    response = await client.get("/stats", headers=headers)
    assert response.status_code == 403


async def test_require_admin_dep_success(client):
    headers = {"Authorization": "Bearer admin@shop.com"}
    response = await client.get("/stats", headers=headers)
    assert response.status_code == 200
