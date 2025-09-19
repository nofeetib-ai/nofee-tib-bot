from flask import Flask, request, redirect, url_for, render_template, session, flash
import os, sqlite3, logging, requests
from logging.handlers import RotatingFileHandler
from werkzeug.utils import secure_filename
from app.config import get_settings
SET = get_settings()
DB = SET.db_path
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "photos")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app = Flask(__name__)
app.secret_key = SET.flask_secret
logger = logging.getLogger("webapp")
logger.setLevel(logging.INFO)
fh = RotatingFileHandler(os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs", "bot.log"), maxBytes=2_000_000, backupCount=3)
fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
fh.setFormatter(fmt); logger.addHandler(fh)
ch = logging.StreamHandler(); ch.setFormatter(fmt); logger.addHandler(ch)
def q(query, args=(), one=False):
    conn = sqlite3.connect(DB); conn.row_factory = sqlite3.Row
    cur = conn.execute(query, args); rv = cur.fetchall(); conn.commit(); conn.close()
    return (rv[0] if rv else None) if one else rv
def exec_(query, args=()):
    conn = sqlite3.connect(DB); cur = conn.execute(query, args); conn.commit(); last = cur.lastrowid; conn.close(); return last
def require_login():
    return session.get("logged", False)
@app.route("/")
def index():
    if not require_login(): return redirect(url_for("login"))
    return redirect(url_for("dashboard"))
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password","") == SET.admin_password:
            session["logged"] = True; return redirect(url_for("dashboard"))
        flash("Неверный пароль")
    return render_template("login.html", settings=SET)
@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))
@app.route("/admin")
def dashboard():
    if not require_login(): return redirect(url_for("login"))
    counts = {"categories": q("SELECT COUNT(*) c FROM categories", one=True)["c"],
              "products": q("SELECT COUNT(*) c FROM products", one=True)["c"],
              "orders": q("SELECT COUNT(*) c FROM orders", one=True)["c"]}
    return render_template("dashboard.html", counts=counts, settings=SET)
@app.route("/categories")
def categories():
    if not require_login(): return redirect(url_for("login"))
    cats = q("SELECT * FROM categories ORDER BY id")
    return render_template("categories.html", cats=cats, settings=SET)
@app.route("/categories/add", methods=["POST"])
def categories_add():
    if not require_login(): return redirect(url_for("login"))
    uz = request.form.get("name_uz","").strip(); ru = request.form.get("name_ru","").strip()
    if uz and ru: exec_("INSERT INTO categories(name_uz,name_ru) VALUES(?,?)", (uz,ru))
    return redirect(url_for("categories"))
@app.route("/categories/del/<int:cid>")
def categories_del(cid):
    if not require_login(): return redirect(url_for("login"))
    exec_("DELETE FROM categories WHERE id=?", (cid,))
    return redirect(url_for("categories"))
@app.route("/products")
def products():
    if not require_login(): return redirect(url_for("login"))
    cats = q("SELECT * FROM categories ORDER BY id")
    products = q("SELECT p.*, c.name_ru as cat_ru FROM products p JOIN categories c ON c.id=p.category_id ORDER BY p.id DESC")
    return render_template("products.html", cats=cats, products=products, settings=SET)
@app.route("/products/add", methods=["POST"])
def products_add():
    if not require_login(): return redirect(url_for("login"))
    cat_id = int(request.form.get("category_id"))
    name_uz = request.form.get("name_uz","").strip(); name_ru = request.form.get("name_ru","").strip()
    price = int(request.form.get("price", "0"))
    desc_uz = request.form.get("desc_uz","").strip(); desc_ru = request.form.get("desc_ru","").strip()
    photo = request.files.get("photo"); photo_path = None
    if photo and photo.filename:
        fname = secure_filename(photo.filename)
        photo.save(os.path.join(UPLOAD_DIR, fname))
        photo_path = f"data/photos/{fname}"
    exec_("INSERT INTO products(category_id,name_uz,name_ru,price,desc_uz,desc_ru,photo_file_id,photo_path) VALUES(?,?,?,?,?,?,?,?)",
          (cat_id,name_uz,name_ru,price,desc_uz,desc_ru,None,photo_path))
    return redirect(url_for("products"))
@app.route("/products/edit/<int:pid>", methods=["GET","POST"])
def products_edit(pid):
    if not require_login(): return redirect(url_for("login"))
    if request.method == "POST":
        cat_id = int(request.form.get("category_id"))
        name_uz = request.form.get("name_uz","").strip(); name_ru = request.form.get("name_ru","").strip()
        price = int(request.form.get("price","0"))
        desc_uz = request.form.get("desc_uz","").strip(); desc_ru = request.form.get("desc_ru","").strip()
        photo = request.files.get("photo")
        photo_path = request.form.get("photo_path_existing","").strip() or None
        if photo and photo.filename:
            fname = secure_filename(photo.filename)
            photo.save(os.path.join(UPLOAD_DIR, fname))
            photo_path = f"data/photos/{fname}"
        exec_("UPDATE products SET category_id=?, name_uz=?, name_ru=?, price=?, desc_uz=?, desc_ru=?, photo_path=? WHERE id=?",
              (cat_id,name_uz,name_ru,price,desc_uz,desc_ru,photo_path,pid))
        exec_("UPDATE products SET photo_file_id=NULL WHERE id=?", (pid,))
        return redirect(url_for("products"))
    cats = q("SELECT * FROM categories ORDER BY id")
    p = q("SELECT * FROM products WHERE id=?", (pid,), one=True)
    return render_template("product_edit.html", cats=cats, p=p, settings=SET)
@app.route("/products/del/<int:pid>")
def products_del(pid):
    if not require_login(): return redirect(url_for("login"))
    exec_("DELETE FROM products WHERE id=?", (pid,))
    return redirect(url_for("products"))
@app.route("/orders")
def orders():
    if not require_login(): return redirect(url_for("login"))
    orders = q("SELECT * FROM orders ORDER BY id DESC")
    return render_template("orders.html", orders=orders, settings=SET)
@app.route("/orders/<int:oid>")
def order_detail(oid):
    if not require_login(): return redirect(url_for("login"))
    order = q("SELECT * FROM orders WHERE id=?", (oid,), one=True)
    items = q("""SELECT oi.*, p.name_ru FROM order_items oi JOIN products p ON p.id=oi.product_id WHERE order_id=?""", (oid,))
    return render_template("order_detail.html", order=order, items=items, settings=SET)
def tg_send(chat_id: int, text: str):
    url = f"https://api.telegram.org/bot{SET.bot_token}/sendMessage"
    try:
        requests.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"}, timeout=5)
    except Exception as e:
        logger.error("sendMessage error: %s", e)
@app.route("/orders/<int:oid>/status", methods=["POST"])
def orders_status(oid):
    if not require_login(): return redirect(url_for("login"))
    status = request.form.get("status")
    exec_("UPDATE orders SET status=? WHERE id=?", (status, oid))
    order = q("SELECT user_id FROM orders WHERE id=?", (oid,), one=True)
    if order:
        label = "Передано в доставку" if status=="delivery" else "Собираем ваш заказ"
        tg_send(order["user_id"], f"Статус обновлён: {label}")
    return redirect(url_for("order_detail", oid=oid))
@app.route("/orders/<int:oid>/tracking", methods=["POST"])
def orders_tracking(oid):
    if not require_login(): return redirect(url_for("login"))
    tracking = request.form.get("tracking","").strip()
    exec_("UPDATE orders SET tracking=? WHERE id=?", (tracking, oid))
    order = q("SELECT user_id FROM orders WHERE id=?", (oid,), one=True)
    if order and tracking:
        tg_send(order["user_id"], f"🔗 Трек по заказу #{oid}: {tracking}")
    return redirect(url_for("order_detail", oid=oid))
if __name__ == "__main__":
    app.run(host=SET.web_host, port=SET.web_port, debug=False)
