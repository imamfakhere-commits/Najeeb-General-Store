import os
from urllib.parse import quote
from functools import wraps
from flask import (
    Flask,
    jsonify,
    flash,
    redirect,
    render_template_string,
    request,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from app import config
from app.database import init_db
from app.services import store_service

app = Flask(__name__, static_folder="static")
app.secret_key = config.SECRET_KEY
config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


def admin_required(view_func):
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            flash("Admin panel ke liye pehle login karein.", "warning")
            return redirect(url_for("admin_login"))
        return view_func(*args, **kwargs)

    return wrapper


STORE_HTML = """
<!doctype html>
<html>
<head>
  <title>{{ store_name }}</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 960px; margin: 24px auto; padding: 0 16px; }
    .top { display: flex; justify-content: space-between; align-items: center; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; margin: 20px 0; }
    .card { border: 1px solid #ddd; border-radius: 8px; padding: 12px; }
    .card img { width: 100%; height: 140px; object-fit: cover; border-radius: 6px; background: #f4f4f4; }
    .msg { padding: 10px; margin: 10px 0; border-radius: 6px; background: #eef6ee; border: 1px solid #b6deb6; }
    .err { padding: 10px; margin: 10px 0; border-radius: 6px; background: #fdecec; border: 1px solid #f5b7b7; }
    input, textarea { width: 100%; padding: 8px; margin: 6px 0 12px; box-sizing: border-box; }
    button { padding: 10px 16px; cursor: pointer; }
  </style>
</head>
<body>
  <div class="top">
    <h1>{{ store_name }}</h1>
    <a href="{{ url_for('admin_panel') }}">Admin Panel</a>
  </div>

  {% for category, message in get_flashed_messages(with_categories=true) %}
    <div class="{{ 'err' if category == 'error' else 'msg' }}">{{ message }}</div>
  {% endfor %}

  {% if whatsapp_url %}
    <div class="msg">
      <strong>Order #{{ last_order_id }} confirm ho gaya!</strong><br>
      <a href="{{ whatsapp_url }}" target="_blank">WhatsApp Par Order Message Bhejein</a>
    </div>
  {% endif %}

  <form method="post" action="{{ url_for('place_order') }}">
    <h2>Available Products</h2>
    <div class="grid">
      {% for p in products %}
        <div class="card">
          {% if p.image_url %}
            <img src="{{ p.image_url }}" alt="{{ p.name }}">
          {% endif %}
          <h3>{{ p.name }}</h3>
          <p>Category: {{ p.category }}</p>
          <p><strong>Rs. {{ "%.0f"|format(p.price) }}</strong> | Stock: {{ p.stock_qty }}</p>
          {% if p.stock_qty > 0 %}
            <label>Quantity:</label>
            <input type="number" name="qty_{{ p.id }}" min="0" max="{{ p.stock_qty }}" value="0">
          {% else %}
            <p><em>Out of stock</em></p>
          {% endif %}
        </div>
      {% else %}
        <p>Abhi koi product add nahi hua. Admin panel se product add karein.</p>
      {% endfor %}
    </div>

    {% if products %}
      <h2>Order Details</h2>
      <label>Aapka Naam</label>
      <input type="text" name="customer_name" required>
      <label>Phone Number</label>
      <input type="text" name="customer_phone" required>
      <label>Delivery Address</label>
      <textarea name="delivery_address" rows="2" required></textarea>
      <button type="submit">Order Place Karein</button>
    {% endif %}
  </form>
</body>
</html>
"""

LOGIN_HTML = """
<!doctype html>
<html>
<head><title>Admin Login - {{ store_name }}</title></head>
<body style="font-family: Arial, sans-serif; max-width: 400px; margin: 60px auto;">
  <h2>{{ store_name }} - Admin Login</h2>
  {% for _, message in get_flashed_messages(with_categories=true) %}
    <p style="color: #b00020;">{{ message }}</p>
  {% endfor %}
  <form method="post">
    <label>Admin Password</label><br>
    <input type="password" name="password" required style="width: 100%; padding: 8px; margin: 8px 0 14px;"><br>
    <button type="submit" style="padding: 8px 16px;">Login</button>
  </form>
  <p><a href="{{ url_for('home') }}">Storefront par wapas jayein</a></p>
</body>
</html>
"""

ADMIN_HTML = """
<!doctype html>
<html>
<head>
  <title>Admin Panel - {{ store_name }}</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 1040px; margin: 24px auto; padding: 0 16px; }
    .top { display: flex; justify-content: space-between; align-items: center; }
    table { width: 100%; border-collapse: collapse; margin: 16px 0 28px; }
    th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
    .msg { padding: 10px; margin: 10px 0; background: #eef6ee; border: 1px solid #b6deb6; }
    .err { padding: 10px; margin: 10px 0; background: #fdecec; border: 1px solid #f5b7b7; }
    input, select { padding: 6px; margin: 4px 0; }
  </style>
</head>
<body>
  <div class="top">
    <h1>{{ store_name }} - Admin Panel</h1>
    <div>
      <a href="{{ url_for('home') }}">Storefront</a> |
      <a href="{{ url_for('admin_logout') }}">Logout</a>
    </div>
  </div>

  {% for category, message in get_flashed_messages(with_categories=true) %}
    <div class="{{ 'err' if category == 'error' else 'msg' }}">{{ message }}</div>
  {% endfor %}

  <h2>Naya Product Add Karein</h2>
  <form method="post" action="{{ url_for('admin_add_product') }}" enctype="multipart/form-data">
    <input type="text" name="name" placeholder="Product Name" required>
    <input type="text" name="category" placeholder="Category (e.g. Grocery)">
    <input type="number" step="0.01" name="price" placeholder="Price" required>
    <input type="number" name="stock_qty" placeholder="Stock Qty" required>
    <input type="file" name="image" accept=".png,.jpg,.jpeg,.webp">
    <button type="submit">Add Product</button>
  </form>

  <h2>Products & Stock Management</h2>
  <table>
    <tr>
      <th>ID</th><th>Name</th><th>Category</th><th>Price</th><th>Stock</th><th>Update</th>
    </tr>
    {% for p in products %}
      <tr>
        <td>{{ p.id }}</td>
        <td>{{ p.name }}</td>
        <td>{{ p.category }}</td>
        <td>
          <form method="post" action="{{ url_for('admin_update_product', product_id=p.id) }}" style="display:inline;">
            <input type="number" step="0.01" name="price" value="{{ p.price }}" style="width: 90px;">
        </td>
        <td>
            <input type="number" name="stock_qty" value="{{ p.stock_qty }}" style="width: 80px;">
        </td>
        <td>
            <button type="submit">Save</button>
          </form>
        </td>
      </tr>
    {% endfor %}
  </table>

  <h2>Customer Orders</h2>
  <table>
    <tr>
      <th>Order ID</th><th>Customer</th><th>Phone</th><th>Address</th><th>Items</th><th>Total</th><th>Status</th>
    </tr>
    {% for o in orders %}
      <tr>
        <td>#{{ o.id }}</td>
        <td>{{ o.customer_name }}</td>
        <td>{{ o.customer_phone }}</td>
        <td>{{ o.delivery_address }}</td>
        <td>
          {% for it in o['items'] %}
            {{ it.product_name }} x{{ it.quantity }}<br>
          {% endfor %}
        </td>
        <td>Rs. {{ "%.0f"|format(o.total_amount) }}</td>
        <td>
          <form method="post" action="{{ url_for('admin_order_status', order_id=o.id) }}">
            <select name="status">
              {% for st in ['pending', 'confirmed', 'delivered', 'cancelled'] %}
                <option value="{{ st }}" {{ 'selected' if o.status == st else '' }}>{{ st }}</option>
              {% endfor %}
            </select>
            <button type="submit">Update</button>
          </form>
        </td>
      </tr>
    {% else %}
      <tr><td colspan="7">Abhi tak koi order nahi aaya.</td></tr>
    {% endfor %}
  </table>
</body>
</html>
"""


@app.route("/")
def home():
    products = store_service.list_products(active_only=True)
    whatsapp_url = session.pop("last_whatsapp_url", None)
    last_order_id = session.pop("last_order_id", None)
    return render_template_string(
        STORE_HTML,
        store_name=config.STORE_NAME,
        products=products,
        whatsapp_url=whatsapp_url,
        last_order_id=last_order_id,
    )


@app.route("/order", methods=["POST"])
def place_order():
    customer_name = request.form.get("customer_name", "").strip()
    customer_phone = request.form.get("customer_phone", "").strip()
    delivery_address = request.form.get("delivery_address", "").strip()

    items = []
    summary_lines = []
    grand_total = 0.0
    for p in store_service.list_products(active_only=True):
        raw_qty = request.form.get(f"qty_{p['id']}", "0").strip()
        qty = int(raw_qty) if raw_qty.isdigit() else 0
        if qty > 0:
            items.append({"product_id": p["id"], "quantity": qty})
            line_total = float(p["price"]) * qty
            grand_total += line_total
            summary_lines.append(f"- {p['name']} x{qty} = Rs. {line_total:.0f}")

    try:
        order_id = store_service.create_order(
            customer_name=customer_name,
            customer_phone=customer_phone,
            delivery_address=delivery_address,
            items=items,
        )
        items_text = "\n".join(summary_lines)
        summary = (
            f"Naya Order #{order_id} - {config.STORE_NAME}\n"
            f"Customer: {customer_name}\n"
            f"Phone: {customer_phone}\n"
            f"Address: {delivery_address}\n\n"
            f"Items:\n{items_text}\n\n"
            f"Total Bill: Rs. {grand_total:.0f}"
        )
        session["last_order_id"] = order_id
        session["last_whatsapp_url"] = f"https://wa.me/?text={quote(summary)}"
        flash(f"Order #{order_id} successfully place ho gaya!", "success")
    except ValueError as exc:
        flash(str(exc), "error")

    return redirect(url_for("home"))


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        if config.verify_admin_password(password):
            session["is_admin"] = True
            return redirect(url_for("admin_panel"))
        flash("Password ghalat hai. Dobara try karein.", "error")
    return render_template_string(LOGIN_HTML, store_name=config.STORE_NAME)


@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin_login"))


@app.route("/admin")
@admin_required
def admin_panel():
    return render_template_string(
        ADMIN_HTML,
        store_name=config.STORE_NAME,
        products=store_service.list_products(active_only=False),
        orders=store_service.list_orders(),
    )


@app.route("/admin/products/add", methods=["POST"])
@admin_required
def admin_add_product():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "General").strip()
    price = float(request.form.get("price", "0") or 0)
    stock_qty = int(request.form.get("stock_qty", "0") or 0)

    image_url = None
    file = request.files.get("image")
    if file and file.filename and config.allowed_file(file.filename):
        filename = secure_filename(file.filename)
        save_path = config.UPLOAD_FOLDER / filename
        file.save(save_path)
        image_url = url_for("static", filename=f"uploads/{filename}")

    if not name:
        flash("Product ka naam zaroori hai.", "error")
        return redirect(url_for("admin_panel"))

    store_service.add_product(name, category, price, stock_qty, image_url)
    flash(f"'{name}' add ho gaya!", "success")
    return redirect(url_for("admin_panel"))


@app.route("/admin/products/<int:product_id>/update", methods=["POST"])
@admin_required
def admin_update_product(product_id: int):
    price = float(request.form.get("price", "0") or 0)
    stock_qty = int(request.form.get("stock_qty", "0") or 0)
    store_service.update_product_stock_price(product_id, price, stock_qty)
    flash(f"Product #{product_id} ki price aur stock update ho gayi.", "success")
    return redirect(url_for("admin_panel"))


@app.route("/admin/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def admin_order_status(order_id: int):
    status = request.form.get("status", "pending")
    try:
        store_service.update_order_status(order_id, status)
        flash(f"Order #{order_id} ka status '{status}' kar diya gaya.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("admin_panel"))




@app.route("/api/products")
def api_products():
    products = store_service.list_products(active_only=True)
    return jsonify({"store": config.STORE_NAME, "products": products})


@app.route("/api/orders", methods=["GET"])
@admin_required
def api_orders():
    orders = store_service.list_orders()
    return jsonify({"store": config.STORE_NAME, "orders": orders})


@app.route("/api/orders", methods=["POST"])
def api_create_order():
    data = request.get_json(silent=True) or {}
    customer_name = str(data.get("customer_name", "")).strip()
    customer_phone = str(data.get("customer_phone", "")).strip()
    delivery_address = str(data.get("delivery_address", "")).strip()
    items = data.get("items") or []

    if not customer_name or not customer_phone or not delivery_address or not items:
        return jsonify({"ok": False, "error": "customer_name, customer_phone, delivery_address, aur items zaroori hain"}), 400

    try:
        order_id = store_service.create_order(
            customer_name=customer_name,
            customer_phone=customer_phone,
            delivery_address=delivery_address,
            items=items,
        )
        return jsonify({"ok": True, "order_id": order_id}), 201
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", "5000"))
    app.run(host=os.getenv("HOST", "0.0.0.0"), port=int(os.getenv("PORT", "5000")), debug=True)
