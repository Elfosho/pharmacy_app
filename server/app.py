import os
import json
import uuid
import secrets
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

PORT = int(os.environ.get('PORT', 4000))
data_file = os.path.join(os.path.dirname(__file__), 'data', 'store.json')
public_dir = os.path.join(os.path.dirname(__file__), 'public')
tokens = {}  # token -> userId
email_tokens = {}  # emailToken -> userId
DISCOUNT_RATE = 0.1
DISCOUNT_PRICE = 499
USER_CONFIRM_STATUS = "completed"

# Mock email function
def send_email(to, subject, html):
    print("=" * 60)
    print("EMAIL УВЕДОМЛЕНИЕ")
    print(f"Кому: {to}")
    print(f"Тема: {subject}")
    print("-" * 60)
    print(html)
    print("=" * 60)

def send_order_delivered_email(email, order):
    subject = "Ваш заказ доставлен! 🎉"
    html = f"""
    <h2>Здравствуйте!</h2>
    <p>Ваш заказ <strong>{order['id']}</strong> успешно доставлен!</p>
    <p><strong>Статус доставки:</strong> {order['deliveryStatus']}</p>
    <p><strong>Сумма заказа:</strong> {order['total']} ₽</p>
    <p>Вы можете подтвердить получение заказа в личном кабинете.</p>
    <p>С уважением,<br>Команда Зелёной Аптеки</p>
    """
    send_email(email, subject, html)

def send_email_confirmation(email, token):
    base_url = os.environ.get('BASE_URL', f'http://localhost:{PORT}')
    confirm_url = f'{base_url}/confirm-email.html?token={token}'
    subject = "Подтвердите ваш email"
    html = f"""
    <h2>Добро пожаловать в Зелёную Аптеку!</h2>
    <p>Для завершения регистрации подтвердите ваш email адрес.</p>
    <p><a href="{confirm_url}" style="display: inline-block; padding: 12px 24px; background: #10b981; color: white; text-decoration: none; border-radius: 6px;">Подтвердить email</a></p>
    <p>Или скопируйте эту ссылку в браузер:</p>
    <p>{confirm_url}</p>
    <p>С уважением,<br>Команда Зелёной Аптеки</p>
    """
    send_email(email, subject, html)

def read_store():
    try:
        with open(data_file, 'r', encoding='utf8') as f:
            data = json.load(f)
        ensure_admin_user(data)
        return data
    except Exception as e:
        print(f"Error reading store: {e}")
        raise

def ensure_admin_user(store):
    admin_email = os.environ.get('ADMIN_EMAIL')
    admin_password = os.environ.get('ADMIN_PASSWORD')
    if admin_email and admin_password:
        existing = next((u for u in store['users'] if u['role'] == 'admin'), None)
        if existing:
            if existing['email'] != admin_email or existing['password'] != admin_password:
                print("Updating admin from env")
                existing['email'] = admin_email
                existing['password'] = admin_password
                write_store(store)
        else:
            print(f"Creating admin from env: {admin_email}")
            new_admin = {
                'id': 'admin',
                'email': admin_email,
                'password': admin_password,
                'role': 'admin',
                'discountCard': True,
                'emailVerified': True
            }
            store['users'].append(new_admin)
            write_store(store)

def write_store(store):
    with open(data_file, 'w', encoding='utf8') as f:
        json.dump(store, f, ensure_ascii=False, indent=2)

def get_token():
    auth = request.headers.get('Authorization', '')
    if not auth.startswith('Bearer '):
        return None
    token = auth[7:]
    return token if token in tokens else None

@app.route('/health')
@app.route('/api/health')
def health():
    return jsonify({'status': 'ok', 'port': PORT, 'timestamp': datetime.utcnow().isoformat()})

@app.route('/')
def index():
    return send_from_directory(public_dir, 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory(public_dir, path)

@app.route('/api/auth', methods=['POST'])
def auth_login():
    store = read_store()
    data = request.get_json()
    user = next((u for u in store['users'] if u['email'] == data['email'] and u['password'] == data['password']), None)
    if not user:
        return jsonify({'error': 'Неверные данные'}), 401
    token = secrets.token_urlsafe(32)
    tokens[token] = user['id']
    return jsonify({'token': token, 'role': user['role'], 'email': user['email'], 'discountCard': user.get('discountCard', False)})

@app.route('/api/register', methods=['POST'])
def register():
    store = read_store()
    data = request.get_json()
    if not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email и пароль обязательны'}), 400
    if any(u['email'] == data['email'] for u in store['users']):
        return jsonify({'error': 'Email уже зарегистрирован'}), 409
    new_user = {
        'id': str(uuid.uuid4()),
        'email': data['email'],
        'password': data['password'],
        'role': 'user',
        'discountCard': False,
        'emailVerified': False
    }
    store['users'].append(new_user)
    write_store(store)
    email_token = secrets.token_hex(32)
    email_tokens[email_token] = new_user['id']
    send_email_confirmation(data['email'], email_token)
    token = secrets.token_urlsafe(32)
    tokens[token] = new_user['id']
    return jsonify({
        'token': token,
        'role': new_user['role'],
        'email': new_user['email'],
        'discountCard': False,
        'emailVerified': False,
        'message': 'На ваш email отправлено письмо для подтверждения'
    }), 201

@app.route('/api/confirm-email', methods=['POST'])
def confirm_email():
    data = request.get_json()
    token = data.get('token')
    if not token or token not in email_tokens:
        return jsonify({'error': 'Неверный токен подтверждения'}), 400
    user_id = email_tokens[token]
    store = read_store()
    user = next((u for u in store['users'] if u['id'] == user_id), None)
    if not user:
        return jsonify({'error': 'Пользователь не найден'}), 404
    user['emailVerified'] = True
    email_tokens.pop(token)
    write_store(store)
    return jsonify({'message': 'Email успешно подтверждён'})

@app.route('/api/me', methods=['GET'])
def me():
    token = get_token()
    if not token:
        return jsonify({'error': 'Требуется вход'}), 401
    store = read_store()
    user = next((u for u in store['users'] if u['id'] == tokens[token]), None)
    if not user:
        return jsonify({'error': 'Сессия невалидна'}), 401
    return jsonify({'email': user['email'], 'role': user['role'], 'discountCard': user.get('discountCard', False)})

@app.route('/api/products', methods=['GET', 'POST'])
@app.route('/api/products/<product_id>', methods=['GET', 'PUT', 'DELETE'])
def products(product_id=None):
    store = read_store()
    if request.method == 'GET':
        if product_id:
            product = next((p for p in store['products'] if p['id'] == product_id), None)
            return jsonify(product) if product else ('', 404)
        return jsonify(store['products'])
    
    token = get_token()
    user_id = tokens.get(token)
    user = next((u for u in store['users'] if u['id'] == user_id), None)
    if not user or user['role'] != 'admin':
        return jsonify({'error': 'Требуется админ'}), 403
    
    if request.method == 'POST':
        data = request.get_json()
        new_prod = {**data, 'id': data.get('id') or str(uuid.uuid4())}
        store['products'].append(new_prod)
        write_store(store)
        return jsonify(new_prod), 201
    
    if request.method == 'PUT' and product_id:
        data = request.get_json()
        idx = next((i for i, p in enumerate(store['products']) if p['id'] == product_id), None)
        if idx is None:
            return '', 404
        store['products'][idx] = {**store['products'][idx], **data, 'id': product_id}
        write_store(store)
        return jsonify(store['products'][idx])
    
    if request.method == 'DELETE' and product_id:
        idx = next((i for i, p in enumerate(store['products']) if p['id'] == product_id), None)
        if idx is None:
            return '', 404
        store['products'].pop(idx)
        write_store(store)
        return '', 204

@app.route('/api/orders', methods=['GET', 'POST'])
@app.route('/api/orders/<order_id>', methods=['GET', 'PUT'])
def orders(order_id=None):
    store = read_store()
    if request.method == 'GET' and order_id:
        token = get_token()
        if not token:
            return jsonify({'error': 'Требуется вход'}), 401
        user_id = tokens[token]
        user = next((u for u in store['users'] if u['id'] == user_id), None)
        order = next((o for o in store['orders'] if o['id'] == order_id), None)
        if not order:
            return '', 404
        if user['role'] != 'admin' and order['userId'] != user_id:
            return jsonify({'error': 'Нет доступа'}), 403
        return jsonify(order)
    
    if request.method == 'GET':
        token = get_token()
        if not token:
            return jsonify({'error': 'Требуется вход'}), 401
        user_id = tokens[token]
        user = next((u for u in store['users'] if u['id'] == user_id), None)
        orders_list = store['orders'] if user['role'] == 'admin' else [o for o in store['orders'] if o['userId'] == user_id]
        return jsonify(orders_list)
    
    if request.method == 'POST':
        data = request.get_json()
        token = get_token()
        user_id = tokens.get(token, 'guest')
        user = next((u for u in store['users'] if u['id'] == user_id), None)
        has_discount = user and user.get('discountCard', False)
        discount = DISCOUNT_RATE if has_discount else 0
        total_raw = data.get('total', 0)
        total = int(total_raw * (1 - discount))
        order = {
            'id': f'ord-{int(datetime.utcnow().timestamp() * 1000)}',
            'createdAt': datetime.utcnow().isoformat(),
            'updatedAt': datetime.utcnow().isoformat(),
            'items': data.get('items', []),
            'contact': data.get('contact', {}),
            'status': 'new',
            'deliveryStatus': data.get('deliveryStatus', 'Готовится к отправке'),
            'total': total,
            'discountApplied': discount > 0,
            'userId': user_id
        }
        # Update product order counts
        for item in order.items:
            prod = next((p for p in store['products'] if p['id'] == item['id']), None)
            if prod:
                prod['orderCount'] = prod.get('orderCount', 0) + item.get('qty', 1)
        store['orders'].append(order)
        write_store(store)
        return jsonify(order), 201
    
    if request.method == 'PUT' and order_id:
        token = get_token()
        if not token:
            return jsonify({'error': 'Требуется вход'}), 401
        user_id = tokens[token]
        user = next((u for u in store['users'] if u['id'] == user_id), None)
        data = request.get_json()
        order = next((o for o in store['orders'] if o['id'] == order_id), None)
        if not order:
            return '', 404
        old_status = order['status']
        if user and user['role'] != 'admin':
            if order['userId'] != user_id:
                return jsonify({'error': 'Нет доступа'}), 403
            if data.get('confirm') and order['status'] == 'delivered':
                order['status'] = USER_CONFIRM_STATUS
                order['deliveryStatus'] = data.get('deliveryStatus', 'Получено')
                order['updatedAt'] = datetime.utcnow().isoformat()
                write_store(store)
                return jsonify(order)
            return jsonify({'error': 'Нет доступа'}), 403
        if not user or user['role'] != 'admin':
            return jsonify({'error': 'Требуется админ'}), 403
        if 'status' in data:
            order['status'] = data['status']
        if 'deliveryStatus' in data:
            order['deliveryStatus'] = data['deliveryStatus']
        order['updatedAt'] = datetime.utcnow().isoformat()
        if old_status != 'delivered' and order['status'] == 'delivered':
            order_user = next((u for u in store['users'] if u['id'] == order['userId']), None)
            if order_user and order_user.get('email'):
                send_order_delivered_email(order_user['email'], order)
        write_store(store)
        return jsonify(order)

@app.route('/api/discount/purchase', methods=['POST'])
def purchase_discount():
    token = get_token()
    if not token:
        return jsonify({'error': 'Требуется вход'}), 401
    store = read_store()
    user = next((u for u in store['users'] if u['id'] == tokens[token]), None)
    if not user:
        return jsonify({'error': 'Сессия невалидна'}), 401
    if user.get('discountCard', False):
        return jsonify({'error': 'Карта уже активна'}), 409
    user['discountCard'] = True
    write_store(store)
    return jsonify({'success': True, 'discountRate': DISCOUNT_RATE, 'price': DISCOUNT_PRICE})

@app.route('/api/upload', methods=['POST'])
def upload():
    token = get_token()
    user_id = tokens.get(token)
    user = next((u for u in read_store()['users'] if u['id'] == user_id), None)
    if not user or user['role'] != 'admin':
        return jsonify({'error': 'Требуется админ'}), 403
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ['.jpg', '.jpeg', '.png', '.webp', '.gif']:
        return jsonify({'error': 'Invalid format. Use JPG, PNG, WEBP or GIF'}), 400
    
    upload_dir = os.path.join(os.path.dirname(__file__), 'public', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    unique_name = f"{int(datetime.utcnow().timestamp() * 1000)}-{secrets.token_hex(8)}{ext}"
    file_path = os.path.join(upload_dir, unique_name)
    file.save(file_path)
    image_url = f'/uploads/{unique_name}'
    return jsonify({'url': image_url})

@app.route('/api/payments/checkout', methods=['POST'])
def payments_checkout():
    data = request.get_json()
    return jsonify({
        'status': 'success',
        'amount': data.get('amount'),
        'paymentId': f'pay-{int(datetime.utcnow().timestamp() * 1000)}'
    })

if __name__ == '__main__':
    print(f"Server started on port {PORT}")
    print(f"Рабочая директория: {os.path.dirname(__file__)}")
    print(f"Данные: {data_file}")
    print(f"Статика: {public_dir}")
    print(f"API и статика доступны на http://0.0.0.0:{PORT}")
    try:
        if os.path.exists(data_file):
            print("Data file exists")
        else:
            print(f"Data file not found: {data_file}")
        if os.path.exists(public_dir):
            files = os.listdir(public_dir)
            print(f"Static directory exists, files: {len(files)}")
        else:
            print(f"Static directory not found: {public_dir}")
    except Exception as e:
        print(f"Error checking files: {e}")
    app.run(host='0.0.0.0', port=PORT, debug=False)