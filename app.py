from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from datetime import date, timedelta
import config

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

# ─── Database Connection ─────────────────────────────────────────────────────

def get_db():
    return mysql.connector.connect(
        host=config.DB_HOST,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME
    )

# ─── Decorators ───────────────────────────────────────────────────────────────

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'Admin':
            flash('Access denied. Admins only.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated

# ─── Auth Routes ──────────────────────────────────────────────────────────────

@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username  = request.form['username']
        password  = request.form['password']
        role_tab  = request.form.get('role_tab', 'admin')
        expected_role = 'Admin' if role_tab == 'admin' else 'Staff'

        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        user = cursor.fetchone()
        db.close()

        if user:
            if user['role'] != expected_role:
                flash(f'This account is not a {expected_role}. Please use the correct tab.', 'error')
                return render_template('login.html')
            session['user_id']   = user['id']
            session['username']  = user['username']
            session['full_name'] = user['full_name']
            session['role']      = user['role']
            return redirect(url_for('dashboard'))

        flash('Invalid username or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ─── Dashboard ────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM rooms")
    total_rooms = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM rooms WHERE status='Available'")
    available_rooms = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM rooms WHERE status='Occupied'")
    occupied_rooms = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM reservations WHERE status IN ('Pending','Confirmed')")
    pending_reservations = cursor.fetchone()['total']

    cursor.execute("SELECT COALESCE(SUM(total_amount),0) AS total FROM billing WHERE payment_status='Paid'")
    total_revenue = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM guests")
    total_guests = cursor.fetchone()['total']

    cursor.execute("""
        SELECT r.id, CONCAT(g.first_name,' ',g.last_name) AS guest_name,
               rm.room_number, rm.room_type, r.checkin_date, r.checkout_date, r.status
        FROM reservations r
        JOIN guests g ON g.id = r.guest_id
        JOIN rooms rm ON rm.id = r.room_id
        ORDER BY r.created_at DESC LIMIT 5
    """)
    recent_reservations = cursor.fetchall()
    db.close()

    return render_template('dashboard.html',
        total_rooms=total_rooms,
        available_rooms=available_rooms,
        occupied_rooms=occupied_rooms,
        pending_reservations=pending_reservations,
        total_revenue=total_revenue,
        total_guests=total_guests,
        recent_reservations=recent_reservations
    )

# ─── Rooms ────────────────────────────────────────────────────────────────────

@app.route('/rooms')
@login_required
def rooms():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM rooms ORDER BY room_number")
    all_rooms = cursor.fetchall()
    db.close()
    return render_template('rooms.html', rooms=all_rooms)

@app.route('/rooms/add', methods=['GET', 'POST'])
@admin_required
def add_room():
    if request.method == 'POST':
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO rooms (room_number, room_type, price, status, floor, description) VALUES (%s,%s,%s,%s,%s,%s)",
            (request.form['room_number'], request.form['room_type'], request.form['price'],
             request.form['status'], request.form['floor'], request.form['description'])
        )
        db.commit()
        db.close()
        flash('Room added successfully!', 'success')
        return redirect(url_for('rooms'))
    return render_template('room_form.html', room=None)

@app.route('/rooms/edit/<int:room_id>', methods=['GET', 'POST'])
@admin_required
def edit_room(room_id):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    if request.method == 'POST':
        cursor.execute(
            "UPDATE rooms SET room_number=%s, room_type=%s, price=%s, status=%s, floor=%s, description=%s WHERE id=%s",
            (request.form['room_number'], request.form['room_type'], request.form['price'],
             request.form['status'], request.form['floor'], request.form['description'], room_id)
        )
        db.commit()
        db.close()
        flash('Room updated successfully!', 'success')
        return redirect(url_for('rooms'))
    cursor.execute("SELECT * FROM rooms WHERE id=%s", (room_id,))
    room = cursor.fetchone()
    db.close()
    return render_template('room_form.html', room=room)

@app.route('/rooms/delete/<int:room_id>')
@admin_required
def delete_room(room_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM rooms WHERE id=%s", (room_id,))
    db.commit()
    db.close()
    flash('Room deleted.', 'info')
    return redirect(url_for('rooms'))

# ─── Guests ───────────────────────────────────────────────────────────────────

@app.route('/guests')
@login_required
def guests():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM guests ORDER BY last_name")
    all_guests = cursor.fetchall()
    db.close()
    return render_template('guests.html', guests=all_guests)

@app.route('/guests/add', methods=['GET', 'POST'])
@login_required
def add_guest():
    if request.method == 'POST':
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO guests (first_name, last_name, email, phone, address, id_type, id_number) VALUES (%s,%s,%s,%s,%s,%s,%s)",
            (request.form['first_name'], request.form['last_name'], request.form['email'],
             request.form['phone'], request.form['address'], request.form['id_type'], request.form['id_number'])
        )
        db.commit()
        db.close()
        flash('Guest added successfully!', 'success')
        return redirect(url_for('guests'))
    return render_template('guest_form.html', guest=None)

@app.route('/guests/edit/<int:guest_id>', methods=['GET', 'POST'])
@login_required
def edit_guest(guest_id):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    if request.method == 'POST':
        cursor.execute(
            "UPDATE guests SET first_name=%s, last_name=%s, email=%s, phone=%s, address=%s, id_type=%s, id_number=%s WHERE id=%s",
            (request.form['first_name'], request.form['last_name'], request.form['email'],
             request.form['phone'], request.form['address'], request.form['id_type'], request.form['id_number'], guest_id)
        )
        db.commit()
        db.close()
        flash('Guest updated!', 'success')
        return redirect(url_for('guests'))
    cursor.execute("SELECT * FROM guests WHERE id=%s", (guest_id,))
    guest = cursor.fetchone()
    db.close()
    return render_template('guest_form.html', guest=guest)

# ─── Reservations ─────────────────────────────────────────────────────────────

@app.route('/reservations')
@login_required
def reservations():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT r.id, CONCAT(g.first_name,' ',g.last_name) AS guest_name,
               g.phone, rm.room_number, rm.room_type, rm.price,
               r.checkin_date, r.checkout_date, r.status, r.special_request, r.created_at
        FROM reservations r
        JOIN guests g  ON g.id  = r.guest_id
        JOIN rooms  rm ON rm.id = r.room_id
        ORDER BY r.created_at DESC
    """)
    all_reservations = cursor.fetchall()
    db.close()
    return render_template('reservations.html', reservations=all_reservations)

@app.route('/reservations/add', methods=['GET', 'POST'])
@login_required
def add_reservation():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    if request.method == 'POST':
        guest_id      = request.form['guest_id']
        room_id       = request.form['room_id']
        checkin_date  = request.form['checkin_date']
        checkout_date = request.form['checkout_date']
        special_req   = request.form.get('special_request', '')

        cursor.execute("""
            SELECT id FROM reservations
            WHERE room_id=%s AND status IN ('Confirmed','Checked In')
            AND NOT (checkout_date <= %s OR checkin_date >= %s)
        """, (room_id, checkin_date, checkout_date))
        conflict = cursor.fetchone()
        if conflict:
            flash('Room is not available for the selected dates.', 'error')
        else:
            cursor.execute(
                "INSERT INTO reservations (guest_id, room_id, checkin_date, checkout_date, status, special_request) VALUES (%s,%s,%s,%s,'Confirmed',%s)",
                (guest_id, room_id, checkin_date, checkout_date, special_req)
            )
            db.commit()
            res_id = cursor.lastrowid
            cursor.execute("SELECT price FROM rooms WHERE id=%s", (room_id,))
            room   = cursor.fetchone()
            from datetime import datetime
            ci     = datetime.strptime(checkin_date, '%Y-%m-%d').date()
            co     = datetime.strptime(checkout_date, '%Y-%m-%d').date()
            nights = max((co - ci).days, 1)
            room_charge = float(room['price']) * nights
            tax_amount  = round(room_charge * 0.12, 2)
            total       = round(room_charge + tax_amount, 2)
            cursor.execute(
                "INSERT INTO billing (reservation_id, room_charge, tax_amount, total_amount) VALUES (%s,%s,%s,%s)",
                (res_id, room_charge, tax_amount, total)
            )
            db.commit()
            flash('Reservation confirmed and billing created!', 'success')
            db.close()
            return redirect(url_for('reservations'))

    cursor.execute("SELECT id, CONCAT(first_name,' ',last_name) AS full_name FROM guests ORDER BY last_name")
    all_guests = cursor.fetchall()
    cursor.execute("SELECT id, room_number, room_type, price FROM rooms WHERE status='Available' ORDER BY room_number")
    available_rooms = cursor.fetchall()
    db.close()
    return render_template('reservation_form.html', guests=all_guests, rooms=available_rooms)

@app.route('/reservations/checkin/<int:res_id>')
@login_required
def checkin(res_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE reservations SET status='Checked In' WHERE id=%s", (res_id,))
    cursor.execute("""
        UPDATE rooms SET status='Occupied'
        WHERE id = (SELECT room_id FROM reservations WHERE id=%s)
    """, (res_id,))
    db.commit()
    db.close()
    flash('Guest checked in!', 'success')
    return redirect(url_for('reservations'))

@app.route('/reservations/checkout/<int:res_id>')
@login_required
def checkout(res_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE reservations SET status='Checked Out' WHERE id=%s", (res_id,))
    cursor.execute("""
        UPDATE rooms SET status='Available'
        WHERE id = (SELECT room_id FROM reservations WHERE id=%s)
    """, (res_id,))
    db.commit()
    db.close()
    flash('Guest checked out!', 'success')
    return redirect(url_for('reservations'))

@app.route('/reservations/cancel/<int:res_id>')
@login_required
def cancel_reservation(res_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE reservations SET status='Cancelled' WHERE id=%s", (res_id,))
    cursor.execute("""
        UPDATE rooms SET status='Available'
        WHERE id = (SELECT room_id FROM reservations WHERE id=%s)
    """, (res_id,))
    db.commit()
    db.close()
    flash('Reservation cancelled.', 'info')
    return redirect(url_for('reservations'))

# ─── Billing ──────────────────────────────────────────────────────────────────

@app.route('/billing')
@login_required
def billing():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT b.*, CONCAT(g.first_name,' ',g.last_name) AS guest_name,
               rm.room_number, rm.room_type,
               r.checkin_date, r.checkout_date, r.status AS res_status
        FROM billing b
        JOIN reservations r ON r.id = b.reservation_id
        JOIN guests g  ON g.id  = r.guest_id
        JOIN rooms  rm ON rm.id = r.room_id
        ORDER BY b.created_at DESC
    """)
    all_billing = cursor.fetchall()
    db.close()
    return render_template('billing.html', billing=all_billing)

@app.route('/billing/pay/<int:bill_id>', methods=['GET', 'POST'])
@login_required
def pay_bill(bill_id):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    if request.method == 'POST':
        extra    = float(request.form.get('extra_charges', 0))
        discount = float(request.form.get('discount', 0))
        method   = request.form['payment_method']
        cursor.execute("SELECT * FROM billing WHERE id=%s", (bill_id,))
        bill = cursor.fetchone()
        room_charge = float(bill['room_charge'])
        tax_amount  = round((room_charge + extra - discount) * 0.12, 2)
        total       = round(room_charge + extra - discount + tax_amount, 2)
        cursor.execute("""
            UPDATE billing SET extra_charges=%s, discount=%s, tax_amount=%s,
            total_amount=%s, payment_status='Paid', payment_method=%s, paid_at=NOW()
            WHERE id=%s
        """, (extra, discount, tax_amount, total, method, bill_id))
        db.commit()
        db.close()
        flash('Payment recorded successfully!', 'success')
        return redirect(url_for('billing'))

    cursor.execute("""
        SELECT b.*, CONCAT(g.first_name,' ',g.last_name) AS guest_name,
               rm.room_number, r.checkin_date, r.checkout_date
        FROM billing b
        JOIN reservations r ON r.id = b.reservation_id
        JOIN guests g  ON g.id  = r.guest_id
        JOIN rooms  rm ON rm.id = r.room_id
        WHERE b.id=%s
    """, (bill_id,))
    bill = cursor.fetchone()
    db.close()
    return render_template('pay_bill.html', bill=bill)

# ─── Reports (Admin only) ─────────────────────────────────────────────────────

@app.route('/reports')
@admin_required
def reports():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT DATE_FORMAT(paid_at,'%Y-%m') AS month,
               SUM(total_amount) AS revenue, COUNT(*) AS transactions
        FROM billing WHERE payment_status='Paid'
        GROUP BY month ORDER BY month DESC LIMIT 12
    """)
    monthly_revenue = cursor.fetchall()

    cursor.execute("""
        SELECT rm.room_type, COUNT(*) AS bookings
        FROM reservations r JOIN rooms rm ON rm.id=r.room_id
        WHERE r.status IN ('Checked In','Checked Out')
        GROUP BY rm.room_type
    """)
    room_occupancy = cursor.fetchall()

    cursor.execute("""
        SELECT CONCAT(g.first_name,' ',g.last_name) AS guest_name,
               COUNT(r.id) AS total_stays,
               COALESCE(SUM(b.total_amount),0) AS total_spent
        FROM guests g
        LEFT JOIN reservations r ON r.guest_id=g.id
        LEFT JOIN billing b ON b.reservation_id=r.id AND b.payment_status='Paid'
        GROUP BY g.id ORDER BY total_stays DESC LIMIT 5
    """)
    top_guests = cursor.fetchall()
    db.close()

    return render_template('reports.html',
        monthly_revenue=monthly_revenue,
        room_occupancy=room_occupancy,
        top_guests=top_guests
    )

# ─── Staff Management (Admin only) ────────────────────────────────────────────

@app.route('/staff')
@admin_required
def staff():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT id, username, full_name, role, created_at FROM users ORDER BY created_at")
    all_staff = cursor.fetchall()
    db.close()
    return render_template('staff.html', staff=all_staff)

@app.route('/staff/add', methods=['GET', 'POST'])
@admin_required
def add_staff():
    if request.method == 'POST':
        db = get_db()
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO users (username, password, full_name, role) VALUES (%s,%s,%s,%s)",
            (request.form['username'], request.form['password'],
             request.form['full_name'], request.form['role'])
        )
        db.commit()
        db.close()
        flash('Staff account created!', 'success')
        return redirect(url_for('staff'))
    return render_template('staff_form.html')

if __name__ == '__main__':
    app.run(debug=config.DEBUG, port=config.PORT)