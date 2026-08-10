-- SQL Script to initialize Water Can Booking Database

CREATE DATABASE IF NOT EXISTS watercan_booking;
USE watercan_booking;

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    status VARCHAR(20) DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Admins Table
CREATE TABLE IF NOT EXISTS admins (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL
);

-- Water Cans Table
CREATE TABLE IF NOT EXISTS water_cans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    stock INT NOT NULL DEFAULT 0,
    description TEXT,
    image_url VARCHAR(255)
);

-- Orders Table
CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    address TEXT NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(50) DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Insert Sample Data
INSERT INTO admins (username, password, email) VALUES ('admin', 'admin123', 'admin@waterbook.com')
ON DUPLICATE KEY UPDATE username=username;

INSERT INTO water_cans (name, price, stock, description) VALUES 
('Standard 20L Can', 50.00, 100, 'RO Purified Drinking Water'),
('Premium 20L Can', 80.00, 50, 'Mineral Rich Alkaline Water'),
('Corporate 20L Bundle', 450.00, 20, 'Pack of 10 Standard Cans')
ON DUPLICATE KEY UPDATE name=name;

INSERT INTO users (id, name, email, password, phone) VALUES
(1, 'user', 'user@gmail.com', '123', '1234567890'),
(3, 'sanjith', 'sanjith@gmail.com', '123', '9003669096')
ON DUPLICATE KEY UPDATE email=email;
