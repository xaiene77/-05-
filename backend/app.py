from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
import re
import os

app = Flask(__name__, static_folder='../frontend', static_url_path='')
CORS(app)

# --- Конфигурация базы данных ---
DB_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "",  # Укажите ваш пароль, если он есть
    "database": "korochki",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

# --- Вспомогательные функции ---
def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

def validate_login(login):
    return bool(re.match(r'^[A-Za-z0-9]{6,}$', login))

def validate_password(password):
    return len(password) >= 8

def validate_full_name(name):
    return bool(re.match(r'^[А-Яа-яЁё\s\-]+$', name))

def validate_phone(phone):
    return bool(re.match(r'^8\(\d{3}\)\d{3}-\d{2}-\d{2}$', phone))

def validate_email(email):
    return bool(re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email))

# --- Маршруты для статических файлов (HTML) ---
@app.route('/')
@app.route('/<path:path>')
def serve_static(path='login.html'):
    if path != "" and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'login.html')

# --- API: Регистрация ---
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    login = data.get('login')
    password = data.get('password')
    full_name = data.get('full_name')
    phone = data.get('phone')
    email = data.get('email')

    # 1. Валидация на сервере
    if not all([login, password, full_name, phone, email]):
        return jsonify({"error": "Все поля обязательны для заполнения"}), 400
    if not validate_login(login):
        return jsonify({"error": "Логин должен содержать минимум 6 символов (латиница и цифры)"}), 400
    if not validate_password(password):
        return jsonify({"error": "Пароль должен содержать минимум 8 символов"}), 400
    if not validate_full_name(full_name):
        return jsonify({"error": "ФИО должно содержать только кириллицу и пробелы"}), 400
    if not validate_phone(phone):
        return jsonify({"error": "Телефон должен быть в формате 8(XXX)XXX-XX-XX"}), 400
    if not validate_email(email):
        return jsonify({"error": "Некорректный формат email"}), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            # Проверка на уникальность логина и email
            cursor.execute("SELECT id FROM users WHERE login = %s OR email = %s", (login, email))
            if cursor.fetchone():
                return jsonify({"error": "Пользователь с таким логином или email уже существует"}), 400

            # Хеширование пароля
            hashed_password = generate_password_hash(password)
            # Вставка нового пользователя
            cursor.execute(
                "INSERT INTO users (login, password_hash, full_name, phone, email, role_id) VALUES (%s, %s, %s, %s, %s, 1)",
                (login, hashed_password, full_name, phone, email)
            )
            connection.commit()
            new_user_id = cursor.lastrowid
            return jsonify({"success": True, "user_id": new_user_id, "message": "Регистрация успешна!"}), 201
    except Exception as e:
        return jsonify({"error": f"Ошибка сервера: {str(e)}"}), 500
    finally:
        connection.close()

# --- API: Авторизация ---
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    login = data.get('login')
    password = data.get('password')

    if not login or not password:
        return jsonify({"error": "Логин и пароль обязательны"}), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, login, password_hash, role_id, full_name FROM users WHERE login = %s",
                (login,)
            )
            user = cursor.fetchone()
            if not user or not check_password_hash(user['password_hash'], password):
                return jsonify({"error": "Неверный логин или пароль"}), 401

            # Успешный вход
            return jsonify({
                "success": True,
                "user_id": user['id'],
                "login": user['login'],
                "role_id": user['role_id'],
                "full_name": user['full_name']
            }), 200
    except Exception as e:
        return jsonify({"error": f"Ошибка сервера: {str(e)}"}), 500
    finally:
        connection.close()

# --- API: Получение списка туров (для формы создания заявки) ---
@app.route('/api/tours', methods=['GET'])
def get_tours():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, country, hotel, start_date, end_date, price FROM tours WHERE is_active = 1")
            tours = cursor.fetchall()
            # Преобразуем даты в строки для JSON
            for tour in tours:
                tour['start_date'] = tour['start_date'].strftime('%Y-%m-%d')
                tour['end_date'] = tour['end_date'].strftime('%Y-%m-%d')
            return jsonify(tours), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        connection.close()

# --- API: Создание заявки ---
@app.route('/api/applications', methods=['POST'])
def create_application():
    data = request.get_json()
    user_id = data.get('user_id')
    tour_id = data.get('tour_id')
    start_date = data.get('start_date')
    payment_method_id = data.get('payment_method_id')

    if not all([user_id, tour_id, start_date, payment_method_id]):
        return jsonify({"error": "Все поля обязательны для заполнения"}), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            # Проверяем существование пользователя
            cursor.execute("SELECT id FROM users WHERE id = %s", (user_id,))
            if not cursor.fetchone():
                return jsonify({"error": "Пользователь не найден"}), 404

            # Проверяем существование тура
            cursor.execute("SELECT id, start_date FROM tours WHERE id = %s", (tour_id,))
            tour = cursor.fetchone()
            if not tour:
                return jsonify({"error": "Тур не найден"}), 404

            # Вставляем заявку
            cursor.execute(
                "INSERT INTO applications (user_id, tour_id, start_date, payment_method_id, status_id) VALUES (%s, %s, %s, %s, 1)",
                (user_id, tour_id, start_date, payment_method_id)
            )
            connection.commit()
            return jsonify({"success": True, "application_id": cursor.lastrowid}), 201
    except Exception as e:
        return jsonify({"error": f"Ошибка сервера: {str(e)}"}), 500
    finally:
        connection.close()

# --- API: Получение заявок текущего пользователя ---
@app.route('/api/applications/my', methods=['GET'])
def get_my_applications():
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({"error": "Необходимо передать user_id"}), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT a.id, a.start_date, a.created_at,
                       t.country, t.hotel, t.start_date as tour_start, t.end_date as tour_end, t.price,
                       pm.name as payment_method,
                       s.name as status
                FROM applications a
                JOIN tours t ON a.tour_id = t.id
                JOIN payment_methods pm ON a.payment_method_id = pm.id
                JOIN application_statuses s ON a.status_id = s.id
                WHERE a.user_id = %s
                ORDER BY a.created_at DESC
            """, (user_id,))
            applications = cursor.fetchall()
            for app in applications:
                app['start_date'] = app['start_date'].strftime('%Y-%m-%d') if app['start_date'] else None
                app['created_at'] = app['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                app['tour_start'] = app['tour_start'].strftime('%Y-%m-%d') if app['tour_start'] else None
                app['tour_end'] = app['tour_end'].strftime('%Y-%m-%d') if app['tour_end'] else None
                app['price'] = float(app['price']) if app['price'] else 0
            return jsonify(applications), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        connection.close()

# --- API: Получение всех заявок (для администратора) ---
@app.route('/api/admin/applications', methods=['GET'])
def get_all_applications():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT a.id, a.start_date, a.created_at,
                       u.login as user_login, u.full_name as user_full_name,
                       t.country, t.hotel, t.price,
                       pm.name as payment_method,
                       s.name as status,
                       a.user_id
                FROM applications a
                JOIN users u ON a.user_id = u.id
                JOIN tours t ON a.tour_id = t.id
                JOIN payment_methods pm ON a.payment_method_id = pm.id
                JOIN application_statuses s ON a.status_id = s.id
                ORDER BY a.created_at DESC
            """)
            applications = cursor.fetchall()
            for app in applications:
                app['start_date'] = app['start_date'].strftime('%Y-%m-%d') if app['start_date'] else None
                app['created_at'] = app['created_at'].strftime('%Y-%m-%d %H:%M:%S')
                app['price'] = float(app['price']) if app['price'] else 0
            return jsonify(applications), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        connection.close()

# --- API: Изменение статуса заявки (админ) ---
@app.route('/api/admin/applications/<int:app_id>/status', methods=['PATCH'])
def update_application_status(app_id):
    data = request.get_json()
    status_id = data.get('status_id')
    if not status_id:
        return jsonify({"error": "Необходимо передать status_id"}), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            # Проверяем, что статус существует
            cursor.execute("SELECT id FROM application_statuses WHERE id = %s", (status_id,))
            if not cursor.fetchone():
                return jsonify({"error": "Статус не найден"}), 404

            cursor.execute(
                "UPDATE applications SET status_id = %s WHERE id = %s",
                (status_id, app_id)
            )
            connection.commit()
            if cursor.rowcount == 0:
                return jsonify({"error": "Заявка не найдена"}), 404
            return jsonify({"success": True, "message": "Статус обновлён"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        connection.close()

# --- API: Добавление отзыва ---
@app.route('/api/reviews', methods=['POST'])
def add_review():
    data = request.get_json()
    user_id = data.get('user_id')
    text = data.get('text')

    if not user_id or not text:
        return jsonify({"error": "Все поля обязательны"}), 400

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO reviews (user_id, text) VALUES (%s, %s)",
                (user_id, text)
            )
            connection.commit()
            return jsonify({"success": True, "review_id": cursor.lastrowid}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        connection.close()

if __name__ == '__main__':
    app.run(debug=True, port=5000)