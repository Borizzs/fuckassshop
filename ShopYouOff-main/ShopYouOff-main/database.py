"""
database.py - MongoDB backend for the ShopVerse Tkinter E-Commerce App
Requires: pip install pymongo
"""

import hashlib
from datetime import datetime
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError
from bson import ObjectId
import re

MONGO_URI = "mongodb://localhost:27017/"
DB_NAME   = "shopverse"

_client = None
_db     = None


def get_db():
    global _client, _db
    if _db is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        _db = _client[DB_NAME]
    return _db


def _oid(val):
    if isinstance(val, ObjectId):
        return val
    try:
        return ObjectId(str(val))
    except Exception:
        return val


def _clean(doc: dict) -> dict:
    if doc is None:
        return None
    out = {}
    for k, v in doc.items():
        if isinstance(v, ObjectId):
            out[k] = str(v)
        elif isinstance(v, datetime):
            out[k] = v.strftime("%Y-%m-%d %H:%M:%S")
        else:
            out[k] = v
    if "_id" in out and "id" not in out:
        out["id"] = out["_id"]
    return out


def _next_id(collection_name: str) -> int:
    db = get_db()
    result = db.counters.find_one_and_update(
        {"_id": collection_name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=True,
    )
    return result["seq"]


def init_db():
    db = get_db()

    # Create collection indexes
    db.users.create_index("username", unique=True)
    db.users.create_index("email",    unique=True)
    db.products.create_index("id",    unique=True)
    db.categories.create_index("id",  unique=True)
    db.categories.create_index("name", unique=True)
    db.orders.create_index("id",      unique=True)
    db.cart.create_index([("user_id", ASCENDING), ("product_id", ASCENDING)], unique=True)
    db.wishlist.create_index([("user_id", ASCENDING), ("product_id", ASCENDING)], unique=True)
    db.comments.create_index([("product_id", ASCENDING), ("created_at", DESCENDING)])

    # Pre-seed auto-increment counters sequence safely
    for counter_name in ["products", "categories", "orders"]:
        if db.counters.count_documents({"_id": counter_name}) == 0:
            db.counters.insert_one({"_id": counter_name, "seq": 0})

    # Seed Categories
    if db.categories.count_documents({}) == 0:
        cats = [
            ("Electronics", "⚡"), ("Clothing", "👕"), ("Books", "📚"),
            ("Home & Garden","🏡"), ("Sports","⚽"), ("Beauty","💄"),
            ("Toys","🧸"), ("Food","🍕"),
        ]
        for name, icon in cats:
            db.categories.insert_one({"id": _next_id("categories"), "name": name, "icon": icon})

    cat_map = {c["name"]: c["id"] for c in db.categories.find()}

    # Seed Admin Account
    if db.users.count_documents({"username": "admin"}) == 0:
        db.users.insert_one({
            "username": "admin", "password": hash_password("admin123"),
            "email": "admin@shop.com", "full_name": "Admin User",
            "role": "admin", "wallet_balance": 0.0, "created_at": datetime.now(),
        })

    # Seed Basic Catalog Data
    if db.products.count_documents({}) == 0:
        raw = [
            ("Wireless Headphones","Premium noise-cancelling over-ear headphones with 30h battery",89.99,50,"Electronics","🎧",4.7, "images/headphones.webp"),
            ("Smart Watch","Fitness tracker with heart rate monitor and GPS",199.99,30,"Electronics","⌚",4.5, "images/watch.webp"),
            ("Laptop Stand","Adjustable aluminum laptop stand for ergonomic working",39.99,100,"Home & Garden","💻",4.6, "images/stand.webp"),
        ]
        for name, desc, price, stock, cat_name, emoji, rating, image_url in raw:
            db.products.insert_one({
                "id": _next_id("products"), "name": name, "description": desc,
                "price": price, "stock": stock, "category_id": cat_map.get(cat_name),
                "image_emoji": emoji, "image_url": image_url, "rating": rating,
                "seller_id": "admin", "created_at": datetime.now(),
            })

    print("[ShopVerse] MongoDB connected, indexes built, and sequences ready.")


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def register_user(username, password, email, full_name, role="customer"):
    try:
        if role not in ["customer", "seller", "admin"]:
            role = "customer"
        get_db().users.insert_one({
            "username": username, "password": hash_password(password),
            "email": email, "full_name": full_name,
            "role": role, "wallet_balance": 0.0, "created_at": datetime.now(),
        })
        return True, "Account created successfully!"
    except DuplicateKeyError:
        return False, "Username or email already exists."


def login_user(username, password):
    doc = get_db().users.find_one({"username": username, "password": hash_password(password)})
    return _clean(doc) if doc else None


def get_products(search="", category_id=None):
    db = get_db()
    query = {}
    if search:
        pattern = re.compile(search, re.IGNORECASE)
        query["$or"] = [{"name": pattern}, {"description": pattern}]
    if category_id is not None:
        query["category_id"] = category_id

    cat_map = {c["id"]: c for c in db.categories.find()}
    results = []
    for p in db.products.find(query).sort("id", ASCENDING):
        doc = _clean(p)
        cat = cat_map.get(doc.get("category_id"))
        doc["category_name"] = cat["name"] if cat else ""
        doc["category_icon"] = cat["icon"] if cat else "📦"
        results.append(doc)
    return results


def get_product(product_id):
    db = get_db()
    p = db.products.find_one({"id": int(product_id)})
    if not p:
        return None
    doc = _clean(p)
    cat = db.categories.find_one({"id": doc.get("category_id")})
    doc["category_name"] = cat["name"] if cat else ""
    doc["category_icon"] = cat["icon"] if cat else "📦"
    return doc


def get_categories():
    return [_clean(c) for c in get_db().categories.find().sort("name", ASCENDING)]


def add_to_cart(user_id, product_id, quantity=1):
    get_db().cart.update_one(
        {"user_id": str(user_id), "product_id": int(product_id)},
        {"$inc": {"quantity": quantity}},
        upsert=True,
    )


def get_cart(user_id):
    db = get_db()
    items = []
    for c in db.cart.find({"user_id": str(user_id)}):
        p = db.products.find_one({"id": c["product_id"]})
        if not p:
            continue
        items.append({
            "id": str(c["_id"]), "quantity": c["quantity"],
            "product_id": p["id"], "name": p["name"],
            "price": p["price"], "image_emoji": p["image_emoji"], "stock": p["stock"],
        })
    return items


def update_cart_qty(cart_id, quantity):
    db = get_db()
    if quantity <= 0:
        db.cart.delete_one({"_id": _oid(cart_id)})
    else:
        db.cart.update_one({"_id": _oid(cart_id)}, {"$set": {"quantity": quantity}})


def remove_from_cart(cart_id):
    get_db().cart.delete_one({"_id": _oid(cart_id)})


def clear_cart(user_id):
    get_db().cart.delete_many({"user_id": str(user_id)})


def get_cart_count(user_id):
    return sum(c.get("quantity", 0) for c in get_db().cart.find({"user_id": str(user_id)}))


def place_order(user_id, address):
    """FIXED: Works seamlessly on standalone database servers without replica sets."""
    cart = get_cart(user_id)
    if not cart:
        return None
    total    = sum(i["price"] * i["quantity"] for i in cart)
    order_id = _next_id("orders")
    db       = get_db()

    items_docs = []
    for item in cart:
        original_prod = db.products.find_one({"id": item["product_id"]})
        seller_id = original_prod.get("seller_id", "admin") if original_prod else "admin"

        items_docs.append({
            "product_id": item["product_id"], "quantity": item["quantity"],
            "price": item["price"], "name": item["name"], "image_emoji": item["image_emoji"],
            "seller_id": str(seller_id)
        })
        
        # Adjust store inventory volumes
        db.products.update_one({"id": item["product_id"]}, {"$inc": {"stock": -item["quantity"]}})
        db.products.update_one({"id": item["product_id"], "stock": {"$lt": 0}}, {"$set": {"stock": 0}})

        # route funds to merchant wallet balance
        earnings = item["price"] * item["quantity"]
        db.users.update_one({"_id": _oid(seller_id)}, {"$inc": {"wallet_balance": earnings}}, upsert=True)

    db.orders.insert_one({
        "id": order_id, "user_id": str(user_id), "total": total,
        "status": "completed", "address": address,
        "items": items_docs, "created_at": datetime.now(),
    })
    
    clear_cart(user_id)
    return order_id


def get_orders(user_id):
    return [_clean(o) for o in get_db().orders.find({"user_id": str(user_id)}).sort("created_at", DESCENDING)]


def get_order_items(order_id):
    order = get_db().orders.find_one({"id": int(order_id)})
    return order.get("items", []) if order else []


def toggle_wishlist(user_id, product_id):
    db  = get_db()
    key = {"user_id": str(user_id), "product_id": int(product_id)}
    if db.wishlist.find_one(key):
        db.wishlist.delete_one(key)
        return False
    db.wishlist.insert_one(key)
    return True


def get_wishlist(user_id):
    db      = get_db()
    cat_map = {c["id"]: c for c in db.categories.find()}
    items   = []
    for w in db.wishlist.find({"user_id": str(user_id)}):
        p = db.products.find_one({"id": w["product_id"]})
        if not p:
            continue
        doc = _clean(p)
        cat = cat_map.get(doc.get("category_id"))
        doc["category_name"] = cat["name"] if cat else ""
        items.append(doc)
    return items


def is_wishlisted(user_id, product_id):
    return get_db().wishlist.find_one({"user_id": str(user_id), "product_id": int(product_id)}) is not None


def admin_add_product(name, description, price, stock, category_id, emoji, seller_id="admin"):
    pid = _next_id("products")
    get_db().products.insert_one({
        "id": pid, "name": name, "description": description,
        "price": float(price), "stock": int(stock),
        "category_id": category_id, "image_emoji": emoji,
        "image_url": "", "rating": 5.0, "seller_id": str(seller_id), "created_at": datetime.now(),
    })


def admin_update_product(product_id, name, description, price, stock, category_id, emoji):
    get_db().products.update_one(
        {"id": int(product_id)},
        {"$set": {"name": name, "description": description, "price": float(price),
                  "stock": int(stock), "category_id": category_id, "image_emoji": emoji}},
    )


def admin_delete_product(product_id):
    get_db().products.delete_one({"id": int(product_id)})


def seller_get_stats(seller_id):
    db = get_db()
    str_sid = str(seller_id)
    all_orders = list(db.orders.find({"items.seller_id": str_sid}))
    
    total_revenue = 0
    total_units_sold = 0
    
    for order in all_orders:
        if order.get("status") != "cancelled":
            for item in order.get("items", []):
                if item.get("seller_id") == str_sid:
                    total_revenue += (item["price"] * item["quantity"])
                    total_units_sold += item["quantity"]

    product_count = db.products.count_documents({"seller_id": str_sid})
    user_data = db.users.find_one({"_id": _oid(seller_id)})
    wallet = user_data.get("wallet_balance", 0.0) if user_data else 0.0

    return {
        "revenue": total_revenue,
        "units_sold": total_units_sold,
        "products_listed": product_count,
        "wallet_balance": wallet,
        "raw_orders": all_orders
    }


def seller_get_products(seller_id):
    db = get_db()
    cat_map = {c["id"]: c for c in db.categories.find()}
    results = []
    for p in db.products.find({"seller_id": str(seller_id)}).sort("id", ASCENDING):
        doc = _clean(p)
        cat = cat_map.get(doc.get("category_id"))
        doc["category_name"] = cat["name"] if cat else ""
        doc["category_icon"] = cat["icon"] if cat else "📦"
        results.append(doc)
    return results


def admin_get_all_orders():
    db = get_db()
    results = []
    for o in db.orders.find().sort("created_at", DESCENDING):
        doc  = _clean(o)
        user = db.users.find_one({"_id": _oid(doc["user_id"])}) if ObjectId.is_valid(str(doc["user_id"])) else None
        doc["username"] = user["username"] if user else doc.get("user_id", "unknown")
        results.append(doc)
    return results


def admin_get_stats():
    db  = get_db()
    rev = list(db.orders.aggregate([
        {"$match": {"status": {"$ne": "cancelled"}}},
        {"$group": {"_id": None, "total": {"$sum": "$total"}}},
    ]))
    return {
        "revenue":  rev[0]["total"] if rev else 0.0,
        "orders":   db.orders.count_documents({}),
        "users":    db.users.count_documents({"role": "customer"}),
        "products": db.products.count_documents({}),
    }


def add_comment(user_id, product_id, text, rating=None):
    doc = {
        "user_id":    str(user_id),
        "product_id": int(product_id),
        "text":       text.strip(),
        "created_at": datetime.now(),
    }
    if rating is not None:
        doc["rating"] = max(1, min(5, int(rating)))
    get_db().comments.insert_one(doc)


def get_comments(product_id):
    db = get_db()
    results = []
    for c in db.comments.find({"product_id": int(product_id)}).sort("created_at", DESCENDING):
        doc = _clean(c)
        user = db.users.find_one({"_id": _oid(doc["user_id"])}) if ObjectId.is_valid(str(doc["user_id"])) else None
        doc["username"]  = user["username"]  if user else "unknown"
        doc["full_name"] = user["full_name"] if user else "Unknown User"
        results.append(doc)
    return results


def delete_comment(comment_id):
    get_db().comments.delete_one({"_id": _oid(comment_id)})