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
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ store_name }}</title>
  <style>
    :root {
      --bg: #f6f7fb;
      --card: #ffffff;
      --text: #16181d;
      --muted: #5c6370;
      --accent: #157347;
      --accent-hover: #115c39;
      --border: #e3e6ee;
      --ok-bg: #eaf7ee;
      --ok-bd: #9fd8b2;
      --err-bg: #fdecec;
      --err-bd: #f3b2b2;
    }
    * { box-sizing: border-box; }
    body {
      font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      margin: 0;
      padding: 18px 14px 48px;
    }
    .wrap { max-width: 1040px; margin: 0 auto; }
    .top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 18px;
      margin-bottom: 16px;
    }
    .top h1 { margin: 0; font-size: 1.35rem; }
    .top-link {
      text-decoration: none;
      font-weight: 600;
      color: var(--accent);
      padding: 8px 12px;
      border: 1px solid var(--accent);
      border-radius: 8px;
      white-space: nowrap;
    }
    .top-link:hover { background: var(--accent); color: #fff; }
    .msg {
      padding: 12px 14px;
      margin-bottom: 14px;
      border-radius: 10px;
      background: var(--ok-bg);
      border: 1px solid var(--ok-bd);
    }
    .err {
      padding: 12px 14px;
      margin-bottom: 14px;
      border-radius: 10px;
      background: var(--err-bg);
      border: 1px solid var(--err-bd);
    }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 16px;
    }
    .search-input {
      flex: 1 1 240px;
      padding: 10px 12px;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--card);
      font-size: 0.95rem;
    }
    .cats { display: flex; flex-wrap: wrap; gap: 6px; }
    .cat-btn {
      border: 1px solid var(--border);
      background: var(--card);
      color: var(--text);
      padding: 7px 12px;
      border-radius: 999px;
      cursor: pointer;
      font-size: 0.85rem;
    }
    .cat-btn.active {
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
      gap: 14px;
      margin-bottom: 22px;
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }
    .card img {
      width: 100%;
      height: 145px;
      object-fit: cover;
      border-radius: 8px;
      background: #eef0f5;
      margin-bottom: 10px;
    }
    .card h3 { margin: 0 0 4px; font-size: 1.02rem; }
    .meta { color: var(--muted); font-size: 0.84rem; margin: 0 0 8px; }
    .price-row {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      margin-bottom: 10px;
    }
    .price { font-weight: 700; font-size: 1rem; color: var(--accent); }
    .stock { font-size: 0.82rem; color: var(--muted); }
    .qty-box { display: flex; align-items: center; gap: 6px; }
    .qty-btn {
      width: 32px;
      height: 32px;
      border: 1px solid var(--border);
      border-radius: 6px;
      background: #f1f3f7;
      font-size: 1rem;
      font-weight: 700;
      cursor: pointer;
    }
    .qty-input {
      width: 54px;
      text-align: center;
      padding: 6px;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-weight: 600;
    }
        .track-box {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px;
      margin-top: 18px;
    }
    .track-box h2 { margin: 0 0 10px; font-size: 1.15rem; }
    .track-row { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 12px; }
    .track-input {
      flex: 1 1 220px;
      padding: 9px 11px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.95rem;
    }
    .order-card {
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
      margin-top: 10px;
      background: #fafbfd;
    }
    .badge {
      display: inline-block;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 700;
      background: #e7eefc;
      color: #1d4ed8;
    }

    .checkout {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px;
    }
    .checkout h2 { margin: 0 0 12px; font-size: 1.15rem; }
    .field { margin-bottom: 12px; }
    .field label { display: block; font-size: 0.9rem; font-weight: 600; margin-bottom: 5px; }
    .field input, .field textarea {
      width: 100%;
      padding: 9px 11px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.95rem;
      font-family: inherit;
    }
    .summary-bar {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      background: #f4f7f5;
      border: 1px solid #d5e6dc;
      padding: 12px 14px;
      border-radius: 10px;
      margin: 14px 0;
    }
    .submit-btn {
      background: var(--accent);
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 11px 20px;
      font-size: 0.98rem;
      font-weight: 600;
      cursor: pointer;
    }
    .submit-btn:hover { background: var(--accent-hover); }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <h1>{{ store_name }}</h1>
      <a class="top-link" href="{{ url_for('admin_panel') }}">Admin Panel</a>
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

    {% if products %}
      <div class="toolbar">
        <input id="searchInput" class="search-input" type="search" placeholder="Product search karein (e.g. chawal, sugar)...">
        <div class="cats" id="categoryBar">
          <button type="button" class="cat-btn active" data-cat="all">All</button>
          {% set seen_cats = [] %}
          {% for p in products %}
            {% set c = (p.category or 'General') %}
            {% if c.lower() not in seen_cats %}
              {% set _ = seen_cats.append(c.lower()) %}
              <button type="button" class="cat-btn" data-cat="{{ c.lower() }}">{{ c }}</button>
            {% endif %}
          {% endfor %}
        </div>
      </div>
    {% endif %}

    <form method="post" action="{{ url_for('place_order') }}">
      <div class="grid" id="productsGrid">
        {% for p in products %}
          <div class="card product-card" data-name="{{ p.name|lower }}" data-cat="{{ (p.category or 'General')|lower }}">
            <div>
              {% if p.image_url %}
                <img src="{{ p.image_url }}" alt="{{ p.name }}">
              {% endif %}
              <h3>{{ p.name }}</h3>
              <p class="meta">Category: {{ p.category }}</p>
            </div>
            <div>
              <div class="price-row">
                <span class="price">Rs. {{ "%.0f"|format(p.price) }}</span>
                <span class="stock">Stock: {{ p.stock_qty }}</span>
              </div>
              {% if p.stock_qty > 0 %}
                <div class="qty-box">
                  <button type="button" class="qty-btn" onclick="stepQty('qty_{{ p.id }}', -1)">-</button>
                  <input
                    id="qty_{{ p.id }}"
                    class="qty-input item-qty"
                    type="number"
                    name="qty_{{ p.id }}"
                    data-price="{{ p.price }}"
                    min="0"
                    max="{{ p.stock_qty }}"
                    value="0"
                    oninput="recalcCart()"
                  >
                  <button type="button" class="qty-btn" onclick="stepQty('qty_{{ p.id }}', 1)">+</button>
                </div>
              {% else %}
                <span class="stock"><em>Out of stock</em></span>
              {% endif %}
            </div>
          </div>
        {% else %}
          <p>Abhi koi product add nahi hua. Admin panel se product add karein.</p>
        {% endfor %}
      </div>

      {% if products %}
        <div class="checkout">
          <h2>Order Details</h2>
          <div class="field">
            <label for="customer_name">Aapka Naam</label>
            <input id="customer_name" type="text" name="customer_name" required>
          </div>
          <div class="field">
            <label for="customer_phone">Phone Number</label>
            <input id="customer_phone" type="text" name="customer_phone" required>
          </div>
          <div class="field">
            <label for="delivery_address">Delivery Address</label>
            <textarea id="delivery_address" name="delivery_address" rows="2" required></textarea>
          </div>

          <div class="summary-bar">
            <div>Selected Items: <strong id="totalItemsCount">0</strong></div>
            <div>Estimated Total: <strong id="totalAmountText">Rs. 0</strong></div>
          </div>

          <button class="submit-btn" type="submit">Order Place Karein</button>
        </div>
      {% endif %}
    </form>

    <div class="track-box" id="trackSection">
      <h2>Apna Order Status Check Karein</h2>
      <form method="get" action="{{ url_for('home') }}#trackSection" class="track-row">
        <input
          class="track-input"
          type="text"
          name="track"
          value="{{ track_query or '' }}"
          placeholder="Phone number ya Order ID (e.g. 0300... ya #3) darj karein"
        >
        <button class="submit-btn" type="submit">Status Check</button>
      </form>

      {% if tracked_orders is not none %}
        {% if tracked_orders %}
          {% for o in tracked_orders %}
            <div class="order-card">
              <div>
                <strong>Order #{{ o.id }}</strong> &mdash;
                <span class="badge">{{ o.status }}</span> &mdash;
                <strong>Rs. {{ "%.0f"|format(o.total_amount) }}</strong>
              </div>
              <div class="meta" style="margin-top: 6px;">
                Customer: {{ o.customer_name }} | Phone: {{ o.customer_phone }}
              </div>
              <div class="meta">
                Items:
                {% for it in o['items'] %}
                  {{ it.product_name }} x{{ it.quantity }}{% if not loop.last %}, {% endif %}
                {% endfor %}
              </div>
            </div>
          {% endfor %}
        {% else %}
          <p class="meta">Is phone number ya Order ID ke liye koi order nahi mila.</p>
        {% endif %}
      {% endif %}
    </div>
  </div>

  <script>
    let activeCat = "all";

    function stepQty(id, delta) {
      const el = document.getElementById(id);
      if (!el) return;
      const min = parseInt(el.min || "0", 10);
      const max = parseInt(el.max || "999999", 10);
      let val = parseInt(el.value || "0", 10);
      if (isNaN(val)) val = 0;
      val = Math.max(min, Math.min(max, val + delta));
      el.value = val;
      recalcCart();
    }

    function recalcCart() {
      let count = 0;
      let total = 0;
      document.querySelectorAll(".item-qty").forEach((inp) => {
        const min = parseInt(inp.min || "0", 10);
        const max = parseInt(inp.max || "999999", 10);
        let q = parseInt(inp.value || "0", 10);
        if (isNaN(q)) q = 0;
        if (q < min) q = min;
        if (q > max) q = max;
        const price = parseFloat(inp.dataset.price || "0");
        count += q;
        total += q * price;
      });
      const countEl = document.getElementById("totalItemsCount");
      const totalEl = document.getElementById("totalAmountText");
      if (countEl) countEl.textContent = count;
      if (totalEl) totalEl.textContent = "Rs. " + Math.round(total);
    }

    function applyFilters() {
      const q = (document.getElementById("searchInput")?.value || "").trim().toLowerCase();
      document.querySelectorAll(".product-card").forEach((card) => {
        const name = card.dataset.name || "";
        const cat = card.dataset.cat || "";
        const matchCat = (activeCat === "all" || cat === activeCat);
        const matchSearch = (!q || name.includes(q) || cat.includes(q));
        card.style.display = (matchCat && matchSearch) ? "" : "none";
      });
    }

    document.getElementById("searchInput")?.addEventListener("input", applyFilters);
    document.querySelectorAll(".cat-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".cat-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        activeCat = btn.dataset.cat || "all";
        applyFilters();
      });
    });

    recalcCart();
  </script>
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
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Admin Panel - {{ store_name }}</title>
  <style>
    :root {
      --bg: #f6f7fb;
      --card: #ffffff;
      --text: #16181d;
      --muted: #5c6370;
      --accent: #157347;
      --accent-hover: #115c39;
      --border: #e3e6ee;
      --ok-bg: #eaf7ee;
      --ok-bd: #9fd8b2;
      --err-bg: #fdecec;
      --err-bd: #f3b2b2;
    }
    * { box-sizing: border-box; }
    body {
      font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      margin: 0;
      padding: 18px 14px 48px;
    }
    .wrap { max-width: 1120px; margin: 0 auto; }
    .top {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 18px;
      margin-bottom: 16px;
    }
    .top h1 { margin: 0; font-size: 1.3rem; }
    .nav-links a {
      text-decoration: none;
      font-weight: 600;
      color: var(--accent);
      margin-left: 10px;
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
      margin-bottom: 18px;
    }
    .stat-card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
    }
    .stat-label { font-size: 0.82rem; color: var(--muted); margin-bottom: 6px; }
    .stat-val { font-size: 1.3rem; font-weight: 700; }
    .panel {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px 18px;
      margin-bottom: 18px;
    }
    .panel h2 { margin: 0 0 12px; font-size: 1.12rem; }
    .add-form {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
      gap: 10px;
      align-items: center;
    }
    input, select {
      padding: 8px 10px;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.92rem;
      background: #fff;
    }
    button {
      background: var(--accent);
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 8px 14px;
      font-weight: 600;
      cursor: pointer;
    }
    button:hover { background: var(--accent-hover); }
    .table-wrap { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; min-width: 680px; }
    th, td {
      border-bottom: 1px solid var(--border);
      padding: 9px 10px;
      text-align: left;
      vertical-align: middle;
      font-size: 0.9rem;
    }
    th { background: #f9fafc; font-weight: 600; }
    .low-stock { color: #b42318; font-weight: 700; }
    .msg {
      padding: 11px 14px;
      margin-bottom: 12px;
      border-radius: 10px;
      background: var(--ok-bg);
      border: 1px solid var(--ok-bd);
    }
    .err {
      padding: 11px 14px;
      margin-bottom: 12px;
      border-radius: 10px;
      background: var(--err-bg);
      border: 1px solid var(--err-bd);
    }
    .wa-link {
      display: inline-block;
      margin-top: 6px;
      font-size: 0.82rem;
      color: var(--accent);
      font-weight: 600;
      text-decoration: none;
    }
    .inline-form { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <h1>{{ store_name }} - Admin Panel</h1>
      <div class="nav-links">
        <a href="{{ url_for('home') }}">Storefront</a>
        <a href="{{ url_for('admin_logout') }}">Logout</a>
      </div>
    </div>

    {% for category, message in get_flashed_messages(with_categories=true) %}
      <div class="{{ 'err' if category == 'error' else 'msg' }}">{{ message }}</div>
    {% endfor %}

    <div class="stats">
      <div class="stat-card">
        <div class="stat-label">Total Products</div>
        <div class="stat-val">{{ stats.total_products }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Low Stock (&le; 3)</div>
        <div class="stat-val">{{ stats.low_stock_count }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Total Orders</div>
        <div class="stat-val">{{ stats.total_orders }}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Active Revenue</div>
        <div class="stat-val">Rs. {{ "%.0f"|format(stats.total_revenue) }}</div>
      </div>
    </div>

    <div class="panel">
      <h2>Naya Product Add Karein</h2>
      <form class="add-form" method="post" action="{{ url_for('admin_add_product') }}" enctype="multipart/form-data">
        <input type="text" name="name" placeholder="Product Name" required>
        <input type="text" name="category" placeholder="Category (e.g. Grocery)">
        <input type="number" step="0.01" name="price" placeholder="Price" required>
        <input type="number" name="stock_qty" placeholder="Stock Qty" required>
        <input type="file" name="image" accept=".png,.jpg,.jpeg,.webp">
        <button type="submit">Add Product</button>
      </form>
    </div>

    <div class="panel">
      <h2>Products &amp; Stock Management</h2>
      <div class="table-wrap">
        <table>
          <tr>
            <th>ID</th><th>Name</th><th>Category</th><th>Price</th><th>Stock</th><th>Status</th><th>Save</th><th>Toggle</th>
          </tr>
          {% for p in products %}
            <tr>
              <td>{{ p.id }}</td>
              <td>{{ p.name }}</td>
              <td>{{ p.category }}</td>
              <form method="post" action="{{ url_for('admin_update_product', product_id=p.id) }}">
                <td>
                  <input type="number" step="0.01" name="price" value="{{ p.price }}" style="width: 95px;">
                </td>
                <td>
                  <input type="number" name="stock_qty" value="{{ p.stock_qty }}" style="width: 85px;">
                  {% if p.stock_qty <= 3 %}
                    <span class="low-stock">Low</span>
                  {% endif %}
                </td>
                <td>{{ 'Active' if p.is_active else 'Hidden' }}</td>
                <td>
                  <button type="submit">Save</button>
                </td>
              </form>
              <td>
                <form method="post" action="{{ url_for('admin_toggle_product', product_id=p.id) }}">
                  <button type="submit">{{ 'Hide' if p.is_active else 'Show' }}</button>
                </form>
              </td>
            </tr>
          {% endfor %}
        </table>
      </div>
    </div>

    <div class="panel">
      <h2>Customer Orders</h2>
      <div class="table-wrap">
        <table>
          <tr>
            <th>Order ID</th><th>Customer</th><th>Phone</th><th>Address</th><th>Items</th><th>Total</th><th>Status</th>
          </tr>
          {% for o in orders %}
            <tr>
              <td>
                <strong>#{{ o.id }}</strong><br>
                <a class="wa-link" href="{{ o.whatsapp_url }}" target="_blank">WhatsApp</a>
              </td>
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
                <form class="inline-form" method="post" action="{{ url_for('admin_order_status', order_id=o.id) }}">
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
      </div>
    </div>
  </div>
</body>
</html>
"""

@app.route("/")
def home():
    products = store_service.list_products(active_only=True)
    whatsapp_url = session.pop("last_whatsapp_url", None)
    last_order_id = session.pop("last_order_id", None)

    track_query = request.args.get("track", "").strip()
    tracked_orders = None
    if track_query:
        cleaned_id = track_query.lstrip("#").strip()
        all_orders = store_service.list_orders()
        matches = []
        for o in all_orders:
            phone_match = track_query.lower() in str(o.get("customer_phone", "")).lower()
            id_match = cleaned_id.isdigit() and int(o.get("id", -1)) == int(cleaned_id)
            if phone_match or id_match:
                matches.append(o)
        tracked_orders = matches

    return render_template_string(
        STORE_HTML,
        store_name=config.STORE_NAME,
        products=products,
        whatsapp_url=whatsapp_url,
        last_order_id=last_order_id,
        track_query=track_query,
        tracked_orders=tracked_orders,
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
    products = store_service.list_products(active_only=False)
    raw_orders = store_service.list_orders()
    orders = []
    total_revenue = 0.0
    for o in raw_orders:
        order_dict = dict(o)
        status = (order_dict.get("status") or "").lower()
        amt = float(order_dict.get("total_amount") or 0.0)
        if status != "cancelled":
            total_revenue += amt
        lines = [
            f"- {it['product_name']} x{it['quantity']}"
            for it in order_dict.get("items", [])
        ]
        summary = (
            f"Order #{order_dict['id']} - {config.STORE_NAME}\n"
            f"Customer: {order_dict['customer_name']}\n"
            f"Phone: {order_dict['customer_phone']}\n"
            f"Address: {order_dict['delivery_address']}\n"
            f"Status: {order_dict.get('status', 'pending')}\n\n"
            f"Items:\n" + "\n".join(lines) + f"\n\nTotal Bill: Rs. {amt:.0f}"
        )
        order_dict["whatsapp_url"] = f"https://wa.me/?text={quote(summary)}"
        orders.append(order_dict)

    stats = {
        "total_products": len(products),
        "low_stock_count": sum(1 for p in products if int(p.get("stock_qty", 0)) <= 3),
        "total_orders": len(orders),
        "total_revenue": total_revenue,
    }
    return render_template_string(
        ADMIN_HTML,
        store_name=config.STORE_NAME,
        products=products,
        orders=orders,
        stats=stats,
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


@app.post("/admin/products/<int:product_id>/toggle")
@admin_required
def admin_toggle_product(product_id: int):
    try:
        store_service.toggle_product_active(product_id)
        flash("Product visibility update ho gayi.", "success")
    except Exception as exc:
        flash(str(exc), "error")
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
