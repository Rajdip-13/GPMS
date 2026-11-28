"""GPMS with MongoDB Atlas. To use it: rename this file to app.py (keep the old one as app_sqlite.py)."""
import os
import certifi
from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import MongoClient
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
CATEGORIES = ["Birthday", "Wedding", "Anniversary", "Festival", "Corporate"]
STATUSES = ["Pending", "Packed", "Delivered"]

client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"), serverSelectionTimeoutMS=8000, tlsCAFile=certifi.where())
mdb = client[os.getenv("MONGO_DB", "gpms")]
gifts_col, orders_col = mdb.gifts, mdb.orders


# ---------- Helpers ----------
def fix(doc):
    """Turn Mongo's _id into a string 'id' so the templates work unchanged."""
    if doc:
        doc["id"] = str(doc.pop("_id"))
    return doc


def to_oid(value):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def get_gift(gid):
    o = to_oid(gid)
    return fix(gifts_col.find_one({"_id": o})) if o else None


def init_db():
    try:
        if gifts_col.count_documents({}) == 0:
            gifts_col.insert_many([
                {"name": "Chocolate Hamper", "category": "Festival", "price": 799, "stock": 24, "description": "Assorted chocolates in a gift basket."},
                {"name": "Photo Frame Set", "category": "Anniversary", "price": 499, "stock": 3, "description": "Set of three wooden frames."},
                {"name": "Personalised Mug", "category": "Birthday", "price": 299, "stock": 40, "description": "Ceramic mug with a name of your choice."},
                {"name": "Brass Diya Set", "category": "Wedding", "price": 1199, "stock": 12, "description": "Handcrafted brass diyas, set of six."},
                {"name": "Desk Organiser", "category": "Corporate", "price": 649, "stock": 8, "description": "Wooden organiser for pens and cards."}])
    except Exception as e:
        print("\nCould not connect to MongoDB Atlas.\n"
              "Check MONGO_URI in .env and add your IP under Atlas > Network Access.\n\n", e)
        raise SystemExit(1)


def cart_items():
    items, total = [], 0
    for gid, qty in session.get("cart", {}).items():
        gift = get_gift(gid)
        if gift:
            sub = gift["price"] * qty
            total += sub
            items.append({"gift": gift, "qty": qty, "subtotal": sub})
    return items, total


@app.context_processor
def inject():
    return {"categories": CATEGORIES, "cart_count": sum(session.get("cart", {}).values())}


# ---------- Shop pages ----------
@app.route("/")
def index():
    q, cat = request.args.get("q", "").strip(), request.args.get("category", "")
    query = {"name": {"$regex": q, "$options": "i"}} if q else {}
    if cat:
        query["category"] = cat
    return render_template("index.html", gifts=[fix(d) for d in gifts_col.find(query)], q=q, cat=cat)


@app.route("/product/<gid>")
def product(gid):
    gift = get_gift(gid)
    if not gift:
        abort(404)
    return render_template("product.html", gift=gift)


@app.route("/cart")
def cart():
    items, total = cart_items()
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/add/<gid>", methods=["POST"])
def cart_add(gid):
    gift = get_gift(gid)
    if not gift:
        abort(404)
    cart = session.get("cart", {})
    qty = max(1, int(request.form.get("qty", 1))) + cart.get(gid, 0)
    if qty > gift["stock"]:
        flash(f"Only {gift['stock']} of {gift['name']} in stock.")
        return redirect(url_for("product", gid=gid))
    cart[gid] = qty
    session["cart"] = cart
    flash(f"{gift['name']} added to cart.")
    return redirect(url_for("cart"))


@app.route("/cart/remove/<gid>", methods=["POST"])
def cart_remove(gid):
    cart = session.get("cart", {})
    cart.pop(gid, None)
    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, total = cart_items()
    if not items:
        flash("Your cart is empty. Add a gift first.")
        return redirect(url_for("index"))
    if request.method == "POST":
        name, phone, address = (request.form.get(k, "").strip() for k in ("name", "phone", "address"))
        if not (name and phone and address):
            flash("Enter your name, phone and address to place the order.")
            return render_template("checkout.html", items=items, total=total)
        for it in items:
            if it["qty"] > it["gift"]["stock"]:
                flash(f"Only {it['gift']['stock']} of {it['gift']['name']} left. Update your cart.")
                return redirect(url_for("cart"))
        res = orders_col.insert_one({
            "number": orders_col.count_documents({}) + 1,
            "customer": name, "phone": phone, "address": address, "total": total,
            "status": "Pending", "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "items": [{"gift_id": it["gift"]["id"], "name": it["gift"]["name"],
                       "price": it["gift"]["price"], "qty": it["qty"]} for it in items]})
        for it in items:
            gifts_col.update_one({"_id": ObjectId(it["gift"]["id"])}, {"$inc": {"stock": -it["qty"]}})
        session["cart"] = {}
        return redirect(url_for("success", oid=str(res.inserted_id)))
    return render_template("checkout.html", items=items, total=total)


@app.route("/success/<oid>")
def success(oid):
    o = to_oid(oid)
    order = fix(orders_col.find_one({"_id": o})) if o else None
    if not order:
        abort(404)
    return render_template("success.html", order=order)


# ---------- Admin ----------
def is_admin():
    return session.get("admin") is True


@app.route("/admin")
def admin():
    if not is_admin():
        return render_template("admin.html", logged_in=False)
    return render_template(
        "admin.html", logged_in=True, statuses=STATUSES,
        gifts=[fix(d) for d in gifts_col.find().sort("_id", 1)],
        orders=[fix(d) for d in orders_col.find().sort("_id", -1)])


@app.route("/admin/login", methods=["POST"])
def admin_login():
    if request.form.get("password") == ADMIN_PASSWORD:
        session["admin"] = True
    else:
        flash("Wrong password. Try again.")
    return redirect(url_for("admin"))


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("index"))


@app.route("/admin/gift/add", methods=["POST"])
def admin_add_gift():
    if not is_admin():
        abort(403)
    f = request.form
    try:
        name = f["name"].strip()
        if not name:
            raise ValueError
        gifts_col.insert_one({"name": name, "category": f["category"], "price": int(f["price"]),
                              "stock": int(f["stock"]), "description": f.get("description", "")})
        flash("Gift added.")
    except (KeyError, ValueError):
        flash("Enter a name, price and stock as numbers.")
    return redirect(url_for("admin"))


@app.route("/admin/gift/<gid>/delete", methods=["POST"])
def admin_delete_gift(gid):
    if not is_admin():
        abort(403)
    gifts_col.delete_one({"_id": to_oid(gid)})
    flash("Gift deleted.")
    return redirect(url_for("admin"))


@app.route("/admin/order/<oid>/status", methods=["POST"])
def admin_order_status(oid):
    if not is_admin():
        abort(403)
    status = request.form.get("status")
    if status in STATUSES:
        orders_col.update_one({"_id": to_oid(oid)}, {"$set": {"status": status}})
    return redirect(url_for("admin"))


init_db()

if __name__ == "__main__":
   app.run(debug=True, port=5001)

