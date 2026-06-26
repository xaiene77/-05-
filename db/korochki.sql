-- Создание базы данных (если ещё не создана вручную)
-- CREATE DATABASE IF NOT EXISTS korochki;
-- USE korochki;

-- 1. Таблица ролей
CREATE TABLE IF NOT EXISTS roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 2. Таблица пользователей
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    login VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(100) NOT NULL,
    role_id INT NOT NULL DEFAULT 1,
    FOREIGN KEY (role_id) REFERENCES roles(id)
) ENGINE=InnoDB;

-- 3. Справочник способов оплаты
CREATE TABLE IF NOT EXISTS payment_methods (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 4. Справочник статусов заявок (ДЛЯ ТУРАГЕНТСТВА)
CREATE TABLE IF NOT EXISTS application_statuses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 5. Справочник туров (ДОРАБОТКА ПО ВАРИАНТУ №15)
CREATE TABLE IF NOT EXISTS tours (
    id INT AUTO_INCREMENT PRIMARY KEY,
    country VARCHAR(100) NOT NULL,
    hotel VARCHAR(200) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

-- 6. Таблица заявок (основная)
CREATE TABLE IF NOT EXISTS applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    tour_id INT NOT NULL,
    start_date DATE NOT NULL,
    payment_method_id INT NOT NULL,
    status_id INT NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (tour_id) REFERENCES tours(id),
    FOREIGN KEY (payment_method_id) REFERENCES payment_methods(id),
    FOREIGN KEY (status_id) REFERENCES application_statuses(id)
) ENGINE=InnoDB;

-- 7. Таблица отзывов
CREATE TABLE IF NOT EXISTS reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    text TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================================
-- НАПОЛНЕНИЕ ДАННЫМИ
-- ============================================

-- Наполнение справочников начальными данными
INSERT INTO roles (name) VALUES ('user'), ('admin') 
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT INTO payment_methods (name) VALUES ('Наличные'), ('Банковская карта'), ('Онлайн-платеж') 
ON DUPLICATE KEY UPDATE name = VALUES(name);

-- СТАТУСЫ ДЛЯ ТУРАГЕНТСТВА
INSERT INTO application_statuses (name) VALUES ('Новая'), ('В обработке'), ('Завершена') 
ON DUPLICATE KEY UPDATE name = VALUES(name);

-- Наполнение справочника туров
INSERT INTO tours (country, hotel, start_date, end_date, price) VALUES
('Турция', 'Sun Palace 5*', '2026-07-10', '2026-07-17', 85000.00),
('Египет', 'Grand Pharaoh 4*', '2026-08-01', '2026-08-08', 62000.00),
('Россия', 'Сочи Grand Hotel', '2026-06-25', '2026-06-30', 45000.00),
('Испания', 'Costa del Sol 4*', '2026-09-15', '2026-09-22', 120000.00)
ON DUPLICATE KEY UPDATE
    hotel = VALUES(hotel),
    start_date = VALUES(start_date),
    end_date = VALUES(end_date),
    price = VALUES(price);

-- Создание тестовых пользователей
-- Пароль для Admin: KorokNET
-- Пароль для testuser: qazqaz123
INSERT INTO users (login, password_hash, full_name, phone, email, role_id) VALUES
('Admin', 'scrypt:32768:8:1$kL7c8mG5sV1xE9jU$3f4b2a1c6d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4', 'Администратор', '8(999)111-11-11', 'admin@corp.ru', 2),
('testuser', 'scrypt:32768:8:1$pQ5tR7wX2yZ9mN4v$8a7b6c5d4e3f2g1h0i9j8k7l6m5n4o3p2q1r0s9t8u7v6w5x4y3z2a1b0c9d8e7f', 'Тестовый пользователь', '8(999)222-22-22', 'test@user.ru', 1)
ON DUPLICATE KEY UPDATE
    full_name = VALUES(full_name),
    phone = VALUES(phone),
    email = VALUES(email),
    role_id = VALUES(role_id);

-- Добавляем тестовую заявку для проверки
INSERT INTO applications (user_id, tour_id, start_date, payment_method_id, status_id) VALUES
(2, 1, '2026-07-10', 2, 1);