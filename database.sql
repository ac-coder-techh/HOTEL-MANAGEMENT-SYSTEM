-- ============================================================
--  Smart Hotel Management System — Database Schema
--  Run this file in MySQL to set up the database
-- ============================================================

CREATE DATABASE IF NOT EXISTS smart_hotel_db;
USE smart_hotel_db;

-- Rooms table
CREATE TABLE IF NOT EXISTS rooms (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    room_number VARCHAR(20)  NOT NULL UNIQUE,
    room_type   VARCHAR(50)  NOT NULL,
    price       DECIMAL(10,2) NOT NULL,
    status      ENUM('Available','Occupied','Under Maintenance') DEFAULT 'Available',
    floor       INT DEFAULT 1,
    description TEXT,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Guests table
CREATE TABLE IF NOT EXISTS guests (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    first_name   VARCHAR(100) NOT NULL,
    last_name    VARCHAR(100) NOT NULL,
    email        VARCHAR(150),
    phone        VARCHAR(30),
    address      TEXT,
    id_type      VARCHAR(50),
    id_number    VARCHAR(100),
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Reservations table
CREATE TABLE IF NOT EXISTS reservations (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    guest_id        INT NOT NULL,
    room_id         INT NOT NULL,
    checkin_date    DATE NOT NULL,
    checkout_date   DATE NOT NULL,
    status          ENUM('Pending','Confirmed','Checked In','Checked Out','Cancelled') DEFAULT 'Pending',
    special_request TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (guest_id) REFERENCES guests(id),
    FOREIGN KEY (room_id)  REFERENCES rooms(id)
);

-- Billing table
CREATE TABLE IF NOT EXISTS billing (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id  INT NOT NULL,
    room_charge     DECIMAL(10,2) DEFAULT 0.00,
    extra_charges   DECIMAL(10,2) DEFAULT 0.00,
    discount        DECIMAL(10,2) DEFAULT 0.00,
    tax_rate        DECIMAL(5,2)  DEFAULT 12.00,
    tax_amount      DECIMAL(10,2) DEFAULT 0.00,
    total_amount    DECIMAL(10,2) DEFAULT 0.00,
    payment_status  ENUM('Unpaid','Partial','Paid') DEFAULT 'Unpaid',
    payment_method  VARCHAR(50),
    paid_at         TIMESTAMP NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (reservation_id) REFERENCES reservations(id)
);

-- Users / Staff table (for login)
CREATE TABLE IF NOT EXISTS users (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    username   VARCHAR(100) NOT NULL UNIQUE,
    password   VARCHAR(255) NOT NULL,
    role       ENUM('Admin','Staff') DEFAULT 'Staff',
    full_name  VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert default admin account (password: admin123)
INSERT IGNORE INTO users (username, password, role, full_name)
VALUES ('admin', 'admin123', 'Admin', 'System Administrator');

-- Sample rooms
INSERT IGNORE INTO rooms (room_number, room_type, price, status, floor, description) VALUES
('101', 'Standard',  1500.00, 'Available', 1, 'Comfortable standard room with city view'),
('102', 'Standard',  1500.00, 'Available', 1, 'Comfortable standard room with garden view'),
('201', 'Deluxe',    2500.00, 'Available', 2, 'Spacious deluxe room with balcony'),
('202', 'Deluxe',    2500.00, 'Available', 2, 'Spacious deluxe room with pool view'),
('301', 'Suite',     5000.00, 'Available', 3, 'Luxury suite with lounge area'),
('302', 'Suite',     5000.00, 'Available', 3, 'Luxury suite with panoramic view');
