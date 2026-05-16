# Smart Hotel Management System
**Design and Development of a Smart Hotel Management System with Automated Reservation and Billing Process**

---

## Features
- **Login / Authentication** — Admin and Staff roles
- **Dashboard** — Real-time stats (rooms, guests, revenue, reservations)
- **Room Management** — Add, edit, delete rooms; track status (Available / Occupied / Under Maintenance)
- **Guest Records** — Full guest info with ID verification
- **Reservations** — Book rooms, check availability, Check-In / Check-Out / Cancel
- **Automated Billing** — Auto-computes room charges, extras, 12% tax, discounts
- **Payments** — Multiple payment methods (Cash, GCash, Maya, Card, etc.)
- **Reports** — Monthly revenue, room occupancy, top guests
- **Staff Management** — Admin can add/manage staff accounts

---

## Setup Instructions

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure your database
Open `config.py` and set your MySQL password:
```python
DB_PASSWORD = "your_actual_password_here"
```

### 3. Set up the database
```bash
mysql -u root -p < database.sql
```
Or open MySQL and run the contents of `database.sql` manually.

### 4. Run the application
```bash
python app.py
```

### 5. Open in your browser
```
http://localhost:5000
```

### Default Login
- **Username:** admin
- **Password:** admin123

---

## File Structure
```
smart_hotel_system/
├── config.py          ← Edit this: MySQL password & settings
├── app.py             ← Main Flask application
├── database.sql       ← Run this to create the database
├── requirements.txt   ← Python packages needed
├── static/
│   └── style.css      ← Stylesheet
└── templates/
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── rooms.html / room_form.html
    ├── guests.html / guest_form.html
    ├── reservations.html / reservation_form.html
    ├── billing.html / pay_bill.html
    ├── reports.html
    └── staff.html / staff_form.html
```
