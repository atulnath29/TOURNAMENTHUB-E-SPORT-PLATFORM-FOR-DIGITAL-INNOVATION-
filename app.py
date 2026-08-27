import os
import uuid
import pymysql

from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.utils import secure_filename
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Database Connection Helper
def get_db_connection():
    return pymysql.connect(
        host=app.config['DB_HOST'],
        user=app.config['DB_USER'],
        password=app.config['DB_PASSWORD'],
        database=app.config['DB_NAME'],
        cursorclass=pymysql.cursors.DictCursor
    )

# Context processor to globally inject settings (like logo_path, site_name)
@app.context_processor
def inject_settings():
    conn = get_db_connection()
    logo_path = 'img/2577bd777a58484af81604470787c2ff.jpg'
    site_name = 'Level Up'
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT key_name, value_text FROM settings WHERE key_name IN ('logo_path', 'site_name')")
            for row in cursor.fetchall():
                if row['key_name'] == 'logo_path':
                    logo_path = row['value_text']
                elif row['key_name'] == 'site_name':
                    site_name = row['value_text']
    except Exception as e:
        pass
    finally:
        conn.close()
    return dict(logo_path=logo_path, site_name=site_name)

def init_db_extensions():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Create admin_subscriptions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admin_subscriptions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    admin_id INT,
                    plan_name VARCHAR(100) NOT NULL,
                    amount DECIMAL(10, 2) DEFAULT 0.00,
                    start_time DATETIME NOT NULL,
                    end_time DATETIME NOT NULL,
                    warning_sent BOOLEAN DEFAULT FALSE,
                    payment_status ENUM('pending', 'approved', 'rejected') DEFAULT 'approved',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (admin_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            # Create support_tickets table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS support_tickets (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT,
                    subject VARCHAR(150) NOT NULL,
                    message TEXT NOT NULL,
                    status ENUM('open', 'resolved') DEFAULT 'open',
                    reply TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            
            # Create settings table for Website Logo Change Control
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS settings (
                    key_name VARCHAR(100) PRIMARY KEY,
                    value_text TEXT
                )
            """)
            cursor.execute("INSERT IGNORE INTO settings (key_name, value_text) VALUES ('logo_path', 'img/2577bd777a58484af81604470787c2ff.jpg')")
            cursor.execute("INSERT IGNORE INTO settings (key_name, value_text) VALUES ('site_name', 'Level Up')")            
            # Add link column to notifications for clickable notifications
            try:
                cursor.execute("ALTER TABLE notifications ADD COLUMN link VARCHAR(255) DEFAULT NULL")
            except Exception:
                pass
            
            # Alter users table to add last_active column for chat online indicator
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")
            except Exception as e:
                pass
                
            # Create admin_plans table for customizable cards
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admin_plans (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    price DECIMAL(10, 2) NOT NULL,
                    duration_days INT NOT NULL,
                    theme_color VARCHAR(50) DEFAULT '#a855f7',
                    features TEXT,
                    daily_tournament_limit INT DEFAULT 5,
                    weekly_tournament_limit INT DEFAULT 20,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Safe Alters in case the table existed previously
            try:
                cursor.execute("ALTER TABLE admin_plans ADD COLUMN daily_tournament_limit INT DEFAULT 5")
            except Exception as e:
                pass
            try:
                cursor.execute("ALTER TABLE admin_plans ADD COLUMN weekly_tournament_limit INT DEFAULT 20")
            except Exception as e:
                pass
            
            # Ensure default admin plans if empty
            cursor.execute("SELECT COUNT(*) as c FROM admin_plans")
            if cursor.fetchone()['c'] == 0:
                cursor.execute("""
                    INSERT INTO admin_plans (name, price, duration_days, theme_color, features, daily_tournament_limit, weekly_tournament_limit)
                    VALUES 
                    ('Basic Admin', 15.00, 7, '#3b82f6', 'Host 3 Tournaments,Basic Chat Moderation,7 Days Duration', 3, 10),
                    ('Pro Admin', 29.00, 14, '#a855f7', 'Host Unlimited Tournaments,Advanced Chat Mod,Custom Profile Badge,14 Days Duration', 10, 40),
                    ('Elite Admin', 59.00, 30, '#f59e0b', 'Priority Owner Support,Elite Badge,Host Tournaments & Giveaways,30 Days Duration', 99, 999)
                """)
                
            # Ensure Owners and Admin accounts exist with required credentials
            import random
            
            # 1. 1st Owner: gogeta / 29090110
            cursor.execute("SELECT id FROM users WHERE username = 'gogeta'")
            gogeta_user = cursor.fetchone()
            if not gogeta_user:
                gogeta_uid = f"ID-{random.randint(100000000, 999999999)}"
                cursor.execute(
                    "INSERT INTO users (uid, username, email, password_hash, role) VALUES (%s, %s, %s, %s, 'owner')",
                    (gogeta_uid, 'gogeta', 'gogeta@demo.com', '29090110')
                )
            else:
                cursor.execute("UPDATE users SET password_hash = %s, role = 'owner' WHERE username = 'gogeta'", ('29090110',))
                
            # 2. 2nd Owner: nimsh / 930930
            cursor.execute("SELECT id FROM users WHERE username = 'nimsh'")
            nimsh_user = cursor.fetchone()
            if not nimsh_user:
                nimsh_uid = f"ID-{random.randint(100000000, 999999999)}"
                cursor.execute(
                    "INSERT INTO users (uid, username, email, password_hash, role) VALUES (%s, %s, %s, %s, 'owner')",
                    (nimsh_uid, 'nimsh', 'nimsh@demo.com', '930930')
                )
            else:
                cursor.execute("UPDATE users SET password_hash = %s, role = 'owner' WHERE username = 'nimsh'", ('930930',))
                
            # 3. Default Admin Password: admin / admin123
            cursor.execute("SELECT id FROM users WHERE username = 'admin'")
            admin_user = cursor.fetchone()
            if not admin_user:
                admin_uid = f"ID-{random.randint(100000000, 999999999)}"
                cursor.execute(
                    "INSERT INTO users (uid, username, email, password_hash, role) VALUES (%s, %s, %s, %s, 'admin')",
                    (admin_uid, 'admin', 'admin@demo.com', 'admin123')
                )
            else:
                cursor.execute("UPDATE users SET password_hash = %s, role = 'admin' WHERE username = 'admin'", ('admin123',))
                
            conn.commit()
    except Exception as e:
        print("DB Extension Init Error:", e)
    finally:
        conn.close()

init_db_extensions()

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth'

class User(UserMixin):
    def __init__(self, id, username, email, role, profile_pic, uid, is_banned):
        self.id = id
        self.username = username
        self.email = email
        self.role = role
        self.profile_pic = profile_pic
        self.uid = uid
        self.is_banned = is_banned

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
            user_data = cursor.fetchone()
            if user_data:
                return User(
                    id=user_data['id'],
                    username=user_data['username'],
                    email=user_data['email'],
                    role=user_data['role'],
                    profile_pic=user_data['profile_pic'],
                    uid=user_data['uid'],
                    is_banned=user_data['is_banned']
                )
    finally:
        conn.close()
    return None

# Role required decorator
def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth'))
            if current_user.role not in roles:
                flash("You don't have permission to access this page.", "error")
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Allowed file types
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.before_request
def before_request_checks():
    if request.endpoint in ['static', 'auth', 'login', 'logout', 'register']:
        return
    if current_user.is_authenticated:
        # Update user's last_active timestamp for real-time presence
        conn_la = get_db_connection()
        try:
            with conn_la.cursor() as cursor:
                cursor.execute("UPDATE users SET last_active = NOW() WHERE id = %s", (current_user.id,))
                conn_la.commit()
        except Exception as e:
            print("last_active update error:", e)
        finally:
            conn_la.close()

        if getattr(current_user, 'is_banned', False):
            logout_user()
            flash('Your account has been banned. Contact support.', 'error')
            return redirect(url_for('auth'))
            
        # Admin Subscription Expiration Check
        if current_user.role == 'admin':
            conn = get_db_connection()
            try:
                with conn.cursor() as cursor:
                    # Check active plan
                    cursor.execute("""
                        SELECT id, end_time, warning_sent FROM admin_subscriptions 
                        WHERE admin_id = %s AND payment_status = 'approved' 
                        ORDER BY end_time DESC LIMIT 1
                    """, (current_user.id,))
                    plan = cursor.fetchone()
                    
                    if plan:
                        now = datetime.now()
                        end_time = plan['end_time']
                        
                        # Demotion Check
                        if now >= end_time:
                            # Demote to user
                            cursor.execute("UPDATE users SET role = 'user' WHERE id = %s", (current_user.id,))
                            
                            # Notify Owner
                            cursor.execute("SELECT id FROM users WHERE role = 'owner' LIMIT 1")
                            owner = cursor.fetchone()
                            if owner:
                                cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", 
                                    (owner['id'], f"Admin {current_user.username}'s paid plan expired. They were auto-demoted.", '/owner/revenue'))
                            
                            # Notify User
                            cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", 
                                (current_user.id, "Your Admin subscription has expired. You have been reverted to User.", '/admin-plans'))
                            conn.commit()
                            
                            # Update current_user role in session immediately
                            current_user.role = 'user'
                            flash('Your Admin subscription has expired.', 'warning')
                            
                        # Warning Check (3 days before)
                        elif (end_time - now).days <= 3 and not plan['warning_sent']:
                            cursor.execute("UPDATE admin_subscriptions SET warning_sent = TRUE WHERE id = %s", (plan['id'],))
                            
                            # Notify Owner
                            cursor.execute("SELECT id FROM users WHERE role = 'owner' LIMIT 1")
                            owner = cursor.fetchone()
                            if owner:
                                cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", 
                                    (owner['id'], f"Admin {current_user.username}'s paid plan expires in less than 3 days.", '/owner/revenue'))
                            
                            # Notify User
                            cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", 
                                (current_user.id, "Warning: Your Admin subscription expires in less than 3 days!", '/admin-plans'))
                            conn.commit()
            except Exception as e:
                print("Admin Subscription Check Error:", e)
            finally:
                conn.close()

# ==========================================
# PUBLIC ROUTES
# ==========================================
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'user': return redirect(url_for('user_home'))
        elif current_user.role == 'admin': return redirect(url_for('admin_home'))
        elif current_user.role == 'owner': return redirect(url_for('owner_home'))
    return render_template('landing.html')

@app.route('/auth', methods=['GET'])
def auth():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    return render_template('auth.html')

@app.route('/auth/login', methods=['POST'])
def login():
    login_id = request.form.get('login_id') # can be email or username
    password = request.form.get('password')
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE email = %s OR username = %s", (login_id, login_id))
            user_data = cursor.fetchone()
            
            if user_data and user_data['password_hash'] == password:
                if user_data['is_banned']:
                    flash('Your account has been banned. Contact support.', 'error')
                    return redirect(url_for('auth'))
                    
                user = User(
                    id=user_data['id'],
                    username=user_data['username'],
                    email=user_data['email'],
                    role=user_data['role'],
                    profile_pic=user_data['profile_pic'],
                    uid=user_data['uid'],
                    is_banned=user_data['is_banned']
                )
                login_user(user)
                return redirect(url_for('index'))
            else:
                flash('Invalid credentials.', 'error')
    finally:
        conn.close()
    return redirect(url_for('auth'))

def is_password_taken(password_plain):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM users WHERE password_hash = %s", (password_plain,))
            return cursor.fetchone() is not None
    except Exception as e:
        print("Error checking password uniqueness:", e)
    finally:
        conn.close()
    return False

@app.route('/auth/register', methods=['POST'])
def register():
    username = request.form.get('username')
    email = request.form.get('email')
    password = request.form.get('password')
    confirm_password = request.form.get('confirm_password')
    
    if password != confirm_password:
        flash('Passwords do not match.', 'error')
        return redirect(url_for('auth'))
        
    if is_password_taken(password):
        flash("This password is already in use. Please choose a unique password.", "error")
        return redirect(url_for('auth'))
        
    # Generate unique UID
    import random
    uid = f"ID-{random.randint(100000000, 999999999)}"
    
    hashed_password = password  # stored as plain text
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Check if exists
            cursor.execute("SELECT id FROM users WHERE username = %s OR email = %s", (username, email))
            if cursor.fetchone():
                flash('Username or Email already exists.', 'error')
                return redirect(url_for('auth'))
                
            # If it's the very first user, make them owner
            cursor.execute("SELECT COUNT(*) as count FROM users")
            count = cursor.fetchone()['count']
            role = 'owner' if count == 0 else 'user'
            
            cursor.execute(
                "INSERT INTO users (uid, username, email, password_hash, role) VALUES (%s, %s, %s, %s, %s)",
                (uid, username, email, hashed_password, role)
            )
            conn.commit()
            flash('Registration successful. Please login.', 'success')
    finally:
        conn.close()
    return redirect(url_for('auth'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# ==========================================
# USER ROUTES
# ==========================================
@app.route('/home')
@login_required
@role_required('user', 'admin', 'owner')
def user_home():
    game_id = request.args.get('game_id', type=int)
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM games")
            games = cursor.fetchall()
            cursor.execute("SELECT * FROM sliders WHERE is_active = TRUE")
            sliders = cursor.fetchall()
            cursor.execute("SELECT t.*, g.name as game_name FROM tournaments t JOIN games g ON t.game_id = g.id WHERE t.status = 'live'")
            live_tournaments = cursor.fetchall()
            
            cursor.execute("SELECT tournament_id, status FROM payments WHERE user_id = %s", (current_user.id,))
            user_payments = {p['tournament_id']: p['status'] for p in cursor.fetchall()}
            
            # Upcoming matches (filtered by game if selected)
            if game_id:
                cursor.execute("SELECT t.*, g.name as game_name FROM tournaments t JOIN games g ON t.game_id = g.id WHERE t.status = 'upcoming' AND t.game_id = %s ORDER BY t.start_time ASC LIMIT 5", (game_id,))
            else:
                cursor.execute("SELECT t.*, g.name as game_name FROM tournaments t JOIN games g ON t.game_id = g.id WHERE t.status = 'upcoming' ORDER BY t.start_time ASC LIMIT 5")
            upcoming = cursor.fetchall()
            
            # Leaderboard (filtered by game if selected)
            if game_id:
                cursor.execute("SELECT l.*, u.username, u.uid, g.name as game_name FROM leaderboard l JOIN users u ON l.user_id = u.id JOIN games g ON l.game_id = g.id WHERE l.game_id = %s ORDER BY l.score DESC LIMIT 10", (game_id,))
            else:
                cursor.execute("SELECT l.*, u.username, u.uid, g.name as game_name FROM leaderboard l JOIN users u ON l.user_id = u.id JOIN games g ON l.game_id = g.id ORDER BY l.score DESC LIMIT 10")
            leaderboard = cursor.fetchall()
    finally:
        conn.close()
    return render_template('user/home.html', games=games, sliders=sliders, live_tournaments=live_tournaments, user_payments=user_payments, upcoming=upcoming, leaderboard=leaderboard, selected_game=game_id)

@app.route('/tournaments')
@login_required
@role_required('user', 'admin', 'owner')
def tournaments():
    game_id = request.args.get('game_id', type=int)
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM games")
            games = cursor.fetchall()
            if game_id:
                cursor.execute("SELECT t.*, g.name as game_name FROM tournaments t JOIN games g ON t.game_id = g.id WHERE t.game_id = %s ORDER BY t.start_time DESC", (game_id,))
            else:
                cursor.execute("SELECT t.*, g.name as game_name FROM tournaments t JOIN games g ON t.game_id = g.id ORDER BY t.start_time DESC")
            all_tournaments = cursor.fetchall()
            
            cursor.execute("SELECT tournament_id, status FROM payments WHERE user_id = %s", (current_user.id,))
            user_payments = {p['tournament_id']: p['status'] for p in cursor.fetchall()}
    finally:
        conn.close()
    return render_template('user/tournaments.html', tournaments=all_tournaments, games=games, user_payments=user_payments, selected_game=game_id)

@app.route('/game/<int:game_id>')
@login_required
@role_required('user', 'admin', 'owner')
def game_detail(game_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM games WHERE id = %s", (game_id,))
            game = cursor.fetchone()
            if not game:
                return redirect(url_for('index'))
            cursor.execute("SELECT * FROM tournaments WHERE game_id = %s ORDER BY start_time DESC", (game_id,))
            game_tournaments = cursor.fetchall()
    finally:
        conn.close()
    return render_template('user/game.html', game=game, tournaments=game_tournaments)

@app.route('/profile')
@login_required
@role_required('user', 'admin', 'owner')
def profile():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE id = %s", (current_user.id,))
            user_info = cursor.fetchone()
            
            cursor.execute("""
                SELECT g.name as game_name, gid.player_id 
                FROM gaming_ids gid 
                JOIN games g ON gid.game_id = g.id 
                WHERE gid.user_id = %s
            """, (current_user.id,))
            gaming_ids = cursor.fetchall()
            
            cursor.execute("""
                SELECT p.status, p.submitted_at, t.name as tournament_name, g.name as game_name
                FROM payments p
                JOIN tournaments t ON p.tournament_id = t.id
                JOIN games g ON t.game_id = g.id
                WHERE p.user_id = %s
                ORDER BY p.submitted_at DESC
            """, (current_user.id,))
            history = cursor.fetchall()
            
            # Pending friend requests received by this user
            cursor.execute("""
                SELECT f.id as request_id, u.username, u.uid, u.profile_pic
                FROM followers f
                JOIN users u ON f.requester_id = u.id
                WHERE f.receiver_id = %s AND f.status = 'pending'
            """, (current_user.id,))
            pending_requests = cursor.fetchall()
    finally:
        conn.close()
    return render_template('user/profile.html', user_info=user_info, gaming_ids=gaming_ids, history=history, pending_requests=pending_requests)

@app.route('/user/<uid>')
@login_required
def public_profile(uid):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE uid = %s", (uid,))
            user_info = cursor.fetchone()
            if not user_info:
                flash('User not found.', 'error')
                return redirect(url_for('index'))
                
            cursor.execute("""
                SELECT g.name as game_name, gid.player_id 
                FROM gaming_ids gid 
                JOIN games g ON gid.game_id = g.id 
                WHERE gid.user_id = %s
            """, (user_info['id'],))
            gaming_ids = cursor.fetchall()
            
            cursor.execute("""
                SELECT p.submitted_at, t.name as tournament_name, g.name as game_name
                FROM payments p
                JOIN tournaments t ON p.tournament_id = t.id
                JOIN games g ON t.game_id = g.id
                WHERE p.user_id = %s AND p.status = 'approved'
                ORDER BY p.submitted_at DESC
            """, (user_info['id'],))
            history = cursor.fetchall()

            # Determine friendship status
            friendship_status = 'none'
            if current_user.id != user_info['id']:
                cursor.execute("""
                    SELECT status, requester_id FROM followers
                    WHERE (requester_id=%s AND receiver_id=%s) OR (requester_id=%s AND receiver_id=%s)
                """, (current_user.id, user_info['id'], user_info['id'], current_user.id))
                rel = cursor.fetchone()
                if rel:
                    if rel['status'] == 'accepted':
                        friendship_status = 'friends'
                    elif rel['status'] == 'pending':
                        friendship_status = 'pending_sent' if rel['requester_id'] == current_user.id else 'pending_received'
    finally:
        conn.close()
    return render_template('user/public_profile.html', user_info=user_info, gaming_ids=gaming_ids, history=history, friendship_status=friendship_status)

@app.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            country_code = request.form.get('country_code', '+91')
            whatsapp_number = request.form.get('whatsapp_number', '').strip()
            whatsapp = (country_code + whatsapp_number) if whatsapp_number else ''
            instagram = request.form.get('instagram')
            gmail = request.form.get('gmail')
            in_game_name = request.form.get('in_game_name')
            profile_pic = request.files.get('profile_pic')
            
            with conn.cursor() as cursor:
                # Handle DP upload
                if profile_pic and allowed_file(profile_pic.filename):
                    ext = profile_pic.filename.rsplit('.', 1)[1].lower()
                    pic_filename = f"dp_{current_user.id}_{uuid.uuid4().hex}.{ext}"
                    profile_pic.save(os.path.join(app.config['UPLOAD_FOLDER'], pic_filename))
                    cursor.execute("UPDATE users SET profile_pic=%s WHERE id=%s", (pic_filename, current_user.id))
                    
                cursor.execute("""
                    UPDATE users SET whatsapp=%s, instagram=%s, gmail=%s, in_game_name=%s WHERE id=%s
                """, (whatsapp, instagram, gmail, in_game_name, current_user.id))
                
                # Handle Game ID — always insert as new entry (supports multiple per game)
                game_id_input = request.form.get('game_id_value', '').strip()
                game_id_select = request.form.get('game_id_select')
                if game_id_input and game_id_select:
                    cursor.execute("INSERT INTO gaming_ids (user_id, game_id, player_id) VALUES (%s, %s, %s)", (current_user.id, game_id_select, game_id_input))
                
                conn.commit()
                flash('Profile updated successfully!', 'success')
            return redirect(url_for('profile'))
            
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE id = %s", (current_user.id,))
            user_info = cursor.fetchone()
            cursor.execute("SELECT * FROM games")
            games = cursor.fetchall()
            cursor.execute("""
                SELECT gid.id, g.name as game_name, gid.player_id, gid.game_id 
                FROM gaming_ids gid 
                JOIN games g ON gid.game_id = g.id 
                WHERE gid.user_id = %s
            """, (current_user.id,))
            gaming_ids = cursor.fetchall()
    finally:
        conn.close()
    return render_template('user/edit_profile.html', user_info=user_info, games=games, gaming_ids=gaming_ids)

@app.route('/tournament/join/<int:t_id>', methods=['POST'])
@login_required
def join_tournament(t_id):
    screenshot = request.files.get('screenshot')
    if screenshot and allowed_file(screenshot.filename):
        ext = screenshot.filename.rsplit('.', 1)[1].lower()
        filename = f"payment_{current_user.id}_{t_id}_{uuid.uuid4().hex}.{ext}"
        screenshot.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                # Check if already joined
                cursor.execute("SELECT id FROM payments WHERE user_id=%s AND tournament_id=%s", (current_user.id, t_id))
                if cursor.fetchone():
                    flash('You have already applied for this tournament!', 'error')
                else:
                    cursor.execute("INSERT INTO payments (user_id, tournament_id, screenshot_path) VALUES (%s, %s, %s)",
                                   (current_user.id, t_id, filename))
                    conn.commit()
                    flash('Payment screenshot submitted. Waiting for Admin approval.', 'success')
        finally:
            conn.close()
    else:
        flash('Invalid screenshot file.', 'error')
    return redirect(url_for('tournaments'))

@app.route('/search', methods=['GET'])
@login_required
def search():
    query = request.args.get('q', '').strip()
    if len(query) < 2:
        return jsonify({'users': [], 'tournaments': []})
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, username, uid, profile_pic FROM users WHERE username LIKE %s OR uid LIKE %s LIMIT 5", 
                           (f"%{query}%", f"%{query}%"))
            users = cursor.fetchall()
            
            cursor.execute("SELECT id, name FROM tournaments WHERE name LIKE %s LIMIT 5", (f"%{query}%",))
            tournaments = cursor.fetchall()
    finally:
        conn.close()
        
    return jsonify({
        'users': users,
        'tournaments': tournaments
    })

@app.route('/api/notifications', methods=['GET'])
@login_required
def get_notifications():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, message, link, created_at FROM notifications WHERE user_id = %s AND is_read = FALSE ORDER BY created_at DESC", (current_user.id,))
            notifications = cursor.fetchall()
            return jsonify({'notifications': notifications})
    finally:
        conn.close()

@app.route('/api/notifications/read', methods=['POST'])
@login_required
def read_notifications():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE notifications SET is_read = TRUE WHERE user_id = %s", (current_user.id,))
            conn.commit()
            return jsonify({'status': 'success'})
    finally:
        conn.close()

# ==========================================
# ADMIN ROUTES
# ==========================================
@app.route('/admin/home')
@login_required
@role_required('admin', 'owner')
def admin_home():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM sliders WHERE is_active = TRUE")
            sliders = cursor.fetchall()
            
            if current_user.role == 'admin':
                cursor.execute("SELECT COUNT(*) as c FROM tournaments WHERE created_by = %s", (current_user.id,))
                active_tourneys = cursor.fetchone()['c']
                
                cursor.execute("""
                    SELECT COUNT(*) as c FROM payments p
                    JOIN tournaments t ON p.tournament_id = t.id
                    WHERE p.status = 'pending' AND t.created_by = %s
                """, (current_user.id,))
                pending_approvals = cursor.fetchone()['c']
            else:
                cursor.execute("SELECT COUNT(*) as c FROM tournaments")
                active_tourneys = cursor.fetchone()['c']
                
                cursor.execute("""
                    SELECT COUNT(*) as c FROM payments WHERE status = 'pending'
                """)
                pending_approvals = cursor.fetchone()['c']
    finally:
        conn.close()
    return render_template('admin/home.html', sliders=sliders, active_tourneys=active_tourneys, pending_approvals=pending_approvals)

@app.route('/admin/tournaments', methods=['GET'])
@login_required
@role_required('admin', 'owner')
def admin_tournaments():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM games")
            games = cursor.fetchall()
            if current_user.role == 'admin':
                cursor.execute("""
                    SELECT t.*, g.name as game_name 
                    FROM tournaments t 
                    JOIN games g ON t.game_id = g.id 
                    WHERE t.created_by = %s
                    ORDER BY t.start_time DESC
                """, (current_user.id,))
            else:
                cursor.execute("""
                    SELECT t.*, g.name as game_name 
                    FROM tournaments t 
                    JOIN games g ON t.game_id = g.id 
                    ORDER BY t.start_time DESC
                """)
            tournaments = cursor.fetchall()
    finally:
        conn.close()
    return render_template('admin/tournaments.html', games=games, tournaments=tournaments)

@app.route('/admin/tournaments/create', methods=['POST'])
@login_required
@role_required('admin', 'owner')
def create_tournament():
    import json
    name = request.form.get('name')
    game_id = request.form.get('game_id')
    t_type = request.form.get('type')
    entry_fee = request.form.get('entry_fee')
    prize_pool = request.form.get('prize_pool')
    max_slots = request.form.get('max_slots')
    start_time = request.form.get('start_time')
    rules = request.form.get('rules')
    qr_code = request.files.get('qr_code')
    per_kill_points = request.form.get('per_kill_points', default=0, type=int)
    
    # Extract point table from ranks 1-12
    pt = {
        "1": request.form.get('rank_1', default=12, type=int),
        "2": request.form.get('rank_2', default=9, type=int),
        "3": request.form.get('rank_3', default=8, type=int),
        "4": request.form.get('rank_4', default=7, type=int),
        "5": request.form.get('rank_5', default=6, type=int),
        "6": request.form.get('rank_6', default=5, type=int),
        "7": request.form.get('rank_7', default=4, type=int),
        "8": request.form.get('rank_8', default=3, type=int),
        "9": request.form.get('rank_9', default=2, type=int),
        "10": request.form.get('rank_10', default=1, type=int),
        "11": request.form.get('rank_11', default=0, type=int),
        "12": request.form.get('rank_12', default=0, type=int)
    }
    point_table_json = json.dumps(pt)

    qr_filename = ""
    if qr_code and allowed_file(qr_code.filename):
        ext = qr_code.filename.rsplit('.', 1)[1].lower()
        qr_filename = f"qr_{uuid.uuid4().hex}.{ext}"
        qr_code.save(os.path.join(app.config['UPLOAD_FOLDER'], qr_filename))
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO tournaments (name, game_id, type, entry_fee, prize_pool, max_slots, start_time, rules, qr_code_image, created_by, point_table, per_kill_points)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (name, game_id, t_type, entry_fee, prize_pool, max_slots, start_time, rules, qr_filename, current_user.id, point_table_json, per_kill_points))
            conn.commit()
            flash('Tournament created successfully!', 'success')
    finally:
        conn.close()
    return redirect(url_for('admin_tournaments'))

@app.route('/admin/tournaments/edit/<int:t_id>', methods=['POST'])
@login_required
@role_required('admin', 'owner')
def edit_tournament_submit(t_id):
    import json
    name = request.form.get('name')
    game_id = request.form.get('game_id')
    t_type = request.form.get('type')
    entry_fee = request.form.get('entry_fee')
    prize_pool = request.form.get('prize_pool')
    max_slots = request.form.get('max_slots')
    start_time = request.form.get('start_time')
    rules = request.form.get('rules')
    qr_code = request.files.get('qr_code')
    redirect_to = request.form.get('redirect_to', 'admin_tournaments')
    per_kill_points = request.form.get('per_kill_points', default=0, type=int)
    
    # Extract point table from ranks 1-12
    pt = {
        "1": request.form.get('rank_1', default=12, type=int),
        "2": request.form.get('rank_2', default=9, type=int),
        "3": request.form.get('rank_3', default=8, type=int),
        "4": request.form.get('rank_4', default=7, type=int),
        "5": request.form.get('rank_5', default=6, type=int),
        "6": request.form.get('rank_6', default=5, type=int),
        "7": request.form.get('rank_7', default=4, type=int),
        "8": request.form.get('rank_8', default=3, type=int),
        "9": request.form.get('rank_9', default=2, type=int),
        "10": request.form.get('rank_10', default=1, type=int),
        "11": request.form.get('rank_11', default=0, type=int),
        "12": request.form.get('rank_12', default=0, type=int)
    }
    point_table_json = json.dumps(pt)
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Only creator admin or owner can edit
            cursor.execute("SELECT id, qr_code_image, created_by FROM tournaments WHERE id = %s", (t_id,))
            t = cursor.fetchone()
            if not t:
                flash('Tournament not found.', 'error')
                return redirect(url_for(redirect_to))
                
            if current_user.role == 'admin' and t['created_by'] is not None and t['created_by'] != current_user.id:
                flash('You cannot edit this tournament', 'error')
                return redirect(url_for(redirect_to))
            
            qr_filename = t['qr_code_image']
            if qr_code and allowed_file(qr_code.filename):
                ext = qr_code.filename.rsplit('.', 1)[1].lower()
                qr_filename = f"qr_{uuid.uuid4().hex}.{ext}"
                qr_code.save(os.path.join(app.config['UPLOAD_FOLDER'], qr_filename))
                
            cursor.execute("""
                UPDATE tournaments 
                SET name=%s, game_id=%s, type=%s, entry_fee=%s, prize_pool=%s, max_slots=%s, start_time=%s, rules=%s, qr_code_image=%s, point_table=%s, per_kill_points=%s
                WHERE id=%s
            """, (name, game_id, t_type, entry_fee, prize_pool, max_slots, start_time, rules, qr_filename, point_table_json, per_kill_points, t_id))
            conn.commit()
            flash('Tournament updated successfully!', 'success')
    finally:
        conn.close()
    return redirect(url_for(redirect_to))

@app.route('/admin/tournaments/room/<int:t_id>', methods=['POST'])
@login_required
@role_required('admin', 'owner')
def update_tournament_room(t_id):
    room_id = request.form.get('room_id')
    room_password = request.form.get('room_password')
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Only creator admin or owner can edit
            cursor.execute("SELECT id, created_by FROM tournaments WHERE id = %s", (t_id,))
            t = cursor.fetchone()
            if not t:
                flash('Tournament not found.', 'error')
                return redirect(url_for('admin_tournaments'))
                
            if current_user.role == 'admin' and t['created_by'] is not None and t['created_by'] != current_user.id:
                flash('You cannot edit this tournament', 'error')
                return redirect(url_for('admin_tournaments'))
                
            cursor.execute("UPDATE tournaments SET room_id = %s, room_password = %s WHERE id = %s", (room_id, room_password, t_id))
            conn.commit()
            flash('Room details updated successfully!', 'success')
    finally:
        conn.close()
    return redirect(url_for('admin_tournaments'))

@app.route('/admin/registrations')
@login_required
@role_required('admin', 'owner')
def admin_registrations():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Fetch pending approvals (role-based)
            if current_user.role == 'admin':
                cursor.execute("""
                    SELECT p.*, u.username, u.uid, t.name as tournament_name 
                    FROM payments p
                    JOIN users u ON p.user_id = u.id
                    JOIN tournaments t ON p.tournament_id = t.id
                    WHERE p.status = 'pending' AND t.created_by = %s
                    ORDER BY p.submitted_at ASC
                """, (current_user.id,))
            else:
                cursor.execute("""
                    SELECT p.*, u.username, u.uid, t.name as tournament_name 
                    FROM payments p
                    JOIN users u ON p.user_id = u.id
                    JOIN tournaments t ON p.tournament_id = t.id
                    WHERE p.status = 'pending'
                    ORDER BY p.submitted_at ASC
                """)
            pending_regs = cursor.fetchall()

            # Fetch paid players (approved, role-based)
            if current_user.role == 'admin':
                cursor.execute("""
                    SELECT p.*, u.username, u.uid, t.name as tournament_name 
                    FROM payments p
                    JOIN users u ON p.user_id = u.id
                    JOIN tournaments t ON p.tournament_id = t.id
                    WHERE p.status = 'approved' AND t.created_by = %s
                    ORDER BY p.submitted_at DESC
                """, (current_user.id,))
            else:
                cursor.execute("""
                    SELECT p.*, u.username, u.uid, t.name as tournament_name 
                    FROM payments p
                    JOIN users u ON p.user_id = u.id
                    JOIN tournaments t ON p.tournament_id = t.id
                    WHERE p.status = 'approved'
                    ORDER BY p.submitted_at DESC
                """)
            paid_players = cursor.fetchall()

            # Fetch statistics (role-based)
            if current_user.role == 'admin':
                cursor.execute("""
                    SELECT 
                        SUM(CASE WHEN p.status = 'approved' THEN 1 ELSE 0 END) as paid_count,
                        SUM(CASE WHEN p.status = 'pending' THEN 1 ELSE 0 END) as pending_count,
                        SUM(CASE WHEN p.status = 'rejected' THEN 1 ELSE 0 END) as rejected_count
                    FROM payments p
                    JOIN tournaments t ON p.tournament_id = t.id
                    WHERE t.created_by = %s
                """, (current_user.id,))
            else:
                cursor.execute("""
                    SELECT 
                        SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END) as paid_count,
                        SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_count,
                        SUM(CASE WHEN status = 'rejected' THEN 1 ELSE 0 END) as rejected_count
                    FROM payments
                """)
            stats = cursor.fetchone()
            
            # Default dict fallback in case of None values
            if not stats or stats['paid_count'] is None:
                stats = {'paid_count': 0, 'pending_count': 0, 'rejected_count': 0}
                
    finally:
        conn.close()
    return render_template('admin/registrations.html', pending=pending_regs, approved=paid_players, stats=stats)

@app.route('/admin/registrations/<int:payment_id>/<action>', methods=['POST'])
@login_required
@role_required('admin', 'owner')
def process_registration(payment_id, action):
    status = 'approved' if action == 'approve' else 'rejected'
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Fetch user and tournament info for validation & notification
            cursor.execute("""
                SELECT p.user_id, t.name as tournament_name, t.id as tournament_id, t.created_by 
                FROM payments p 
                JOIN tournaments t ON p.tournament_id = t.id 
                WHERE p.id = %s
            """, (payment_id,))
            info = cursor.fetchone()
            if not info:
                flash('Payment record not found.', 'error')
                return redirect(url_for('admin_registrations'))
                
            if current_user.role == 'admin' and info['created_by'] is not None and info['created_by'] != current_user.id:
                flash('You cannot manage registrations for this tournament', 'error')
                return redirect(url_for('admin_registrations'))
                
            # Update payment status
            cursor.execute("UPDATE payments SET status = %s WHERE id = %s", (status, payment_id))
            
            # Create notification
            msg = f"Your registration for {info['tournament_name']} was {status}."
            if status == 'approved':
                msg += " You can now view the Room ID & Password."
            notif_link = f"/tournament/{info['tournament_id']}"
            cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", (info['user_id'], msg, notif_link))
            
            # If approved, increment filled slots
            if status == 'approved':
                cursor.execute("UPDATE tournaments SET filled_slots = filled_slots + 1 WHERE id = %s", (info['tournament_id'],))
                
            conn.commit()
            flash(f'Registration {status}!', 'success')
    finally:
        conn.close()
    return redirect(url_for('admin_registrations'))

def calculate_points_from_table(point_table_json, rank, kills, per_kill_points):
    import json
    rank_points = 0
    if point_table_json:
        try:
            pt = json.loads(point_table_json)
            rank_points = int(pt.get(str(rank), 0))
        except Exception as e:
            print(f"Error parsing point table: {e}")
            rank_points = 0
    else:
        # Fallback to default Free Fire points
        default_pts = {1: 12, 2: 9, 3: 8, 4: 7, 5: 6, 6: 5, 7: 4, 8: 3, 9: 2, 10: 1}
        rank_points = default_pts.get(rank, 0)
        
    per_kill_points = per_kill_points or 0
    return rank_points + (kills * per_kill_points)

@app.route('/admin/payments/rank/<int:payment_id>', methods=['POST'])
@login_required
@role_required('admin', 'owner')
def assign_player_rank(payment_id):
    rank = request.form.get('rank', type=int)
    kills = request.form.get('kills', default=0, type=int)
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT p.user_id, p.points_earned as old_points, t.game_id, t.name as tournament_name, t.point_table, t.per_kill_points, t.created_by 
                FROM payments p
                JOIN tournaments t ON p.tournament_id = t.id
                WHERE p.id = %s
            """, (payment_id,))
            payment_info = cursor.fetchone()
            
            if payment_info:
                if current_user.role == 'admin' and payment_info['created_by'] is not None and payment_info['created_by'] != current_user.id:
                    flash('You cannot edit this tournament', 'error')
                    return redirect(url_for('admin_registrations'))
                old_points = payment_info['old_points'] or 0
                point_table_json = payment_info['point_table']
                per_kill_points = payment_info['per_kill_points'] or 0
                
                # Calculate automatic points
                points = calculate_points_from_table(point_table_json, rank, kills, per_kill_points)
                
                # Update rank, kills and points in payments table
                cursor.execute("UPDATE payments SET tournament_rank = %s, kills = %s, points_earned = %s WHERE id = %s", (rank, kills, points, payment_id))
                
                # Check and update leaderboard
                cursor.execute("SELECT id, score FROM leaderboard WHERE user_id = %s AND game_id = %s", (payment_info['user_id'], payment_info['game_id']))
                lb_entry = cursor.fetchone()
                
                if lb_entry:
                    # Update points (cumulative, subtract old points first to allow editing!)
                    updated_score = max(0, lb_entry['score'] - old_points + points)
                    cursor.execute("UPDATE leaderboard SET score = %s WHERE id = %s", (updated_score, lb_entry['id']))
                else:
                    # Insert new leaderboard record
                    cursor.execute("INSERT INTO leaderboard (user_id, game_id, score, rank_position) VALUES (%s, %s, %s, 999)", 
                                   (payment_info['user_id'], payment_info['game_id'], points))
                conn.commit()
                
                # Recalculate rankings for this game
                cursor.execute("SELECT id FROM leaderboard WHERE game_id = %s ORDER BY score DESC", (payment_info['game_id'],))
                rows = cursor.fetchall()
                for idx, row in enumerate(rows):
                    cursor.execute("UPDATE leaderboard SET rank_position = %s WHERE id = %s", (idx + 1, row['id']))
                conn.commit()
                
                # Send notification
                msg = f"Your results for {payment_info['tournament_name']} have been updated! Rank: {rank}, Kills: {kills}, Earned Points: {points}."
                cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", (payment_info['user_id'], msg, f"/tournament/{t_id}"))
                conn.commit()
                
                flash('Player rank, kills and points updated successfully!', 'success')
    finally:
        conn.close()
    return redirect(url_for('admin_registrations'))

def recalculate_leaderboard_ranks(game_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM leaderboard WHERE game_id = %s ORDER BY score DESC", (game_id,))
            rows = cursor.fetchall()
            for idx, row in enumerate(rows):
                cursor.execute("UPDATE leaderboard SET rank_position = %s WHERE id = %s", (idx + 1, row['id']))
            conn.commit()
    finally:
        conn.close()

@app.route('/admin/leaderboard', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'owner')
def admin_leaderboard():
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            user_id = request.form.get('user_id', type=int)
            game_id = request.form.get('game_id', type=int)
            score = request.form.get('score', type=int)
            
            with conn.cursor() as cursor:
                # Validate creator permission for admin role
                if current_user.role == 'admin':
                    cursor.execute("""
                        SELECT COUNT(*) as c FROM payments p
                        JOIN tournaments t ON p.tournament_id = t.id
                        WHERE p.user_id = %s AND t.game_id = %s
                        AND p.status = 'approved' AND t.created_by = %s
                    """, (user_id, game_id, current_user.id))
                    result = cursor.fetchone()
                    if not result or result['c'] == 0:
                        flash('You cannot edit this tournament leaderboard', 'error')
                        return redirect(url_for('admin_leaderboard'))

                cursor.execute("SELECT id FROM leaderboard WHERE user_id = %s AND game_id = %s", (user_id, game_id))
                exists = cursor.fetchone()
                if exists:
                    cursor.execute("UPDATE leaderboard SET score = %s WHERE id = %s", (score, exists['id']))
                else:
                    cursor.execute("INSERT INTO leaderboard (user_id, game_id, score, rank_position) VALUES (%s, %s, %s, 999)", 
                                   (user_id, game_id, score))
                conn.commit()
                
            recalculate_leaderboard_ranks(game_id)
            flash('Leaderboard updated successfully!', 'success')
            return redirect(url_for('admin_leaderboard'))
            
        with conn.cursor() as cursor:
            if current_user.role == 'admin':
                # Players who have approved payments in this admin's tournaments only
                cursor.execute("""
                    SELECT DISTINCT u.id, u.username, u.uid
                    FROM users u
                    JOIN payments p ON p.user_id = u.id
                    JOIN tournaments t ON p.tournament_id = t.id
                    WHERE p.status = 'approved' AND t.created_by = %s
                    ORDER BY u.username ASC
                """, (current_user.id,))
                users = cursor.fetchall()

                # Games tied to this admin's tournaments only
                cursor.execute("""
                    SELECT DISTINCT g.id, g.name
                    FROM games g
                    JOIN tournaments t ON t.game_id = g.id
                    WHERE t.created_by = %s
                    ORDER BY g.name ASC
                """, (current_user.id,))
                games = cursor.fetchall()

                # Leaderboard entries for players registered in this admin's tournaments only
                cursor.execute("""
                    SELECT DISTINCT l.*, u.username, g.name as game_name
                    FROM leaderboard l
                    JOIN users u ON l.user_id = u.id
                    JOIN games g ON l.game_id = g.id
                    WHERE EXISTS (
                        SELECT 1 FROM payments p
                        JOIN tournaments t ON p.tournament_id = t.id
                        WHERE p.user_id = l.user_id AND t.game_id = l.game_id
                        AND p.status = 'approved' AND t.created_by = %s
                    )
                    ORDER BY l.game_id ASC, l.score DESC
                """, (current_user.id,))
                leaderboard_entries = cursor.fetchall()
            else:
                cursor.execute("SELECT id, username, uid FROM users ORDER BY username ASC")
                users = cursor.fetchall()
                cursor.execute("SELECT * FROM games ORDER BY name ASC")
                games = cursor.fetchall()
                cursor.execute("""
                    SELECT l.*, u.username, g.name as game_name 
                    FROM leaderboard l
                    JOIN users u ON l.user_id = u.id
                    JOIN games g ON l.game_id = g.id
                    ORDER BY l.game_id ASC, l.score DESC
                """)
                leaderboard_entries = cursor.fetchall()
    finally:
        conn.close()
    return render_template('admin/leaderboard.html', users=users, games=games, entries=leaderboard_entries)

@app.route('/admin/leaderboard/delete/<int:entry_id>', methods=['POST'])
@login_required
@role_required('admin', 'owner')
def delete_leaderboard_entry(entry_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id, game_id FROM leaderboard WHERE id = %s", (entry_id,))
            entry = cursor.fetchone()
            if entry:
                game_id = entry['game_id']
                user_id = entry['user_id']

                # Validate creator permission for admin role
                if current_user.role == 'admin':
                    cursor.execute("""
                        SELECT COUNT(*) as c FROM payments p
                        JOIN tournaments t ON p.tournament_id = t.id
                        WHERE p.user_id = %s AND t.game_id = %s
                        AND p.status = 'approved' AND t.created_by = %s
                    """, (user_id, game_id, current_user.id))
                    result = cursor.fetchone()
                    if not result or result['c'] == 0:
                        flash('You cannot edit this tournament leaderboard', 'error')
                        return redirect(request.referrer or url_for('admin_leaderboard'))

                cursor.execute("DELETE FROM leaderboard WHERE id = %s", (entry_id,))
                conn.commit()
                recalculate_leaderboard_ranks(game_id)
                flash('Player removed from leaderboard successfully!', 'success')
            else:
                flash('Leaderboard entry not found.', 'error')
    finally:
        conn.close()
    return redirect(request.referrer or url_for('admin_leaderboard'))

@app.route('/admin/winner', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'owner')
def admin_winner():
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            t_id = request.form.get('tournament_id', type=int)
            
            with conn.cursor() as cursor:
                # Get tournament info
                cursor.execute("SELECT game_id, name as tournament_name, point_table, per_kill_points, created_by FROM tournaments WHERE id = %s", (t_id,))
                t_info = cursor.fetchone()
                
                if t_info:
                    if current_user.role == 'admin' and t_info['created_by'] is not None and t_info['created_by'] != current_user.id:
                        flash('You cannot edit this tournament', 'error')
                        return redirect(url_for('admin_winner'))
                    game_id = t_info['game_id']
                    point_table_json = t_info['point_table']
                    per_kill_points = t_info['per_kill_points'] or 0
                    
                    # Fetch all approved players for this tournament
                    cursor.execute("""
                        SELECT id, user_id, points_earned as old_points
                        FROM payments 
                        WHERE tournament_id = %s AND status = 'approved'
                    """, (t_id,))
                    registrations = cursor.fetchall()
                    
                    assigned_count = 0
                    for reg in registrations:
                        user_id = reg['user_id']
                        payment_id = reg['id']
                        old_points = reg['old_points'] or 0
                        
                        # Read rank and kills submitted from form
                        rank = request.form.get(f'player_rank_{user_id}', type=int)
                        kills = request.form.get(f'player_kills_{user_id}', default=0, type=int)
                        
                        if rank is not None:
                            # Auto calculate points
                            points = calculate_points_from_table(point_table_json, rank, kills, per_kill_points)
                            
                            # Update registration record
                            cursor.execute("""
                                UPDATE payments 
                                SET tournament_rank = %s, kills = %s, points_earned = %s 
                                WHERE id = %s
                            """, (rank, kills, points, payment_id))
                            
                            # Update user leaderboard score
                            cursor.execute("SELECT id, score FROM leaderboard WHERE user_id = %s AND game_id = %s", (user_id, game_id))
                            lb = cursor.fetchone()
                            if lb:
                                updated_score = max(0, lb['score'] - old_points + points)
                                cursor.execute("UPDATE leaderboard SET score = %s WHERE id = %s", (updated_score, lb['id']))
                            else:
                                cursor.execute("INSERT INTO leaderboard (user_id, game_id, score, rank_position) VALUES (%s, %s, %s, 999)", (user_id, game_id, points))
                            
                            # Send automated notification
                            msg = f"Your results for {t_info['tournament_name']} have been compiled. Final Rank: {rank}, Kills: {kills}, Points Earned: {points}."
                            cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", (user_id, msg, f"/tournament/{t_id}"))
                            assigned_count += 1
                    
                    # Mark tournament status as ended
                    cursor.execute("UPDATE tournaments SET status = 'ended' WHERE id = %s", (t_id,))
                    conn.commit()
                    
                    # Recalculate leaderboard placements
                    cursor.execute("SELECT id FROM leaderboard WHERE game_id = %s ORDER BY score DESC", (game_id,))
                    rows = cursor.fetchall()
                    for idx, row in enumerate(rows):
                        cursor.execute("UPDATE leaderboard SET rank_position = %s WHERE id = %s", (idx + 1, row['id']))
                    conn.commit()
                    
                    flash(f'Tournament ended! Points calculated and assigned to {assigned_count} players.', 'success')
            return redirect(url_for('admin_home'))
            
        with conn.cursor() as cursor:
            # Load active tournaments (role-based)
            if current_user.role == 'admin':
                cursor.execute("SELECT id, name FROM tournaments WHERE status != 'ended' AND created_by = %s", (current_user.id,))
            else:
                cursor.execute("SELECT id, name FROM tournaments WHERE status != 'ended'")
            tournaments = cursor.fetchall()
            
            # Map of tournament id to approved players
            players_by_tournament = {}
            for t in tournaments:
                cursor.execute("""
                    SELECT u.id, u.username, u.uid 
                    FROM payments p
                    JOIN users u ON p.user_id = u.id
                    WHERE p.tournament_id = %s AND p.status = 'approved'
                """, (t['id'],))
                players_by_tournament[t['id']] = cursor.fetchall()
    finally:
        conn.close()
    return render_template('admin/winner.html', tournaments=tournaments, players_by_tournament=players_by_tournament)

# ==========================================
# OWNER ROUTES
# ==========================================
@app.route('/owner/home')
@login_required
@role_required('owner')
def owner_home():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as c FROM users")
            users_count = cursor.fetchone()['c']
            cursor.execute("SELECT COUNT(*) as c FROM users WHERE role='admin'")
            admins_count = cursor.fetchone()['c']
            cursor.execute("SELECT COUNT(*) as c FROM games")
            games_count = cursor.fetchone()['c']
            cursor.execute("SELECT COUNT(*) as c FROM tournaments")
            tournaments_count = cursor.fetchone()['c']
            
            # Fetch support tickets for real-time visibility in the main panel
            cursor.execute("""
                SELECT s.*, u.username, u.uid 
                FROM support_tickets s
                JOIN users u ON s.user_id = u.id
                ORDER BY CASE WHEN s.status = 'open' THEN 1 ELSE 2 END, s.created_at DESC
            """)
            tickets = cursor.fetchall()
    finally:
        conn.close()
    return render_template('owner/home.html', stats={'users': users_count, 'admins': admins_count, 'games': games_count, 'tournaments': tournaments_count}, tickets=tickets)

@app.route('/owner/games', methods=['GET'])
@login_required
@role_required('owner')
def owner_games():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM games")
            games = cursor.fetchall()
    finally:
        conn.close()
    return render_template('owner/games.html', games=games)

@app.route('/owner/games/add', methods=['POST'])
@login_required
@role_required('owner')
def add_game():
    name = request.form.get('name')
    description = request.form.get('description')
    icon = request.files.get('icon')
    
    icon_filename = ""
    if icon and allowed_file(icon.filename):
        ext = icon.filename.rsplit('.', 1)[1].lower()
        icon_filename = f"{uuid.uuid4().hex}.{ext}"
        icon.save(os.path.join(app.config['UPLOAD_FOLDER'], icon_filename))
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO games (name, description, icon_emoji, created_by_owner) VALUES (%s, %s, %s, %s)",
                           (name, description, icon_filename, current_user.id))
            conn.commit()
            flash('Game added successfully!', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_games'))

@app.route('/owner/games/delete/<int:game_id>', methods=['POST'])
@login_required
@role_required('owner')
def delete_game(game_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM games WHERE id = %s", (game_id,))
            conn.commit()
            flash('Game deleted.', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_games'))

@app.route('/owner/slides', methods=['GET'])
@login_required
@role_required('owner')
def owner_slides():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM sliders")
            slides = cursor.fetchall()
    finally:
        conn.close()
    return render_template('owner/slides.html', slides=slides)

@app.route('/owner/slides/add', methods=['POST'])
@login_required
@role_required('owner')
def add_slide():
    title = request.form.get('title')
    image = request.files.get('image')
    
    if image and allowed_file(image.filename):
        ext = image.filename.rsplit('.', 1)[1].lower()
        image_filename = f"{uuid.uuid4().hex}.{ext}"
        image.save(os.path.join(app.config['UPLOAD_FOLDER'], image_filename))
        
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("INSERT INTO sliders (title, image_path, uploaded_by_owner) VALUES (%s, %s, %s)",
                               (title, image_filename, current_user.id))
                conn.commit()
                flash('Slide added successfully!', 'success')
        finally:
            conn.close()
    else:
        flash('Invalid image format.', 'error')
    return redirect(url_for('owner_slides'))

@app.route('/owner/slides/delete/<int:slide_id>', methods=['POST'])
@login_required
@role_required('owner')
def delete_slide(slide_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM sliders WHERE id = %s", (slide_id,))
            conn.commit()
            flash('Slide deleted.', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_slides'))

@app.route('/owner/users')
@login_required
@role_required('owner')
def owner_users():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE role = 'user'")
            users = cursor.fetchall()
    finally:
        conn.close()
    return render_template('owner/users.html', users=users)

@app.route('/owner/admins')
@login_required
@role_required('owner')
def owner_admins():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE role = 'admin'")
            admins = cursor.fetchall()
            cursor.execute("SELECT * FROM users WHERE role = 'user'")
            users = cursor.fetchall()
    finally:
        conn.close()
    return render_template('owner/admins.html', admins=admins, users=users)

@app.route('/owner/promote_admin/<int:user_id>', methods=['POST'])
@login_required
@role_required('owner')
def promote_admin(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE users SET role = 'admin' WHERE id = %s", (user_id,))
            conn.commit()
            flash('User promoted to Admin.', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_admins'))

@app.route('/owner/demote_admin/<int:user_id>', methods=['POST'])
@login_required
@role_required('owner')
def demote_admin(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE users SET role = 'user' WHERE id = %s", (user_id,))
            conn.commit()
            flash('Admin demoted to Player.', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_admins'))

@app.route('/owner/leaderboard')
@login_required
@role_required('owner')
def owner_leaderboard():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, username, uid FROM users ORDER BY username ASC")
            users = cursor.fetchall()
            cursor.execute("SELECT * FROM games ORDER BY name ASC")
            games = cursor.fetchall()
            cursor.execute("""
                SELECT l.*, u.username, u.uid, g.name as game_name 
                FROM leaderboard l
                JOIN users u ON l.user_id = u.id
                JOIN games g ON l.game_id = g.id
                ORDER BY l.game_id ASC, l.score DESC
            """)
            leaderboard_entries = cursor.fetchall()
    finally:
        conn.close()
    return render_template('admin/leaderboard.html', users=users, games=games, entries=leaderboard_entries)

@app.route('/owner/users/ban/<int:user_id>', methods=['POST'])
@login_required
@role_required('owner')
def ban_user(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE users SET is_banned = TRUE WHERE id = %s", (user_id,))
            conn.commit()
            flash('Player banned successfully.', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_users'))

@app.route('/owner/users/unban/<int:user_id>', methods=['POST'])
@login_required
@role_required('owner')
def unban_user(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE users SET is_banned = FALSE WHERE id = %s", (user_id,))
            conn.commit()
            flash('Player unbanned successfully.', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_users'))

# ==========================================
# REVENUE MANAGEMENT
# ==========================================
@app.route('/owner/revenue')
@login_required
@role_required('owner')
def owner_revenue():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Monthly & Yearly breakdown (Tournaments + Subscriptions)
            cursor.execute("""
                SELECT 
                    YEAR(p.submitted_at) as year, 
                    MONTH(p.submitted_at) as month, 
                    SUM(t.entry_fee) as revenue
                FROM payments p
                JOIN tournaments t ON p.tournament_id = t.id
                WHERE p.status = 'approved'
                GROUP BY year, month
            """)
            tourney_monthly = cursor.fetchall()
            
            cursor.execute("""
                SELECT 
                    YEAR(start_time) as year, 
                    MONTH(start_time) as month, 
                    SUM(amount) as revenue
                FROM admin_subscriptions
                WHERE payment_status = 'approved'
                GROUP BY year, month
            """)
            sub_monthly = cursor.fetchall()
            
            # Per-tournament revenue
            cursor.execute("""
                SELECT 
                    t.id, t.name, t.entry_fee, 
                    u.username as creator_name, 
                    COUNT(p.id) as approved_players, 
                    (t.entry_fee * COUNT(p.id)) as total_rev 
                FROM tournaments t 
                LEFT JOIN users u ON t.created_by = u.id 
                LEFT JOIN payments p ON p.tournament_id = t.id AND p.status = 'approved' 
                GROUP BY t.id
                ORDER BY t.start_time DESC
            """)
            tournaments_rev = cursor.fetchall()
            
            # Admin contributions
            cursor.execute("""
                SELECT 
                    u.id, u.username, 
                    (SELECT COALESCE(SUM(amount), 0) FROM admin_subscriptions WHERE admin_id = u.id AND payment_status = 'approved') as sub_rev,
                    (SELECT COALESCE(SUM(t.entry_fee), 0) FROM payments p JOIN tournaments t ON p.tournament_id = t.id WHERE t.created_by = u.id AND p.status = 'approved') as tourney_rev
                FROM users u
                WHERE u.role = 'admin' OR u.id IN (SELECT admin_id FROM admin_subscriptions)
            """)
            admin_contributions = cursor.fetchall()
            
            # Active subscriptions list for demotion/tracking
            cursor.execute("""
                SELECT a.*, u.username 
                FROM admin_subscriptions a
                JOIN users u ON a.admin_id = u.id
                WHERE a.payment_status = 'approved' AND a.end_time > NOW()
                ORDER BY a.end_time ASC
            """)
            active_subs = cursor.fetchall()
            
            # All users for add plan dropdown
            cursor.execute("SELECT id, username, uid FROM users WHERE is_banned = FALSE ORDER BY username ASC")
            all_users = cursor.fetchall()

            # Customizable plans
            cursor.execute("SELECT * FROM admin_plans ORDER BY price ASC")
            custom_plans = cursor.fetchall()

            # Raw transaction history for graph
            cursor.execute("""
                SELECT p.submitted_at as date, t.entry_fee as amount, 'Tournament' as type
                FROM payments p
                JOIN tournaments t ON p.tournament_id = t.id
                WHERE p.status = 'approved'
            """)
            tourney_tx = cursor.fetchall()

            cursor.execute("""
                SELECT start_time as date, amount, 'Subscription' as type
                FROM admin_subscriptions
                WHERE payment_status = 'approved'
            """)
            sub_tx = cursor.fetchall()

            # Merge and serialize
            transactions = []
            for tx in tourney_tx:
                transactions.append({
                    'date': tx['date'].strftime('%Y-%m-%d %H:%M:%S') if tx['date'] else None,
                    'amount': float(tx['amount']),
                    'type': tx['type']
                })
            for tx in sub_tx:
                transactions.append({
                    'date': tx['date'].strftime('%Y-%m-%d %H:%M:%S') if tx['date'] else None,
                    'amount': float(tx['amount']),
                    'type': tx['type']
                })
    finally:
        conn.close()
    return render_template('owner/revenue.html', tourney_monthly=tourney_monthly, sub_monthly=sub_monthly, tournaments_rev=tournaments_rev, admin_contributions=admin_contributions, active_subs=active_subs, all_users=all_users, custom_plans=custom_plans, transactions=transactions)

@app.route('/owner/revenue/add', methods=['POST'])
@login_required
@role_required('owner')
def owner_add_plan():
    user_id = request.form.get('user_id')
    plan_name = request.form.get('plan_name')
    amount = request.form.get('amount')
    duration_days = int(request.form.get('duration_days', 0))
    
    if not user_id or not plan_name or duration_days <= 0:
        flash('Invalid plan details', 'error')
        return redirect(url_for('owner_revenue'))
        
    conn = get_db_connection()
    try:
        from datetime import datetime, timedelta
        now = datetime.now()
        end_time = now + timedelta(days=duration_days)
        
        with conn.cursor() as cursor:
            # Insert subscription
            cursor.execute("""
                INSERT INTO admin_subscriptions (admin_id, plan_name, amount, start_time, end_time)
                VALUES (%s, %s, %s, %s, %s)
            """, (user_id, plan_name, amount, now, end_time))
            
            # Promote to admin
            cursor.execute("UPDATE users SET role = 'admin' WHERE id = %s AND role != 'owner'", (user_id,))
            
            # Notify User
            cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", 
                (user_id, f"You have been granted a {plan_name} Admin Plan valid until {end_time.strftime('%Y-%m-%d')}.", '/admin-plans'))
            conn.commit()
            flash('Admin plan successfully added.', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_revenue'))

@app.route('/owner/change-logo', methods=['POST'])
@login_required
@role_required('owner')
def owner_change_logo():
    logo_file = request.files.get('logo')
    if logo_file and allowed_file(logo_file.filename):
        ext = logo_file.filename.rsplit('.', 1)[1].lower()
        logo_filename = f"logo_{uuid.uuid4().hex}.{ext}"
        logo_file.save(os.path.join(app.config['UPLOAD_FOLDER'], logo_filename))
        
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("UPDATE settings SET value_text = %s WHERE key_name = 'logo_path'", (f"uploads/{logo_filename}",))
                conn.commit()
                flash('Website logo updated successfully!', 'success')
        finally:
            conn.close()
    else:
        flash('Invalid image format.', 'error')
    return redirect(request.referrer or url_for('owner_home'))

@app.route('/owner/change-site-name', methods=['POST'])
@login_required
@role_required('owner')
def owner_change_site_name():
    new_name = request.form.get('site_name', '').strip()
    if not new_name:
        flash('Site name cannot be empty.', 'error')
        return redirect(request.referrer or url_for('owner_home'))
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE settings SET value_text = %s WHERE key_name = 'site_name'", (new_name,))
            conn.commit()
            flash('Website name updated successfully!', 'success')
    finally:
        conn.close()
    return redirect(request.referrer or url_for('owner_home'))

@app.route('/owner/plans/add', methods=['POST'])
@login_required
@role_required('owner')
def owner_add_plan_card():
    name = request.form.get('name')
    price = request.form.get('price', type=float)
    duration_days = request.form.get('duration_days', type=int)
    theme_color = request.form.get('theme_color', '#a855f7')
    features = request.form.get('features')
    daily_limit = request.form.get('daily_tournament_limit', type=int, default=5)
    weekly_limit = request.form.get('weekly_tournament_limit', type=int, default=20)
    
    if not name or price is None or not duration_days:
        flash('Invalid plan card details.', 'error')
        return redirect(url_for('owner_revenue'))
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO admin_plans (name, price, duration_days, theme_color, features, daily_tournament_limit, weekly_tournament_limit)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (name, price, duration_days, theme_color, features, daily_limit, weekly_limit))
            conn.commit()
            flash('Admin Plan Card created successfully!', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_revenue'))

@app.route('/owner/plans/edit/<int:plan_id>', methods=['POST'])
@login_required
@role_required('owner')
def owner_edit_plan_card(plan_id):
    name = request.form.get('name')
    price = request.form.get('price', type=float)
    duration_days = request.form.get('duration_days', type=int)
    theme_color = request.form.get('theme_color', '#a855f7')
    features = request.form.get('features')
    daily_limit = request.form.get('daily_tournament_limit', type=int, default=5)
    weekly_limit = request.form.get('weekly_tournament_limit', type=int, default=20)
    
    if not name or price is None or not duration_days:
        flash('Invalid plan card details.', 'error')
        return redirect(url_for('owner_revenue'))
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                UPDATE admin_plans 
                SET name = %s, price = %s, duration_days = %s, theme_color = %s, features = %s,
                    daily_tournament_limit = %s, weekly_tournament_limit = %s
                WHERE id = %s
            """, (name, price, duration_days, theme_color, features, daily_limit, weekly_limit, plan_id))
            conn.commit()
            flash('Admin Plan Card updated successfully!', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_revenue'))

@app.route('/owner/plans/delete/<int:plan_id>', methods=['POST'])
@login_required
@role_required('owner')
def owner_delete_plan_card(plan_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM admin_plans WHERE id = %s", (plan_id,))
            conn.commit()
            flash('Admin Plan Card deleted.', 'success')
    finally:
        conn.close()
    return redirect(url_for('owner_revenue'))

@app.route('/admin-plans')
@login_required
def browse_admin_plans():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM admin_plans ORDER BY price ASC")
            plans = cursor.fetchall()
    finally:
        conn.close()
    return render_template('user/admin_plans.html', plans=plans)

@app.route('/admin-plans/purchase/<int:plan_id>', methods=['POST'])
@login_required
def purchase_admin_plan(plan_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM admin_plans WHERE id = %s", (plan_id,))
            plan = cursor.fetchone()
            if not plan:
                flash('Plan not found.', 'error')
                return redirect(url_for('browse_admin_plans'))
                
            cursor.execute("""
                SELECT * FROM admin_subscriptions 
                WHERE admin_id = %s AND payment_status = 'approved' AND end_time > NOW()
            """, (current_user.id,))
            if cursor.fetchone():
                flash('You already have an active Admin subscription plan.', 'warning')
                return redirect(url_for('browse_admin_plans'))
                
            from datetime import datetime, timedelta
            now = datetime.now()
            end_time = now + timedelta(days=plan['duration_days'])
            
            cursor.execute("""
                INSERT INTO admin_subscriptions (admin_id, plan_name, amount, start_time, end_time, payment_status)
                VALUES (%s, %s, %s, %s, %s, 'approved')
            """, (current_user.id, plan['name'], plan['price'], now, end_time))
            
            cursor.execute("UPDATE users SET role = 'admin' WHERE id = %s AND role != 'owner'", (current_user.id,))
            
            cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", 
                (current_user.id, f"Congratulations! You purchased the {plan['name']} card. You are now promoted to Admin!", '/admin-plans'))
            
            cursor.execute("SELECT id FROM users WHERE role = 'owner' LIMIT 1")
            owner = cursor.fetchone()
            if owner:
                cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", 
                    (owner['id'], f"User {current_user.username} purchased the {plan['name']} subscription card for ₹{plan['price']}.", '/owner/revenue'))
                    
            conn.commit()
            flash(f'Successfully subscribed to {plan["name"]}! Welcome to the Admin team.', 'success')
    finally:
        conn.close()
    return redirect(url_for('index'))

# ==========================================
# HELP DESK / TICKETING SYSTEM
# ==========================================
@app.route('/helpline', methods=['GET', 'POST'])
@login_required
def user_helpline():
    conn = get_db_connection()
    try:
        if request.method == 'POST':
            subject = request.form.get('subject')
            message = request.form.get('message')
            if subject and message:
                with conn.cursor() as cursor:
                    cursor.execute("INSERT INTO support_tickets (user_id, subject, message) VALUES (%s, %s, %s)", 
                                   (current_user.id, subject, message))
                    conn.commit()
                    flash('Support ticket submitted successfully. The Owner will reply soon.', 'success')
            else:
                flash('Please provide both subject and message.', 'error')
            return redirect(url_for('user_helpline'))
            
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM support_tickets WHERE user_id = %s ORDER BY created_at DESC", (current_user.id,))
            tickets = cursor.fetchall()
    finally:
        conn.close()
    return render_template('user/helpline.html', tickets=tickets)

@app.route('/owner/helpline')
@login_required
@role_required('owner')
def owner_helpline():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT s.*, u.username, u.uid 
                FROM support_tickets s
                JOIN users u ON s.user_id = u.id
                ORDER BY CASE WHEN s.status = 'open' THEN 1 ELSE 2 END, s.created_at DESC
            """)
            tickets = cursor.fetchall()
    finally:
        conn.close()
    return render_template('owner/helpline.html', tickets=tickets)

@app.route('/owner/helpline/reply/<int:ticket_id>', methods=['POST'])
@login_required
@role_required('owner')
def owner_helpline_reply(ticket_id):
    reply_msg = request.form.get('reply')
    if not reply_msg:
        flash('Reply message cannot be empty.', 'error')
        return redirect(request.referrer or url_for('owner_helpline'))
        
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT user_id, subject FROM support_tickets WHERE id = %s", (ticket_id,))
            ticket = cursor.fetchone()
            if ticket:
                cursor.execute("UPDATE support_tickets SET reply = %s, status = 'resolved' WHERE id = %s", (reply_msg, ticket_id))
                cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", 
                    (ticket['user_id'], f"Owner replied to your ticket: '{ticket['subject']}'", '/helpline'))
                conn.commit()
                flash('Ticket resolved and user notified.', 'success')
            else:
                flash('Ticket not found.', 'error')
    finally:
        conn.close()
    return redirect(request.referrer or url_for('owner_helpline'))

# ==========================================
# TOURNAMENT DETAIL
# ==========================================
@app.route('/tournament/<int:t_id>')
@login_required
def tournament_detail(t_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT t.*, g.name as game_name FROM tournaments t 
                JOIN games g ON t.game_id = g.id WHERE t.id = %s
            """, (t_id,))
            tournament = cursor.fetchone()
            if not tournament:
                flash('Tournament not found.', 'error')
                return redirect(url_for('tournaments'))
            
            # Check if current user joined
            cursor.execute("SELECT status FROM payments WHERE user_id=%s AND tournament_id=%s", (current_user.id, t_id))
            my_payment = cursor.fetchone()
            
            # Get list of joined players
            cursor.execute("""
                SELECT u.username, u.uid, u.profile_pic, p.status
                FROM payments p JOIN users u ON p.user_id = u.id
                WHERE p.tournament_id = %s AND p.status = 'approved'
            """, (t_id,))
            joined_players = cursor.fetchall()
    finally:
        conn.close()
    return render_template('user/tournament_detail.html', t=tournament, my_payment=my_payment, joined_players=joined_players)

# ==========================================
# FOLLOW SYSTEM
# ==========================================
@app.route('/follow/<uid>', methods=['POST'])
@login_required
def follow_user(uid):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM users WHERE uid = %s", (uid,))
            target = cursor.fetchone()
            if not target or target['id'] == current_user.id:
                flash('Invalid action.', 'error')
                return redirect(url_for('index'))
            cursor.execute("SELECT id FROM followers WHERE requester_id=%s AND receiver_id=%s", (current_user.id, target['id']))
            if cursor.fetchone():
                flash('Request already sent.', 'error')
            else:
                cursor.execute("INSERT INTO followers (requester_id, receiver_id) VALUES (%s, %s)", (current_user.id, target['id']))
                cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", (target['id'], f"{current_user.username} sent you a friend request.", f"/user/{current_user.uid}"))
                conn.commit()
                flash('Friend request sent!', 'success')
    finally:
        conn.close()
    return redirect(url_for('public_profile', uid=uid))

@app.route('/accept/<int:req_id>', methods=['POST'])
@login_required
def accept_follow(req_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE followers SET status='accepted' WHERE id=%s AND receiver_id=%s", (req_id, current_user.id))
            cursor.execute("SELECT requester_id FROM followers WHERE id=%s", (req_id,))
            row = cursor.fetchone()
            if row:
                cursor.execute("INSERT INTO notifications (user_id, message, link) VALUES (%s, %s, %s)", (row['requester_id'], f"{current_user.username} accepted your friend request!", f"/user/{current_user.uid}"))
            conn.commit()
            flash('Friend request accepted!', 'success')
    finally:
        conn.close()
    return redirect(url_for('profile'))

@app.route('/reject/<int:req_id>', methods=['POST'])
@login_required
def reject_follow(req_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM followers WHERE id=%s AND receiver_id=%s", (req_id, current_user.id))
            conn.commit()
            flash('Request rejected.', 'success')
    finally:
        conn.close()
    return redirect(url_for('profile'))

@app.route('/unfriend/<int:user_id>', methods=['POST'])
@login_required
def unfriend(user_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM followers WHERE (requester_id=%s AND receiver_id=%s) OR (requester_id=%s AND receiver_id=%s)", (current_user.id, user_id, user_id, current_user.id))
            conn.commit()
            flash('Unfriended.', 'success')
    finally:
        conn.close()
    return redirect(url_for('index'))

# ==========================================
# CHAT SYSTEM
# ==========================================
@app.route('/chat')
@login_required
def chat_page():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Get pinned friend IDs
            cursor.execute("SELECT friend_id FROM pinned_friends WHERE user_id=%s", (current_user.id,))
            pinned_ids = [r['friend_id'] for r in cursor.fetchall()]
            
            # Get all accepted friends with online status and unread counts
            cursor.execute("""
                SELECT u.id, u.username, u.uid, u.profile_pic,
                       (u.last_active >= NOW() - INTERVAL 5 MINUTE) as is_online,
                       (SELECT COUNT(*) FROM messages WHERE sender_id = u.id AND receiver_id = %s AND is_read = FALSE) as unread_count
                FROM users u
                WHERE u.id IN (
                    SELECT receiver_id FROM followers WHERE requester_id=%s AND status='accepted'
                    UNION
                    SELECT requester_id FROM followers WHERE receiver_id=%s AND status='accepted'
                )
            """, (current_user.id, current_user.id, current_user.id))
            all_friends = cursor.fetchall()
            
            # Sort: pinned first
            pinned = [f for f in all_friends if f['id'] in pinned_ids]
            unpinned = [f for f in all_friends if f['id'] not in pinned_ids]
            friends = pinned + unpinned
    finally:
        conn.close()
    return render_template('user/chat.html', friends=friends, pinned_ids=pinned_ids)

@app.route('/api/friends/status')
@login_required
def get_friends_status():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Get online status and unread count for all accepted friends
            cursor.execute("""
                SELECT u.id,
                       (u.last_active >= NOW() - INTERVAL 5 MINUTE) as is_online,
                       (SELECT COUNT(*) FROM messages WHERE sender_id = u.id AND receiver_id = %s AND is_read = FALSE) as unread_count
                FROM users u
                WHERE u.id IN (
                    SELECT receiver_id FROM followers WHERE requester_id=%s AND status='accepted'
                    UNION
                    SELECT requester_id FROM followers WHERE receiver_id=%s AND status='accepted'
                )
            """, (current_user.id, current_user.id, current_user.id))
            friends = cursor.fetchall()
            return jsonify({'friends': friends})
    finally:
        conn.close()

@app.route('/api/messages/<int:friend_id>', methods=['GET'])
@login_required
def get_messages(friend_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            # Get pinned messages first
            cursor.execute("""
                SELECT m.*, u.username as sender_name FROM messages m
                JOIN users u ON m.sender_id = u.id
                WHERE ((m.sender_id=%s AND m.receiver_id=%s) OR (m.sender_id=%s AND m.receiver_id=%s))
                AND m.is_pinned = TRUE
                ORDER BY m.created_at DESC LIMIT 5
            """, (current_user.id, friend_id, friend_id, current_user.id))
            pinned = list(cursor.fetchall())
            
            cursor.execute("""
                SELECT m.*, u.username as sender_name FROM messages m
                JOIN users u ON m.sender_id = u.id
                WHERE (m.sender_id=%s AND m.receiver_id=%s) OR (m.sender_id=%s AND m.receiver_id=%s)
                ORDER BY m.created_at ASC LIMIT 100
            """, (current_user.id, friend_id, friend_id, current_user.id))
            msgs = list(cursor.fetchall())
            # Mark as read
            cursor.execute("UPDATE messages SET is_read=TRUE WHERE sender_id=%s AND receiver_id=%s AND is_read=FALSE", (friend_id, current_user.id))
            conn.commit()
            for m in msgs + pinned:
                if m.get('created_at'):
                    m['created_at'] = m['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            return jsonify({'messages': msgs, 'pinned': pinned, 'current_user_id': current_user.id})
    finally:
        conn.close()

@app.route('/api/messages/<int:friend_id>', methods=['POST'])
@login_required
def send_message(friend_id):
    # Check if it's a JSON request (text) or form-data (image)
    if request.content_type and 'multipart/form-data' in request.content_type:
        message = request.form.get('message', '').strip()
        image = request.files.get('image')
        image_path = None
        if image and allowed_file(image.filename):
            ext = image.filename.rsplit('.', 1)[1].lower()
            image_path = f"chat_{current_user.id}_{uuid.uuid4().hex}.{ext}"
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], image_path))
        if not message and not image_path:
            return jsonify({'error': 'Empty'}), 400
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("INSERT INTO messages (sender_id, receiver_id, message, image_path) VALUES (%s, %s, %s, %s)", (current_user.id, friend_id, message or '', image_path))
                conn.commit()
                return jsonify({'status': 'sent'})
        finally:
            conn.close()
    else:
        data = request.get_json()
        message = data.get('message', '').strip()
        if not message:
            return jsonify({'error': 'Empty message'}), 400
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("INSERT INTO messages (sender_id, receiver_id, message) VALUES (%s, %s, %s)", (current_user.id, friend_id, message))
                conn.commit()
                return jsonify({'status': 'sent'})
        finally:
            conn.close()

@app.route('/api/messages/pin/<int:msg_id>', methods=['POST'])
@login_required
def pin_message(msg_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("UPDATE messages SET is_pinned = NOT is_pinned WHERE id=%s AND (sender_id=%s OR receiver_id=%s)", (msg_id, current_user.id, current_user.id))
            conn.commit()
            return jsonify({'status': 'toggled'})
    finally:
        conn.close()

@app.route('/api/messages/forward', methods=['POST'])
@login_required
def forward_message():
    data = request.get_json()
    msg_id = data.get('msg_id')
    target_id = data.get('target_id')
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT message, image_path FROM messages WHERE id=%s", (msg_id,))
            original = cursor.fetchone()
            if original:
                fwd_msg = f"[Forwarded] {original['message']}" if original['message'] else '[Forwarded Image]'
                cursor.execute("INSERT INTO messages (sender_id, receiver_id, message, image_path) VALUES (%s, %s, %s, %s)", (current_user.id, target_id, fwd_msg, original.get('image_path')))
                conn.commit()
            return jsonify({'status': 'forwarded'})
    finally:
        conn.close()

@app.route('/api/favourite/<int:friend_id>', methods=['POST'])
@login_required
def toggle_favourite(friend_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM pinned_friends WHERE user_id=%s AND friend_id=%s", (current_user.id, friend_id))
            if cursor.fetchone():
                cursor.execute("DELETE FROM pinned_friends WHERE user_id=%s AND friend_id=%s", (current_user.id, friend_id))
            else:
                cursor.execute("INSERT INTO pinned_friends (user_id, friend_id) VALUES (%s, %s)", (current_user.id, friend_id))
            conn.commit()
            return jsonify({'status': 'toggled'})
    finally:
        conn.close()

@app.route('/gaming_ids/delete/<int:gid_id>', methods=['POST'])
@login_required
def delete_gaming_id(gid_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM gaming_ids WHERE id = %s AND user_id = %s", (gid_id, current_user.id))
            conn.commit()
            flash('Game UID removed.', 'success')
    finally:
        conn.close()
    return redirect(url_for('edit_profile'))

@app.route('/api/unread_count', methods=['GET'])
@login_required
def unread_count():
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) as c FROM messages WHERE receiver_id=%s AND is_read=FALSE", (current_user.id,))
            count = cursor.fetchone()['c']
            return jsonify({'count': count})
    finally:
        conn.close()

if __name__ == '__main__':
    app.run(debug=True)
