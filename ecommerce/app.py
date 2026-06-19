from flask import Flask, render_template, redirect, request, jsonify, session, flash
from config import Config
from models import db, Product, Cart, User, Order, OrderItem
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config.from_object(Config)

app.secret_key = "secret123"
db.init_app(app)

# ---------------- HOME ----------------
@app.route('/')
def home():
    if not session.get('user_id'):
        return redirect('/login')

    products = Product.query.all()
    return render_template('index.html', products=products)

# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])

        if User.query.filter_by(username=username).first():
            flash("User already exists")
            return redirect('/register')

        db.session.add(User(username=username, password=password))
        db.session.commit()

        flash("Registered successfully")
        return redirect('/login')

    return render_template('register.html')

# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if not user:
            flash("User not found")
            return redirect('/login')

        if not check_password_hash(user.password, password):
            flash("Wrong password")
            return redirect('/login')

        session['user_id'] = user.id
        session['username'] = user.username

        flash("Login successful")
        return redirect('/')

    return render_template('login.html')

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully")
    return redirect('/login')

# ---------------- ADD TO CART ----------------
@app.route('/add/<int:id>')
def add_to_cart(id):
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    item = Cart.query.filter_by(product_id=id, user_id=user_id).first()

    if item:
        item.quantity += 1
    else:
        db.session.add(Cart(product_id=id, quantity=1, user_id=user_id))

    db.session.commit()
    return redirect('/')

# ---------------- CART ----------------
@app.route('/cart')
def cart():
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    items = db.session.query(Product, Cart).join(
        Cart, Product.id == Cart.product_id
    ).filter(Cart.user_id == user_id).all()

    total = sum(p.price * c.quantity for p, c in items)

    return render_template('cart.html', items=items, total=total)

# ---------------- INCREASE ----------------
@app.route('/increase/<int:id>')
def increase(id):
    user_id = session.get('user_id')

    item = Cart.query.filter_by(product_id=id, user_id=user_id).first()
    if item:
        item.quantity += 1
        db.session.commit()

    return redirect('/cart')

# ---------------- DECREASE ----------------
@app.route('/decrease/<int:id>')
def decrease(id):
    user_id = session.get('user_id')

    item = Cart.query.filter_by(product_id=id, user_id=user_id).first()
    if item:
        item.quantity -= 1
        if item.quantity <= 0:
            db.session.delete(item)
        db.session.commit()

    return redirect('/cart')

# ---------------- REMOVE ----------------
@app.route('/remove/<int:id>')
def remove(id):
    user_id = session.get('user_id')

    item = Cart.query.filter_by(product_id=id, user_id=user_id).first()
    if item:
        db.session.delete(item)
        db.session.commit()

    return redirect('/cart')

# ---------------- CHECKOUT ----------------
@app.route('/checkout')
def checkout():
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    items = db.session.query(Product, Cart).join(
        Cart, Product.id == Cart.product_id
    ).filter(Cart.user_id == user_id).all()

    if not items:
        flash("Cart is empty")
        return redirect('/cart')

    total = sum(p.price * c.quantity for p, c in items)

    # Create order
    order = Order(user_id=user_id, total=total)
    db.session.add(order)
    db.session.commit()

    # Add order items
    for p, c in items:
        db.session.add(OrderItem(
            order_id=order.id,
            product_id=p.id,
            quantity=c.quantity
        ))

    # Clear cart
    Cart.query.filter_by(user_id=user_id).delete()
    db.session.commit()

    flash("Order placed successfully")
    return redirect('/orders')

# ---------------- ORDERS (WITH ITEMS) ----------------
@app.route('/orders')
def orders():
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    orders = Order.query.filter_by(user_id=user_id)\
                        .order_by(Order.id.desc()).all()

    order_data = []

    for o in orders:
        items = db.session.query(Product, OrderItem).join(
            OrderItem, Product.id == OrderItem.product_id
        ).filter(OrderItem.order_id == o.id).all()

        order_data.append({
            "order": o,
            "items": items
        })

    return render_template('orders.html', orders=order_data)

# ---------------- AJAX SEARCH ----------------
@app.route('/search_ajax')
def search_ajax():
    query = request.args.get('q', '')

    products = Product.query.filter(
        Product.name.ilike(f"%{query}%")
    ).all()

    return jsonify([
        {"id": p.id, "name": p.name, "price": p.price, "image": p.image}
        for p in products
    ])

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True, host='0.0.0.0')