from typing import Any
from app.database import get_connection


def list_products(active_only: bool = False) -> list[dict[str, Any]]:
    query = "SELECT * FROM products"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY id DESC"
    with get_connection() as conn:
        rows = conn.execute(query).fetchall()
    return [dict(row) for row in rows]


def add_product(
    name: str,
    category: str,
    price: float,
    stock_qty: int,
    image_url: str | None = None,
) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO products (name, category, price, stock_qty, image_url)
            VALUES (?, ?, ?, ?, ?)
            """,
            (name.strip(), category.strip() or "General", float(price), int(stock_qty), image_url),
        )
        conn.commit()
        return int(cursor.lastrowid)


def update_product_stock_price(product_id: int, price: float, stock_qty: int) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE products
            SET price = ?, stock_qty = ?
            WHERE id = ?
            """,
            (float(price), int(stock_qty), int(product_id)),
        )
        conn.commit()


def create_order(
    customer_name: str,
    customer_phone: str,
    delivery_address: str,
    items: list[dict[str, int]],
) -> int:
    if not items:
        raise ValueError("Order mein kam az kam ek product hona zaroori hai.")

    with get_connection() as conn:
        total_amount = 0.0
        validated_items: list[tuple[int, int, float]] = []

        for item in items:
            product_id = int(item["product_id"])
            qty = int(item["quantity"])
            if qty <= 0:
                continue

            product = conn.execute(
                "SELECT id, name, price, stock_qty FROM products WHERE id = ? AND is_active = 1",
                (product_id,),
            ).fetchone()
            if not product:
                raise ValueError(f"Product ID {product_id} mojood nahi hai.")
            if product["stock_qty"] < qty:
                raise ValueError(f"{product['name']} ka stock kam hai (available: {product['stock_qty']}).")

            unit_price = float(product["price"])
            total_amount += unit_price * qty
            validated_items.append((product_id, qty, unit_price))

        if not validated_items:
            raise ValueError("Valid quantity ke sath koi product select nahi hua.")

        cursor = conn.execute(
            """
            INSERT INTO orders (customer_name, customer_phone, delivery_address, total_amount)
            VALUES (?, ?, ?, ?)
            """,
            (customer_name.strip(), customer_phone.strip(), delivery_address.strip(), total_amount),
        )
        order_id = int(cursor.lastrowid)

        for product_id, qty, unit_price in validated_items:
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                VALUES (?, ?, ?, ?)
                """,
                (order_id, product_id, qty, unit_price),
            )
            conn.execute(
                "UPDATE products SET stock_qty = stock_qty - ? WHERE id = ?",
                (qty, product_id),
            )

        conn.commit()
        return order_id


def list_orders() -> list[dict[str, Any]]:
    with get_connection() as conn:
        orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        result: list[dict[str, Any]] = []
        for order in orders:
            order_dict = dict(order)
            items = conn.execute(
                """
                SELECT oi.quantity, oi.unit_price, p.name AS product_name
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                WHERE oi.order_id = ?
                """,
                (order["id"],),
            ).fetchall()
            order_dict["items"] = [dict(i) for i in items]
            result.append(order_dict)
    return result


def update_order_status(order_id: int, status: str) -> None:
    allowed = {"pending", "confirmed", "delivered", "cancelled"}
    if status not in allowed:
        raise ValueError("Invalid order status.")
    with get_connection() as conn:
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, int(order_id)))
        conn.commit()


def toggle_product_active(product_id: int) -> None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT is_active FROM products WHERE id = ?",
            (int(product_id),),
        ).fetchone()
        if not row:
            raise ValueError("Product nahi mila.")
        new_val = 0 if int(row["is_active"]) == 1 else 1
        conn.execute(
            "UPDATE products SET is_active = ? WHERE id = ?",
            (new_val, int(product_id)),
        )
        conn.commit()
