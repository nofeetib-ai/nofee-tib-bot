import aiosqlite, os
from .config import get_settings
SETTINGS = get_settings()

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, lang TEXT NOT NULL DEFAULT 'uz');
CREATE TABLE IF NOT EXISTS categories( id INTEGER PRIMARY KEY AUTOINCREMENT, name_uz TEXT NOT NULL, name_ru TEXT NOT NULL );
CREATE TABLE IF NOT EXISTS products(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 category_id INTEGER NOT NULL,
 name_uz TEXT NOT NULL,
 name_ru TEXT NOT NULL,
 price INTEGER NOT NULL,
 desc_uz TEXT NOT NULL,
 desc_ru TEXT NOT NULL,
 photo_file_id TEXT,
 photo_path TEXT,
 FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS carts( user_id INTEGER NOT NULL, product_id INTEGER NOT NULL, qty INTEGER NOT NULL, PRIMARY KEY(user_id, product_id) );
CREATE TABLE IF NOT EXISTS orders(
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 user_id INTEGER NOT NULL,
 name TEXT NOT NULL,
 phone TEXT NOT NULL,
 address TEXT,
 location_lat REAL,
 location_lon REAL,
 status TEXT NOT NULL,
 created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
 tracking TEXT,
 receipt_file_id TEXT
);
CREATE TABLE IF NOT EXISTS order_items( order_id INTEGER NOT NULL, product_id INTEGER NOT NULL, qty INTEGER NOT NULL, price INTEGER NOT NULL, PRIMARY KEY(order_id, product_id) );
CREATE TABLE IF NOT EXISTS admin_sessions( chat_id INTEGER PRIMARY KEY, logged_in INTEGER NOT NULL DEFAULT 0 );
"""

async def create_schema():
    os.makedirs(os.path.dirname(SETTINGS.db_path), exist_ok=True)
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.executescript(SCHEMA_SQL)
        await db.commit()

async def get_user_lang(user_id:int)->str:
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur=await db.execute("SELECT lang FROM users WHERE user_id=?", (user_id,)); row=await cur.fetchone()
        if row: return row[0]
        await db.execute("INSERT INTO users(user_id,lang) VALUES(?,?)",(user_id, SETTINGS.default_lang))
        await db.commit(); return SETTINGS.default_lang

async def set_user_lang(user_id:int, lang:str):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("INSERT INTO users(user_id,lang) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang",(user_id,lang))
        await db.commit()

async def list_categories():
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory=aiosqlite.Row; cur=await db.execute("SELECT * FROM categories ORDER BY id"); return await cur.fetchall()

async def add_category(name_uz:str,name_ru:str)->int:
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        cur=await db.execute("INSERT INTO categories(name_uz,name_ru) VALUES(?,?)",(name_uz,name_ru)); await db.commit(); return cur.lastrowid

async def delete_category(cat_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("DELETE FROM categories WHERE id=?", (cat_id,)); await db.commit()

async def list_products_by_category(cat_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory=aiosqlite.Row; cur=await db.execute("SELECT * FROM products WHERE category_id=? ORDER BY id",(cat_id,)); return await cur.fetchall()

async def add_product(category_id:int,name_uz:str,name_ru:str,price:int,desc_uz:str,desc_ru:str,photo_file_id:str|None,photo_path:str|None)->int:
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        cur=await db.execute("INSERT INTO products(category_id,name_uz,name_ru,price,desc_uz,desc_ru,photo_file_id,photo_path) VALUES(?,?,?,?,?,?,?,?)",
            (category_id,name_uz,name_ru,price,desc_uz,desc_ru,photo_file_id,photo_path)); await db.commit(); return cur.lastrowid

async def update_product_file_id(prod_id:int, file_id:str):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("UPDATE products SET photo_file_id=? WHERE id=?", (file_id, prod_id)); await db.commit()

async def update_product(prod_id:int, category_id:int,name_uz:str,name_ru:str,price:int,desc_uz:str,desc_ru:str,photo_path:str|None):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("UPDATE products SET category_id=?, name_uz=?, name_ru=?, price=?, desc_uz=?, desc_ru=?, photo_path=? WHERE id=?",
            (category_id,name_uz,name_ru,price,desc_uz,desc_ru,photo_path, prod_id)); await db.commit()

async def delete_product(prod_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("DELETE FROM products WHERE id=?", (prod_id,)); await db.commit()

async def get_product(prod_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory=aiosqlite.Row; cur=await db.execute("SELECT * FROM products WHERE id=?", (prod_id,)); return await cur.fetchone()

async def cart_add(user_id:int, product_id:int, qty:int=1):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("INSERT INTO carts(user_id,product_id,qty) VALUES(?,?,?) ON CONFLICT(user_id,product_id) DO UPDATE SET qty=qty+excluded.qty",(user_id,product_id,qty)); await db.commit()

async def cart_set_qty(user_id:int, product_id:int, qty:int):
    if qty<=0: return await cart_remove(user_id,product_id)
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("UPDATE carts SET qty=? WHERE user_id=? AND product_id=?", (qty,user_id,product_id)); await db.commit()

async def cart_remove(user_id:int, product_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("DELETE FROM carts WHERE user_id=? AND product_id=?", (user_id,product_id)); await db.commit()

async def cart_clear(user_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("DELETE FROM carts WHERE user_id=?", (user_id,)); await db.commit()

async def cart_items(user_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory=aiosqlite.Row
        cur=await db.execute("SELECT p.id as product_id,p.name_uz,p.name_ru,p.price,c.qty FROM carts c JOIN products p ON p.id=c.product_id WHERE c.user_id=? ORDER BY p.id",(user_id,)); return await cur.fetchall()

async def create_order(user_id:int,name:str,phone:str,address:str,loc_lat:float,loc_lon:float,receipt_file_id:str|None)->int:
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        cur=await db.execute("INSERT INTO orders(user_id,name,phone,address,location_lat,location_lon,status,receipt_file_id) VALUES(?,?,?,?,?,?,'paid',?)",
            (user_id,name,phone,address,loc_lat,loc_lon,receipt_file_id))
        order_id=cur.lastrowid
        cur2=await db.execute("SELECT product_id,qty FROM carts WHERE user_id=?", (user_id,)); rows=await cur2.fetchall()
        for r in rows:
            curp=await db.execute("SELECT price FROM products WHERE id=?", (r[0],)); prow=await curp.fetchone(); price=prow[0] if prow else 0
            await db.execute("INSERT INTO order_items(order_id,product_id,qty,price) VALUES(?,?,?,?)",(order_id,r[0],r[1],price))
        await db.execute("DELETE FROM carts WHERE user_id=?", (user_id,)); await db.commit(); return order_id

async def get_order(order_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory=aiosqlite.Row; cur=await db.execute("SELECT * FROM orders WHERE id=?", (order_id,)); return await cur.fetchone()

async def list_order_items(order_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory=aiosqlite.Row
        cur=await db.execute("""
            SELECT oi.product_id, oi.qty, oi.price,
                   p.name_uz, p.name_ru
            FROM order_items oi
            JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id=? ORDER BY oi.product_id
        """, (order_id,))
        return await cur.fetchall()

async def list_user_orders(user_id:int):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory=aiosqlite.Row; cur=await db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC",(user_id,)); return await cur.fetchall()

async def list_all_orders():
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory=aiosqlite.Row; cur=await db.execute("SELECT * FROM orders ORDER BY id DESC"); return await cur.fetchall()

async def set_order_status(order_id:int, status:str):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("UPDATE orders SET status=? WHERE id=?", (status,order_id)); await db.commit()

async def set_order_tracking(order_id:int, tracking:str):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("UPDATE orders SET tracking=? WHERE id=?", (tracking,order_id)); await db.commit()

async def save_order_receipt(order_id:int, file_id:str):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute("UPDATE orders SET receipt_file_id=? WHERE id=?", (file_id,order_id)); await db.commit()

async def admin_is_logged(chat_id:int)->bool:
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT logged_in FROM admin_sessions WHERE chat_id=?", (chat_id,))
        row = await cur.fetchone()
        return bool(row[0]) if row else False

async def admin_set_logged(chat_id:int, value:bool):
    async with aiosqlite.connect(SETTINGS.db_path) as db:
        await db.execute(
            "INSERT INTO admin_sessions(chat_id, logged_in) VALUES(?, ?) "
            "ON CONFLICT(chat_id) DO UPDATE SET logged_in=excluded.logged_in",
            (chat_id, 1 if value else 0)
        )
        await db.commit()
