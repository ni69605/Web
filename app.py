from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import mysql.connector
from functools import wraps
import traceback
import os

# ------------------ Flask App & Mail ------------------
app = Flask(__name__)
app.secret_key = 'worldhotel1234'

# Production settings
IS_PRODUCTION = True  # Set to True for deployment
BASE_URL = 'https://24071141.tbcstudentserver.com'

# MAIL CONFIG
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'nilimakc46@gmail.com'
app.config['MAIL_PASSWORD'] = 'zbjsbixhbfzqkaow'
app.config['MAIL_DEFAULT_SENDER'] = 'nilimakc46@gmail.com'
mail = Mail(app)

serializer = URLSafeTimedSerializer(app.secret_key)

# ------------------ Database Connection ------------------
def get_db_connection():
    """Create a new database connection"""
    try:
        conn = mysql.connector.connect(
            host="24071141.tbcstudentserver.com",
            user="sacstrsx_24071141",
            password="50%vsFdJFMiH!4Fp",
            database="sacstrsx_24071141",
            port=3306
        )
        return conn
    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        raise

# Helper function to get cursor with dictionary results
def get_dict_cursor(conn):
    """Get cursor that returns results as dictionaries"""
    return conn.cursor(dictionary=True)

#admin required
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session or session.get('role') != 'admin':
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function    

#helper function
@app.route('/api/booking/constraints')
def get_booking_constraints_api():
    """API endpoint to get booking constraints"""
    try:
        max_booking_days = get_booking_constraint('max_booking_days')
        max_advance_days = get_booking_constraint('max_advance_days')
        
        return jsonify({
            'success': True,
            'constraints': {
                'max_booking_days': max_booking_days,
                'max_advance_days': max_advance_days
            }
        })
    except Exception as e:
        print(f"Error getting booking constraints: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'constraints': {
                'max_booking_days': 30,
                'max_advance_days': 365
            }
        })

# ------------------ Context Processor ------------------
@app.context_processor
def inject_user():
    """Inject user info into all templates"""
    if 'loggedin' in session:
        return dict(logged_in=True, current_user=session.get('username'), user_role=session.get('role'))
    return dict(logged_in=False, current_user=None, user_role=None)

# ------------------ Routes ------------------

@app.route('/')
def home():
    """Home page route"""
    return render_template('home.html')

@app.route('/location')
def location():
    """Location page route"""
    logged_in = 'loggedin' in session
    return render_template('location.html', logged_in=logged_in)

@app.route('/book')
def book():
    """Book page route - requires login"""
    location_param = request.args.get('location')
    
    if 'loggedin' not in session:
        flash('Please login to make a booking.', 'error')
        # Store the intended URL for redirect after login
        if location_param:
            session['redirect_after_login'] = f'/book?location={location_param}'
        else:
            session['redirect_after_login'] = '/book'
        return redirect(url_for('login'))
    
    return render_template('book.html', selected_location=location_param)

@app.route('/about')
def about():
    """About page route"""
    return render_template('about.html')

@app.route('/contact')
def contact():
    """Contact page route"""
    return render_template('contact.html')

# ------------------ Get Rooms API ------------------
@app.route('/get_rooms')
def get_rooms():
    """API endpoint to get rooms for a specific location"""
    try:
        location = request.args.get('location')
        
        if not location:
            return jsonify([])
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("""
            SELECT roomid, location, room_type, room_image, description, 
                   occupancy, normal_price, peak_price, no_of_rooms, status
            FROM hotel_rooms 
            WHERE location = %s AND status = 'Available' AND no_of_rooms > 0
            ORDER BY room_type
        """, (location,))
        
        rooms = cursor.fetchall()
        
        cursor.close()
        db.close()
        
        return jsonify(rooms)
        
    except Exception as e:
        print(f"Error fetching rooms: {e}")
        return jsonify({'error': 'Server error'}), 500

# ------------------ Login Route ------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page route"""
    if 'loggedin' in session:
        if session.get('role') == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('user_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if not username or not password:
            flash('Please fill in all fields.', 'error')
            return render_template('login.html')

        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("SELECT * FROM users WHERE username=%s AND status=1", (username,))
        user = cursor.fetchone()
        cursor.close()
        db.close()

        if user and check_password_hash(user['password'], password):
            session['loggedin'] = True
            session['id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            
            flash(f'Welcome back, {user["fullname"]}!', 'success')
            
            # Check if there's a redirect URL stored in session
            redirect_url = session.pop('redirect_after_login', None)
            if redirect_url:
                return redirect(redirect_url)
            elif user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            flash('Invalid username or password, or account not activated!', 'error')

    return render_template('login.html')

# ------------------ Signup Route ------------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Signup page route"""
    if request.method == 'POST':
        fullname = request.form.get('name')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm-password')
        privacy = request.form.get('privacy-policy')

        if not all([fullname, email, username, password, confirm_password]):
            flash('Please fill in all fields!', 'error')
            return render_template('signup.html')

        if not privacy:
            flash('You must accept the Terms of Service and Privacy Policy!', 'error')
            return render_template('signup.html')

        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return render_template('signup.html')

        db = get_db_connection()
        cursor = get_dict_cursor(db)

        cursor.execute("SELECT id FROM users WHERE email=%s OR username=%s", (email, username))
        if cursor.fetchone():
            flash('User with this email or username already exists!', 'error')
            cursor.close()
            db.close()
            return render_template('signup.html')

        hashed_password = generate_password_hash(password)
        try:
            cursor.execute("""
                INSERT INTO users (fullname, username, email, password, role, status)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (fullname, username, email, hashed_password, 'user', 0))
            db.commit()

            token = serializer.dumps(email, salt='email-confirm')
            activation_link = f"{BASE_URL}/activate/{token}"

            try:
                # FIXED: Removed emoji from subject line
                msg = Message(
                    subject="Activate Your Account - World Hotel",
                    recipients=[email],
                    sender=app.config['MAIL_USERNAME']
                )
                
                msg.html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f4f4f4;
            margin: 0;
            padding: 0;
        }}
        .container {{
            max-width: 600px;
            margin: 20px auto;
            background: #ffffff;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 0 20px rgba(0,0,0,0.1);
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
        }}
        .icon {{
            font-size: 60px;
            margin-bottom: 15px;
        }}
        .content {{
            padding: 40px;
        }}
        .greeting {{
            font-size: 20px;
            margin-bottom: 20px;
            color: #333;
        }}
        .message {{
            color: #666;
            margin-bottom: 30px;
            font-size: 16px;
            line-height: 1.8;
        }}
        .button {{
            display: inline-block;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white !important;
            padding: 15px 40px;
            text-decoration: none;
            border-radius: 30px;
            font-weight: 600;
            font-size: 16px;
            margin: 20px 0;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
        }}
        .button:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6);
        }}
        .footer {{
            background: #f8f9fa;
            padding: 30px;
            text-align: center;
            color: #666;
            font-size: 14px;
        }}
        .footer a {{
            color: #667eea;
            text-decoration: none;
        }}
        .divider {{
            height: 2px;
            background: linear-gradient(to right, transparent, #667eea, transparent);
            margin: 30px 0;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="icon">🏨</div>
            <h1>Welcome to World Hotel!</h1>
        </div>
        
        <div class="content">
            <p class="greeting">Hello {fullname},</p>
            
            <p class="message">
                Thank you for signing up! We're excited to have you join our World hotel family. 
                To complete your registration and start booking your dream stays, please activate your account by clicking the button below.
            </p>
            
            <center>
                <a href="{activation_link}" class="button">Activate My Account</a>
            </center>
            
            <div class="divider"></div>
            
            <p class="message" style="font-size: 14px;">
                <strong>Your Account Details:</strong><br>
                Email: {email}<br>
                Username: {username}
            </p>
            
            <p class="message" style="font-size: 14px; color: #999;">
                If you didn't create an account with us, please ignore this email or contact our support team.
            </p>
            
            <p class="message" style="font-size: 13px; color: #dc3545;">
                This activation link will expire in 1 hour for security reasons.
            </p>
        </div>
        
        <div class="footer">
            <p><strong>World Hotel</strong></p>
            <p>Your comfort is our priority</p>
            <p style="margin-top: 20px;">
                Need help? Contact us at <a href="mailto:info@worldhotel.com">info@worldhotel.com</a>
            </p>
            <p style="margin-top: 15px; font-size: 12px; color: #999;">
                This is an automated email. Please do not reply directly to this message.
            </p>
</body>
</html>
                """
                mail.send(msg)
                flash('Account created successfully! Please check your email to activate your account.', 'success')
            except Exception as e:
                print(f"Error sending email: {e}")
                flash('Account created but email could not be sent. Please contact support.', 'error')

        except Exception as e:
            db.rollback()
            print(f"Error creating account: {e}")
            flash('An error occurred. Please try again.', 'error')
        finally:
            cursor.close()
            db.close()

        return render_template('signup.html')

    return render_template('signup.html')

# ------------------ Activate Account ------------------
@app.route('/activate/<token>')
def activate(token):
    """Activate user account via email token"""
    try:
        email = serializer.loads(token, salt='email-confirm', max_age=3600)
        
        db = get_db_connection()
        cursor = db.cursor()
        
        cursor.execute("UPDATE users SET status=1 WHERE email=%s", (email,))
        db.commit()
        cursor.close()
        db.close()
        
        flash('Account activated successfully! You can now login.', 'success')
        return redirect(url_for('login'))
        
    except Exception as e:
        print(f"Activation error: {e}")
        flash('Activation link expired or invalid! Please contact support.', 'error')
        return redirect(url_for('signup'))

# ------------------ User Dashboard ------------------
@app.route('/user/dashboard')
def user_dashboard():
    """User dashboard - only accessible when logged in"""
    if 'loggedin' not in session or session.get('role') != 'user':
        flash('Please login to access this page.', 'error')
        return redirect(url_for('login'))
    
    db = get_db_connection()
    cursor = get_dict_cursor(db)
    
    cursor.execute("SELECT id, fullname, username, email FROM users WHERE id=%s", (session['id'],))
    user_data = cursor.fetchone()
    
    cursor.execute("""
        SELECT booking_id, room_type, location, checkin_date, checkout_date,
               nights, adults, total_price, booking_status, created_at
        FROM bookings
        WHERE user_id = %s
        ORDER BY created_at DESC
    """, (session['id'],))
    
    bookings = cursor.fetchall()
    
    active_bookings = [b for b in bookings if b['booking_status'] != 'Cancelled']
    total_bookings = len(active_bookings)
    confirmed_bookings = sum(1 for b in bookings if b['booking_status'] == 'Confirmed')
    pending_bookings = sum(1 for b in bookings if b['booking_status'] == 'Pending')
    cancelled_bookings = sum(1 for b in bookings if b['booking_status'] == 'Cancelled')
    
    cursor.close()
    db.close()
    
    return render_template('user/user_dashboard.html', 
                          user_data=user_data,
                          bookings=bookings,
                          total_bookings=total_bookings,
                          confirmed_bookings=confirmed_bookings,
                          pending_bookings=pending_bookings,
                          cancelled_bookings=cancelled_bookings)

# ------------------ Update Profile ------------------
@app.route('/update_profile', methods=['POST'])
def update_profile():
    """Update user profile"""
    if 'loggedin' not in session:
        flash('Please login first.', 'error')
        return redirect(url_for('login'))
    
    fullname = request.form.get('fullname')
    email = request.form.get('email')
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    db = get_db_connection()
    cursor = get_dict_cursor(db)
    
    try:
        cursor.execute("""
            UPDATE users SET fullname=%s, email=%s WHERE id=%s
        """, (fullname, email, session['id']))
        
        if current_password and new_password:
            cursor.execute("SELECT password FROM users WHERE id=%s", (session['id'],))
            user = cursor.fetchone()
            
            if not check_password_hash(user['password'], current_password):
                flash('Current password is incorrect!', 'error')
                return redirect(url_for('user_dashboard'))
            
            if new_password != confirm_password:
                flash('New passwords do not match!', 'error')
                return redirect(url_for('user_dashboard'))
            
            hashed_password = generate_password_hash(new_password)
            cursor.execute("UPDATE users SET password=%s WHERE id=%s", (hashed_password, session['id']))
        
        db.commit()
        flash('Profile updated successfully!', 'success')
        
    except Exception as e:
        db.rollback()
        print(f"Error updating profile: {e}")
        flash('An error occurred while updating profile.', 'error')
    finally:
        cursor.close()
        db.close()
    
    return redirect(url_for('user_dashboard'))

# ------------------ Admin Dashboard ------------------
@app.route('/admin/dashboard')
def admin_dashboard():
    """Admin dashboard - only accessible for admins"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('login'))
    
    db = get_db_connection()
    cursor = get_dict_cursor(db)
    
    try:
        # Get all users
        cursor.execute("SELECT id, fullname, username, email, role, status FROM users")
        users = cursor.fetchall()
        
        # Get all bookings with user names
        cursor.execute("""
            SELECT b.*, u.fullname as guest_name 
            FROM bookings b 
            JOIN users u ON b.user_id = u.id 
            ORDER BY b.created_at DESC
        """)
        all_bookings = cursor.fetchall()
        
        # Get admin data
        cursor.execute("SELECT fullname, username, email FROM users WHERE id=%s", (session['id'],))
        admin_data = cursor.fetchone()
        
        # Calculate stats
        cursor.execute("SELECT COUNT(*) as count FROM users")
        total_users_result = cursor.fetchone()
        total_users = total_users_result['count'] if total_users_result else 0
        
        cursor.execute("SELECT COUNT(*) as count FROM bookings WHERE booking_status != 'Cancelled'")
        total_bookings_result = cursor.fetchone()
        total_bookings = total_bookings_result['count'] if total_bookings_result else 0
        
        cursor.execute("SELECT SUM(total_price) as total FROM bookings WHERE booking_status = 'Confirmed'")
        result = cursor.fetchone()
        total_revenue = float(result['total']) if result and result['total'] else 0.0
        
        cursor.execute("SELECT SUM(no_of_rooms) as total FROM hotel_rooms WHERE status = 'Available'")
        result = cursor.fetchone()
        active_rooms = float(result['total']) if result and result['total'] else 0.0
        
        cursor.execute("SELECT COUNT(*) as count FROM bookings WHERE booking_status = 'Cancelled'")
        cancelled_result = cursor.fetchone()
        cancelled_bookings = cancelled_result['count'] if cancelled_result else 0
        
        cursor.execute("SELECT COUNT(*) as count FROM bookings WHERE booking_status = 'Pending'")
        pending_result = cursor.fetchone()
        pending_bookings = pending_result['count'] if pending_result else 0
        
    except Exception as e:
        print(f"Error fetching admin dashboard data: {e}")
        traceback.print_exc()
        users = []
        all_bookings = []
        admin_data = None
        total_users = 0
        total_bookings = 0
        total_revenue = 0
        active_rooms = 0
        cancelled_bookings = 0
        pending_bookings = 0
    
    cursor.close()
    db.close()
    
    return render_template('admin/admin_dashboard.html', 
                          users=users,
                          all_bookings=all_bookings,
                          admin_data=admin_data,
                          total_users=total_users,
                          total_bookings=total_bookings,
                          total_revenue=total_revenue,
                          active_rooms=active_rooms,
                          cancelled_bookings=cancelled_bookings,
                          pending_bookings=pending_bookings)

# ------------------ Update Admin Profile ------------------
@app.route('/update_admin_profile', methods=['POST'])
def update_admin_profile():
    """Update admin profile"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('login'))
    
    fullname = request.form.get('fullname')
    email = request.form.get('email')
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    db = get_db_connection()
    cursor = get_dict_cursor(db)
    
    try:
        cursor.execute("""
            UPDATE users SET fullname=%s, email=%s WHERE id=%s
        """, (fullname, email, session['id']))
        
        if current_password and new_password:
            cursor.execute("SELECT password FROM users WHERE id=%s", (session['id'],))
            user = cursor.fetchone()
            
            if not check_password_hash(user['password'], current_password):
                flash('Current password is incorrect!', 'error')
                return redirect(url_for('admin_dashboard'))
            
            if new_password != confirm_password:
                flash('New passwords do not match!', 'error')
                return redirect(url_for('admin_dashboard'))
            
            hashed_password = generate_password_hash(new_password)
            cursor.execute("UPDATE users SET password=%s WHERE id=%s", (hashed_password, session['id']))
        
        db.commit()
        flash('Profile updated successfully!', 'success')
        
    except Exception as e:
        db.rollback()
        print(f"Error updating admin profile: {e}")
        flash('An error occurred while updating profile.', 'error')
    finally:
        cursor.close()
        db.close()
    
    return redirect(url_for('admin_dashboard'))

# ------------------ HOTEL MANAGEMENT ROUTES ------------------
@app.route('/api/hotels')
def get_hotels():
    """API endpoint to get all hotels - FIXED VERSION"""
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # FIRST: Clean up any duplicate hotels before fetching
        print("DEBUG: Checking for duplicate hotels...")
        
        # Find and delete duplicate hotels (keep only one per location)
        cursor.execute("""
            DELETE h1 FROM hotel h1
            INNER JOIN hotel h2 
            WHERE 
                h1.hotelid < h2.hotelid AND 
                h1.location = h2.location
        """)
        
        deleted_count = cursor.rowcount
        if deleted_count > 0:
            print(f"DEBUG: Deleted {deleted_count} duplicate hotels")
            db.commit()
        
        # SECOND: If no hotels exist, create them from hotel_rooms
        cursor.execute("SELECT COUNT(*) as count FROM hotel")
        hotel_count_result = cursor.fetchone()
        hotel_count = hotel_count_result['count'] if hotel_count_result else 0
        
        if hotel_count == 0:
            print("DEBUG: No hotels found in hotel table, creating from hotel_rooms...")
            cursor.execute("SELECT DISTINCT location FROM hotel_rooms")
            locations_data = cursor.fetchall()
            locations = [loc['location'] for loc in locations_data] if locations_data else []
            print(f"DEBUG: Found {len(locations)} unique locations in hotel_rooms")
            
            for location in locations:
                # Check if location already exists (shouldn't, but just in case)
                cursor.execute("SELECT hotelid FROM hotel WHERE location = %s", (location,))
                if not cursor.fetchone():
                    # Use consistent naming
                    hotel_name = f"World Hotel - {location}"
                    cursor.execute("INSERT INTO hotel (hotelname, location) VALUES (%s, %s)", 
                                  (hotel_name, location))
                    print(f"DEBUG: Created hotel: {hotel_name}")
            
            db.commit()
            print(f"DEBUG: Created {len(locations)} hotel entries")
        
        # THIRD: Get hotels with room counts - ONLY ONE PER LOCATION
        cursor.execute("""
            SELECT 
                h.hotelid,
                h.hotelname,
                h.location,
                COALESCE(COUNT(DISTINCT hr.room_type), 0) as room_types,
                COALESCE(SUM(hr.no_of_rooms), 0) as total_rooms,
                COALESCE(SUM(CASE WHEN hr.status = 'Available' THEN hr.no_of_rooms ELSE 0 END), 0) as available_rooms,
                COALESCE(MIN(hr.normal_price), 0) as starting_price
            FROM hotel h
            LEFT JOIN hotel_rooms hr ON h.location = hr.location
            GROUP BY h.location  -- GROUP BY LOCATION ONLY to ensure one per location
            HAVING total_rooms > 0  -- Only show hotels with rooms
            ORDER BY h.location
        """)
        
        hotels = cursor.fetchall()
        
        # If still getting duplicates, force unique by location
        unique_hotels = []
        seen_locations = set()
        
        for hotel in hotels:
            if hotel['location'] not in seen_locations:
                seen_locations.add(hotel['location'])
                unique_hotels.append(hotel)
        
        cursor.close()
        db.close()
        
        print(f"DEBUG: Returning {len(unique_hotels)} unique hotels")
        return jsonify(unique_hotels)
        
    except Exception as e:
        print(f"ERROR in get_hotels: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
    

#location
@app.route('/api/hotel/<location>')
def get_hotel_details(location):
    """API endpoint to get hotel details by location - FIXED"""
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Get hotel info - only ONE hotel per location
        cursor.execute("""
            SELECT * FROM hotel 
            WHERE location = %s 
            LIMIT 1
        """, (location,))
        
        hotel = cursor.fetchone()
        
        if hotel:
            # Get all rooms for this hotel
            cursor.execute("SELECT * FROM hotel_rooms WHERE location = %s ORDER BY room_type", (location,))
            rooms = cursor.fetchall()
            hotel['rooms'] = rooms
        
        cursor.close()
        db.close()
        
        if hotel:
            return jsonify(hotel)
        else:
            return jsonify({'error': 'Hotel not found'}), 404
            
    except Exception as e:
        print(f"Error fetching hotel details: {e}")
        return jsonify({'error': str(e)}), 500

#rooms
@app.route('/api/get_room/<int:room_id>')
def get_room_details_api(room_id):
    """API endpoint to get room details for editing"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("SELECT * FROM hotel_rooms WHERE roomid = %s", (room_id,))
        room = cursor.fetchone()
        
        cursor.close()
        db.close()
        
        if room:
            return jsonify({'success': True, 'room': room})
        else:
            return jsonify({'success': False, 'message': 'Room not found'}), 404
            
    except Exception as e:
        print(f"Error fetching room details: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

#add hotel
@app.route('/admin/add_hotel', methods=['POST'])
def admin_add_hotel():
    """Admin add a new hotel - FIXED to prevent duplicates"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        hotel_name = request.form.get('hotel_name')
        location = request.form.get('location')
        
        if not hotel_name or not location:
            return jsonify({'success': False, 'message': 'Hotel name and location are required'}), 400
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # CRITICAL FIX: Check if hotel already exists with same location
        cursor.execute("SELECT hotelid FROM hotel WHERE LOWER(location) = LOWER(%s)", (location,))
        existing = cursor.fetchone()
        
        if existing:
            cursor.close()
            db.close()
            return jsonify({
                'success': False, 
                'message': f'Hotel with location "{location}" already exists!'
            }), 400
        
        # Also check for similar names
        cursor.execute("SELECT hotelid FROM hotel WHERE LOWER(hotelname) = LOWER(%s)", (hotel_name,))
        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Hotel with similar name already exists'}), 400
        
        # Insert new hotel
        cursor.execute("INSERT INTO hotel (hotelname, location) VALUES (%s, %s)", (hotel_name, location))
        hotel_id = cursor.lastrowid
        
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({
            'success': True, 
            'message': 'Hotel added successfully',
            'hotel_id': hotel_id
        })
        
    except Exception as e:
        print(f"Error adding hotel: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

#delete hotel
@app.route('/admin/delete_hotel/<int:hotel_id>', methods=['POST'])
def admin_delete_hotel(hotel_id):
    """Admin delete a hotel"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Get hotel location
        cursor.execute("SELECT location FROM hotel WHERE hotelid = %s", (hotel_id,))
        hotel = cursor.fetchone()
        
        if not hotel:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Hotel not found'}), 404
        
        location = hotel['location']
        
        # Check for bookings
        cursor.execute("SELECT COUNT(*) as count FROM bookings WHERE location = %s", (location,))
        booking_count_result = cursor.fetchone()
        booking_count = booking_count_result['count'] if booking_count_result else 0
        
        if booking_count > 0:
            cursor.close()
            db.close()
            return jsonify({
                'success': False, 
                'message': f'Cannot delete hotel. There are {booking_count} bookings.'
            }), 400
        
        # Delete rooms first
        cursor.execute("DELETE FROM hotel_rooms WHERE location = %s", (location,))
        
        # Delete hotel
        cursor.execute("DELETE FROM hotel WHERE hotelid = %s", (hotel_id,))
        
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({'success': True, 'message': 'Hotel deleted successfully'})
        
    except Exception as e:
        db.rollback()
        print(f"Error deleting hotel: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

#update the hotel
@app.route('/admin/update_hotel/<int:hotel_id>', methods=['POST'])
def admin_update_hotel(hotel_id):
    """Admin update hotel details"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        hotel_name = request.form.get('hotel_name')
        location = request.form.get('location')
        
        if not hotel_name or not location:
            return jsonify({'success': False, 'message': 'Hotel name and location are required'}), 400
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Check if another hotel has same name or location
        cursor.execute("""
            SELECT hotelid FROM hotel 
            WHERE (hotelname = %s OR location = %s) AND hotelid != %s
        """, (hotel_name, location, hotel_id))
        
        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Hotel name or location already exists'}), 400
        
        # Update hotel
        cursor.execute("""
            UPDATE hotel SET hotelname = %s, location = %s WHERE hotelid = %s
        """, (hotel_name, location, hotel_id))
        
        # Update all rooms with new location
        cursor.execute("UPDATE hotel_rooms SET location = %s WHERE location = (SELECT location FROM hotel WHERE hotelid = %s)", 
                      (location, hotel_id))
        
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({'success': True, 'message': 'Hotel updated successfully'})
        
    except Exception as e:
        db.rollback()
        print(f"Error updating hotel: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

#add rooms
@app.route('/admin/add_room', methods=['POST'])
def admin_add_room():
    """Admin add a new room"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        location = request.form.get('location')
        room_type = request.form.get('room_type')
        normal_price = float(request.form.get('normal_price', 0))
        peak_price = float(request.form.get('peak_price', 0))
        no_of_rooms = int(request.form.get('no_of_rooms', 1))
        occupancy = request.form.get('occupancy', '2 Guests')
        description = request.form.get('description', '')
        
        if not all([location, room_type, normal_price, peak_price]):
            return jsonify({'success': False, 'message': 'All required fields must be filled'}), 400
        
        if normal_price <= 0 or peak_price <= 0:
            return jsonify({'success': False, 'message': 'Prices must be greater than 0'}), 400
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Check if room type exists for this location
        cursor.execute("SELECT roomid FROM hotel_rooms WHERE location = %s AND room_type = %s", (location, room_type))
        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': f'{room_type} room already exists in {location}'}), 400
        
        # Insert room
        cursor.execute("""
            INSERT INTO hotel_rooms (location, room_type, normal_price, peak_price, 
                                   no_of_rooms, occupancy, description, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'Available')
        """, (location, room_type, normal_price, peak_price, no_of_rooms, occupancy, description))
        
        room_id = cursor.lastrowid
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({
            'success': True, 
            'message': 'Room added successfully',
            'room_id': room_id
        })
        
    except Exception as e:
        print(f"Error adding room: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

#update rooms
@app.route('/admin/update_room/<int:room_id>', methods=['POST'])
def admin_update_room(room_id):
    """Admin update room"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        room_type = request.form.get('room_type')
        normal_price = request.form.get('normal_price')
        peak_price = request.form.get('peak_price')
        no_of_rooms = request.form.get('no_of_rooms')
        status = request.form.get('status')
        description = request.form.get('description', '')
        occupancy = request.form.get('occupancy')
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Get current room info to check if we need to update room_type
        cursor.execute("SELECT location, room_type FROM hotel_rooms WHERE roomid = %s", (room_id,))
        current_room = cursor.fetchone()
        
        if not current_room:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Room not found'}), 404
        
        update_fields = []
        params = []
        
        # Check if room_type is being changed and if it conflicts with existing room
        if room_type and room_type != current_room['room_type']:
            cursor.execute("SELECT roomid FROM hotel_rooms WHERE location = %s AND room_type = %s", 
                          (current_room['location'], room_type))
            if cursor.fetchone():
                cursor.close()
                db.close()
                return jsonify({'success': False, 'message': f'{room_type} room already exists in this location'}), 400
            update_fields.append("room_type = %s")
            params.append(room_type)
        
        if normal_price:
            update_fields.append("normal_price = %s")
            params.append(float(normal_price))
        
        if peak_price:
            update_fields.append("peak_price = %s")
            params.append(float(peak_price))
        
        if no_of_rooms:
            update_fields.append("no_of_rooms = %s")
            params.append(int(no_of_rooms))
        
        if status:
            update_fields.append("status = %s")
            params.append(status)
        
        if description is not None:
            update_fields.append("description = %s")
            params.append(description)
        
        if occupancy:
            update_fields.append("occupancy = %s")
            params.append(occupancy)
        
        if not update_fields:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'No fields to update'}), 400
        
        params.append(room_id)
        query = f"UPDATE hotel_rooms SET {', '.join(update_fields)} WHERE roomid = %s"
        
        cursor.execute(query, tuple(params))
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({'success': True, 'message': 'Room updated successfully'})
        
    except Exception as e:
        db.rollback()
        print(f"Error updating room: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

#delete room
@app.route('/admin/delete_room/<int:room_id>', methods=['POST'])
def admin_delete_room(room_id):
    """Admin delete a room"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Check for bookings
        cursor.execute("SELECT COUNT(*) as count FROM bookings WHERE room_id = %s", (room_id,))
        booking_count_result = cursor.fetchone()
        booking_count = booking_count_result['count'] if booking_count_result else 0
        
        if booking_count > 0:
            cursor.close()
            db.close()
            return jsonify({
                'success': False, 
                'message': f'Cannot delete room. There are {booking_count} bookings.'
            }), 400
        
        cursor.execute("DELETE FROM hotel_rooms WHERE roomid = %s", (room_id,))
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({'success': True, 'message': 'Room deleted successfully'})
        
    except Exception as e:
        db.rollback()
        print(f"Error deleting room: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

# ------------------ User Management Routes ------------------

@app.route('/admin/activate_user/<int:user_id>', methods=['POST'])
def admin_activate_user(user_id):
    """Admin activate a user account"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("UPDATE users SET status=1 WHERE id=%s", (user_id,))
        db.commit()
        cursor.close()
        db.close()
        return jsonify({'success': True, 'message': 'User activated successfully'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/add_user', methods=['POST'])
def admin_add_user():
    """Admin add a new user"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        fullname = request.form.get('fullname')
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'user')
        
        if not all([fullname, username, email, password]):
            return jsonify({'success': False, 'message': 'All fields are required'}), 400
        
        if len(password) < 8:
            return jsonify({'success': False, 'message': 'Password must be at least 8 characters'}), 400
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("SELECT id FROM users WHERE email=%s OR username=%s", (email, username))
        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'User already exists'}), 400
        
        hashed_password = generate_password_hash(password)
        cursor.execute("""
            INSERT INTO users (fullname, username, email, password, role, status)
            VALUES (%s, %s, %s, %s, %s, 1)
        """, (fullname, username, email, hashed_password, role))
        
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({'success': True, 'message': 'User added successfully'})
        
    except Exception as e:
        print(f"Error adding user: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/update_user', methods=['POST'])
def admin_update_user():
    """Admin update user details"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        user_id = request.form.get('userId')
        fullname = request.form.get('fullname')
        email = request.form.get('email')
        username = request.form.get('username')
        role = request.form.get('role')
        status = request.form.get('status', '0')
        
        if not user_id or not fullname or not email or not username:
            return jsonify({'success': False, 'message': 'Required fields missing'}), 400
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("""
            SELECT id FROM users 
            WHERE (email=%s OR username=%s) AND id != %s
        """, (email, username, user_id))
        
        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Email or username already exists'}), 400
        
        cursor.execute("""
            UPDATE users 
            SET fullname=%s, email=%s, username=%s, role=%s, status=%s 
            WHERE id=%s
        """, (fullname, email, username, role, 1 if status == '1' else 0, user_id))
        
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({'success': True, 'message': 'User updated successfully'})
        
    except Exception as e:
        print(f"Error updating user: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
def admin_delete_user(user_id):
    """Admin delete a user account"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        current_admin_id = session['id']
        
        if user_id == current_admin_id:
            return jsonify({'success': False, 'message': 'You cannot delete your own account!'}), 400
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("SELECT role FROM users WHERE id=%s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'success': False, 'message': 'User not found'}), 404
        
        if user['role'] == 'admin':
            cursor.execute("SELECT COUNT(*) as admin_count FROM users WHERE role='admin'")
            admin_count_result = cursor.fetchone()
            admin_count = admin_count_result['admin_count'] if admin_count_result else 0
            
            if admin_count <= 1:
                cursor.close()
                db.close()
                return jsonify({'success': False, 'message': 'Cannot delete the last admin account!'}), 400
        
        cursor.execute("DELETE FROM bookings WHERE user_id=%s", (user_id,))
        cursor.execute("DELETE FROM users WHERE id=%s", (user_id,))
        
        db.commit()
        cursor.close()
        db.close()
        
        return jsonify({'success': True, 'message': 'User deleted successfully'})
        
    except Exception as e:
        db.rollback()
        print(f"Error deleting user: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500
    

# ------------------ PROFIT REPORTS ROUTE ------------------
@app.route('/admin/reports')
def profit_reports():
    """Admin profit and analytics reports page"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('login'))
    
    from_date = request.args.get('from_date')
    to_date = request.args.get('to_date')
    location_filter = request.args.get('location')
    
    db = get_db_connection()
    cursor = get_dict_cursor(db)
    
    try:
        # Build WHERE clause for date filtering
        date_where = ""
        date_params = []
        
        if from_date and to_date:
            date_where = "WHERE created_at BETWEEN %s AND %s"
            date_params = [from_date, to_date]
        elif from_date:
            date_where = "WHERE created_at >= %s"
            date_params = [from_date]
        elif to_date:
            date_where = "WHERE created_at <= %s"
            date_params = [to_date]
        
        # Get all locations for filter dropdown
        cursor.execute("SELECT DISTINCT location FROM hotel ORDER BY location")
        locations_data = cursor.fetchall()
        locations = [row['location'] for row in locations_data]
        
        # --- OVERALL STATS ---
        where_clause = date_where
        params = date_params.copy()
        
        if location_filter:
            if where_clause:
                where_clause += " AND location = %s"
            else:
                where_clause = "WHERE location = %s"
            params.append(location_filter)
        
        # Total Revenue
        if where_clause:
            cursor.execute(f"""
                SELECT COALESCE(SUM(total_price), 0) as total 
                FROM bookings 
                {where_clause} AND booking_status != 'Cancelled'
            """, params)
        else:
            cursor.execute("""
                SELECT COALESCE(SUM(total_price), 0) as total 
                FROM bookings 
                WHERE booking_status != 'Cancelled'
            """)
        total_revenue_result = cursor.fetchone()
        total_revenue = float(total_revenue_result['total']) if total_revenue_result and total_revenue_result['total'] else 0.0
        
        # Total Bookings
        if where_clause:
            cursor.execute(f"""
                SELECT COUNT(*) as count 
                FROM bookings 
                {where_clause} AND booking_status != 'Cancelled'
            """, params)
        else:
            cursor.execute("""
                SELECT COUNT(*) as count 
                FROM bookings 
                WHERE booking_status != 'Cancelled'
            """)
        total_bookings_result = cursor.fetchone()
        total_bookings = total_bookings_result['count'] if total_bookings_result else 0
        
        # Active Hotels
        cursor.execute("SELECT COUNT(*) as count FROM hotel")
        active_hotels_result = cursor.fetchone()
        active_hotels = active_hotels_result['count'] if active_hotels_result else 0
        
        # Total Customers
        if where_clause:
            cursor.execute(f"""
                SELECT COUNT(DISTINCT user_id) as count 
                FROM bookings
                {where_clause}
            """, params)
        else:
            cursor.execute("""
                SELECT COUNT(DISTINCT user_id) as count 
                FROM bookings
            """)
        total_customers_result = cursor.fetchone()
        total_customers = total_customers_result['count'] if total_customers_result else 0
        
        # --- MONTHLY SALES ---
        if where_clause:
            cursor.execute(f"""
                SELECT 
                    DATE_FORMAT(created_at, '%Y-%m') as month,
                    COUNT(*) as bookings,
                    COALESCE(SUM(total_price), 0) as revenue
                FROM bookings
                {where_clause} AND booking_status != 'Cancelled'
                GROUP BY DATE_FORMAT(created_at, '%Y-%m')
                ORDER BY month DESC
                LIMIT 12
            """, params)
        else:
            cursor.execute("""
                SELECT 
                    DATE_FORMAT(created_at, '%Y-%m') as month,
                    COUNT(*) as bookings,
                    COALESCE(SUM(total_price), 0) as revenue
                FROM bookings
                WHERE booking_status != 'Cancelled'
                GROUP BY DATE_FORMAT(created_at, '%Y-%m')
                ORDER BY month DESC
                LIMIT 12
            """)
        
        monthly_data = cursor.fetchall()
        monthly_sales = []
        
        for i, month in enumerate(monthly_data):
            revenue_val = float(month['revenue']) if month['revenue'] else 0.0
            bookings_val = month['bookings'] if month['bookings'] else 0
            avg_booking = revenue_val / bookings_val if bookings_val > 0 else 0
            
            # Calculate growth
            growth = 0
            if i < len(monthly_data) - 1:
                next_month = monthly_data[i + 1]
                next_revenue = float(next_month['revenue']) if next_month['revenue'] else 0.0
                if next_revenue > 0:
                    growth = ((revenue_val - next_revenue) / next_revenue) * 100
            
            monthly_sales.append({
                'month': month['month'],
                'bookings': bookings_val,
                'revenue': revenue_val,
                'avg_booking': avg_booking,
                'growth': growth
            })
        
        # Chart data for monthly sales
        monthly_sales_chart_data = {
            'labels': [m['month'] for m in reversed(monthly_sales)],
            'revenue': [m['revenue'] for m in reversed(monthly_sales)],
            'bookings': [m['bookings'] for m in reversed(monthly_sales)]
        }
        
        # --- HOTEL PERFORMANCE ---
        if where_clause:
            cursor.execute(f"""
                SELECT 
                    b.location,
                    COUNT(*) as bookings,
                    COALESCE(SUM(b.total_price), 0) as revenue,
                    COALESCE(AVG(b.total_price), 0) as avg_booking
                FROM bookings b
                {where_clause} AND b.booking_status != 'Cancelled'
                GROUP BY b.location
                ORDER BY revenue DESC
            """, params)
        else:
            cursor.execute("""
                SELECT 
                    b.location,
                    COUNT(*) as bookings,
                    COALESCE(SUM(b.total_price), 0) as revenue,
                    COALESCE(AVG(b.total_price), 0) as avg_booking
                FROM bookings b
                WHERE b.booking_status != 'Cancelled'
                GROUP BY b.location
                ORDER BY revenue DESC
            """)
        
        hotel_perf = cursor.fetchall()
        
        # Calculate average revenue across all hotels
        hotel_revenues = [float(h['revenue']) if h['revenue'] else 0.0 for h in hotel_perf]
        avg_revenue = sum(hotel_revenues) / len(hotel_revenues) if hotel_perf else 0
        
        hotel_performance = []
        for hotel in hotel_perf:
            # Get total rooms for this location
            cursor.execute("""
                SELECT COALESCE(SUM(no_of_rooms), 0) as total_rooms
                FROM hotel_rooms
                WHERE location = %s
            """, (hotel['location'],))
            total_rooms_result = cursor.fetchone()
            total_rooms = float(total_rooms_result['total_rooms']) if total_rooms_result and total_rooms_result['total_rooms'] else 0.0
            
            # Calculate occupancy rate (simplified)
            bookings_val = hotel['bookings'] if hotel['bookings'] else 0
            occupancy_rate = (bookings_val / (total_rooms * 30)) * 100 if total_rooms > 0 else 0
            occupancy_rate = min(occupancy_rate, 100)  # Cap at 100%
            
            hotel_performance.append({
                'location': hotel['location'],
                'bookings': bookings_val,
                'revenue': float(hotel['revenue']) if hotel['revenue'] else 0.0,
                'avg_booking': float(hotel['avg_booking']) if hotel['avg_booking'] else 0.0,
                'occupancy_rate': occupancy_rate,
                'avg_revenue': avg_revenue
            })
        
        # Build where clause with table prefix for joined query
        if date_where:
            top_customers_where = date_where.replace('created_at', 'b.created_at')
        else:
            top_customers_where = ""
        
        top_customers_params = date_params.copy()
        
        if location_filter:
            if top_customers_where:
                top_customers_where += " AND b.location = %s"
            else:
                top_customers_where = "WHERE b.location = %s"
            top_customers_params.append(location_filter)
        
        if top_customers_where:
            cursor.execute(f"""
                SELECT 
                    u.id,
                    u.fullname,
                    u.email,
                    COUNT(b.booking_id) as total_bookings,
                    COALESCE(SUM(b.total_price), 0) as total_spent,
                    COALESCE(AVG(b.total_price), 0) as avg_booking,
                    MAX(b.created_at) as last_booking
                FROM users u
                JOIN bookings b ON u.id = b.user_id
                {top_customers_where} AND b.booking_status != 'Cancelled'
                GROUP BY u.id, u.fullname, u.email
                ORDER BY total_spent DESC
                LIMIT 20
            """, top_customers_params)
        else:
            cursor.execute("""
                SELECT 
                    u.id,
                    u.fullname,
                    u.email,
                    COUNT(b.booking_id) as total_bookings,
                    COALESCE(SUM(b.total_price), 0) as total_spent,
                    COALESCE(AVG(b.total_price), 0) as avg_booking,
                    MAX(b.created_at) as last_booking
                FROM users u
                JOIN bookings b ON u.id = b.user_id
                WHERE b.booking_status != 'Cancelled'
                GROUP BY u.id, u.fullname, u.email
                ORDER BY total_spent DESC
                LIMIT 20
            """)
        
        top_customers_data = cursor.fetchall()
        top_customers = []
        for customer in top_customers_data:
            top_customers.append({
                'fullname': customer['fullname'],
                'email': customer['email'],
                'total_bookings': customer['total_bookings'],
                'total_spent': float(customer['total_spent']) if customer['total_spent'] else 0.0,
                'avg_booking': float(customer['avg_booking']) if customer['avg_booking'] else 0.0,
                'last_booking': customer['last_booking']
            })
        
        # --- REVENUE ANALYSIS (NO LOSS) ---
        # Get all hotels with revenue
        if where_clause:
            cursor.execute(f"""
                SELECT 
                    b.location,
                    COUNT(*) as bookings,
                    COALESCE(SUM(b.total_price), 0) as revenue,
                    COALESCE(AVG(b.total_price), 0) as avg_booking
                FROM bookings b
                {where_clause} AND b.booking_status != 'Cancelled'
                GROUP BY b.location
                ORDER BY revenue DESC
            """, params)
        else:
            cursor.execute("""
                SELECT 
                    b.location,
                    COUNT(*) as bookings,
                    COALESCE(SUM(b.total_price), 0) as revenue,
                    COALESCE(AVG(b.total_price), 0) as avg_booking
                FROM bookings b
                WHERE b.booking_status != 'Cancelled'
                GROUP BY b.location
                ORDER BY revenue DESC
            """)
        
        revenue_data = cursor.fetchall()
        
        revenue_analysis = []
        total_hotel_revenue = 0
        
        for hotel in revenue_data:
            revenue = float(hotel['revenue']) if hotel['revenue'] else 0.0
            total_hotel_revenue += revenue
            
            revenue_analysis.append({
                'location': hotel['location'],
                'revenue': revenue,
                'bookings': hotel['bookings'],
                'avg_booking': float(hotel['avg_booking']) if hotel['avg_booking'] else 0.0
            })
        
        # Calculate average hotel revenue
        avg_hotel_revenue = total_hotel_revenue / len(revenue_analysis) if revenue_analysis else 0
        
        # Count high revenue hotels (above average)
        high_revenue_hotels = sum(1 for h in revenue_analysis if h['revenue'] >= avg_hotel_revenue)
        
    except Exception as e:
        print(f"Error generating reports: {e}")
        traceback.print_exc()
        
        # Set default values
        locations = []
        total_revenue = 0
        total_bookings = 0
        active_hotels = 0
        total_customers = 0
        monthly_sales = []
        monthly_sales_chart_data = {'labels': [], 'revenue': [], 'bookings': []}
        hotel_performance = []
        top_customers = []
        revenue_analysis = []
        avg_hotel_revenue = 0
        high_revenue_hotels = 0
    
    finally:
        cursor.close()
        db.close()
    
    return render_template('admin/profit.html',
                          locations=locations,
                          total_revenue=total_revenue,
                          total_bookings=total_bookings,
                          active_hotels=active_hotels,
                          total_customers=total_customers,
                          monthly_sales=monthly_sales,
                          monthly_sales_chart_data=monthly_sales_chart_data,
                          hotel_performance=hotel_performance,
                          top_customers=top_customers,
                          revenue_analysis=revenue_analysis,
                          avg_hotel_revenue=avg_hotel_revenue,
                          high_revenue_hotels=high_revenue_hotels)

# ------------------ Booking Management Routes ------------------
@app.route('/admin/cancel_booking/<int:booking_id>', methods=['POST'])
def admin_cancel_booking(booking_id):
    """Admin cancel any booking"""
    # DIAGNOSTIC LOGGING
    print(f"\n{'='*60}")
    print(f"ADMIN CANCEL REQUEST - Booking ID: {booking_id}")
    print(f"{'='*60}")
    
    # Check if admin is logged in
    if 'loggedin' not in session:
        print(f"Not logged in")
        return jsonify({'success': False, 'message': 'Not logged in'}), 401
    
    if session.get('role') != 'admin':
        print(f"Not admin - Role: {session.get('role')}")
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    print(f"Admin logged in: {session.get('username')}")
    
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        print(f"Database connected")
        
        # Get booking details with user info for email
        print(f"Fetching booking {booking_id}...")
        cursor.execute("""
            SELECT b.*, u.fullname, u.email
            FROM bookings b
            JOIN users u ON b.user_id = u.id
            WHERE b.booking_id = %s
        """, (booking_id,))
        
        booking = cursor.fetchone()
        
        if not booking:
            print(f"Booking not found")
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Booking not found'}), 404
        
        print(f"Booking found:")
        print(f"   - Current Status: {booking['booking_status']}")
        print(f"   - User: {booking['fullname']} (ID: {booking['user_id']})")
        print(f"   - Room ID: {booking['room_id']}")
        print(f"   - Room Type: {booking['room_type']}")
        print(f"   - Location: {booking['location']}")
        print(f"   - Total Price: GBP{booking['total_price']}")
        
        # Check if already cancelled
        if booking['booking_status'] == 'Cancelled':
            print(f"Already cancelled")
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Booking already cancelled'}), 400
        
        # Calculate cancellation charges
        print(f"Calculating cancellation charges...")
        cancellation_info = calculate_cancellation_charges(
            booking['checkin_date'],
            float(booking['total_price'])
        )
        print(f"   - Days before check-in: {cancellation_info['days_before_checkin']}")
        print(f"   - Charge percent: {cancellation_info['charge_percent']}%")
        print(f"   - Refund amount: GBP{cancellation_info['refund_amount']}")
        
        try:
            room_id = booking['room_id']
            print(f"Starting cancellation transaction...")
            
            # Step 1: Update booking status
            print(f"   Step 1: Updating booking status...")
            cursor.execute("""
                UPDATE bookings 
                SET booking_status = 'Cancelled',
                    cancellation_charge_percent = %s,
                    cancellation_charge = %s,
                    refund_amount = %s
                WHERE booking_id = %s
            """, (
                cancellation_info['charge_percent'],
                cancellation_info['cancellation_charge'],
                cancellation_info['refund_amount'],
                booking_id
            ))
            booking_rows = cursor.rowcount
            print(f"      Booking updated - {booking_rows} rows affected")
            
            if booking_rows == 0:
                print(f"      WARNING: No rows updated for booking!")
                cursor.close()
                db.close()
                return jsonify({'success': False, 'message': 'Failed to update booking'}), 500
            
            # Step 2: Increase room count by 1 (return room to inventory)
            if room_id:
                print(f"   Step 2: Restoring room inventory (room_id: {room_id})...")
                cursor.execute("""
                    UPDATE hotel_rooms 
                    SET no_of_rooms = no_of_rooms + 1 
                    WHERE roomid = %s
                """, (room_id,))
                room_rows = cursor.rowcount
                print(f"      Room inventory updated - {room_rows} rows affected")
            else:
                print(f"   No room_id - skipping room inventory update")
            
            # Step 3: Commit transaction
            print(f"   Step 3: Committing transaction...")
            db.commit()
            print(f"      Transaction committed!")
            
            # Step 4: Verify the update
            cursor.execute("SELECT booking_status FROM bookings WHERE booking_id = %s", (booking_id,))
            verify = cursor.fetchone()
            if verify:
                print(f"VERIFIED: Status is now '{verify['booking_status']}'")
                if verify['booking_status'] != 'Cancelled':
                    print(f"   WARNING: Status verification failed!")
            
            # Prepare user data for email
            user_data = {
                'fullname': booking['fullname'],
                'email': booking['email']
            }
            
            # Add admin note to cancellation info
            cancellation_info['admin_note'] = "This booking was cancelled by the hotel administrator."
            
            # Send cancellation email
            print(f"Sending cancellation email to {user_data['email']}...")
            try:
                send_cancellation_email(user_data, booking, booking_id, cancellation_info)
                print(f"   Email sent successfully")
            except Exception as email_error:
                print(f"   Email failed: {email_error}")
                # Continue even if email fails
            
            cursor.close()
            db.close()
            
            print(f"{'='*60}")
            print(f"CANCELLATION SUCCESSFUL")
            print(f"{'='*60}\n")
            
            return jsonify({
                'success': True,
                'message': f"Booking cancelled successfully. {cancellation_info['policy_message']}",
                'cancellation_info': {
                    'refund_amount': cancellation_info['refund_amount'],
                    'refund_percent': cancellation_info['refund_percent'],
                    'charge_percent': cancellation_info['charge_percent'],
                    'policy_message': cancellation_info['policy_message']
                }
            })
            
        except Exception as e:
            db.rollback()
            cursor.close()
            db.close()
            print(f"Transaction error: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({'success': False, 'message': 'Cancellation failed'}), 500
        
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500



@app.route('/admin/booking_details/<int:booking_id>')
def admin_booking_details(booking_id):
    """Admin view booking details page"""
    if 'loggedin' not in session or session.get('role') != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('login'))
    
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Get booking with user details
        cursor.execute("""
            SELECT b.*, u.fullname as guest_name, u.email as guest_email, 
                   u.username as guest_username
            FROM bookings b
            JOIN users u ON b.user_id = u.id
            WHERE b.booking_id = %s
        """, (booking_id,))
        
        booking = cursor.fetchone()
        
        cursor.close()
        db.close()
        
        if not booking:
            flash('Booking not found', 'error')
            return redirect(url_for('admin_dashboard'))
        
        return render_template('admin/booking_details.html', booking=booking)
        
    except Exception as e:
        print(f"Error fetching booking details: {e}")
        flash('Error loading booking details', 'error')
        return redirect(url_for('admin_dashboard'))

# ------------------ User Booking Routes ------------------
@app.route('/cancel_booking/<int:booking_id>', methods=['POST'])
def cancel_booking(booking_id):
    """User cancel their own booking"""
    # DIAGNOSTIC LOGGING
    print(f"\n{'='*60}")
    print(f"USER CANCEL REQUEST - Booking ID: {booking_id}")
    print(f"{'='*60}")
    
    if 'loggedin' not in session:
        print(f"User not logged in")
        return jsonify({'success': False, 'message': 'Please login first'}), 401
    
    user_id = session['id']
    print(f"User logged in: {session.get('username')} (ID: {user_id})")
    
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        print(f"Database connected")
        
        # Get full booking details including user info for email
        print(f"Fetching booking {booking_id}...")
        cursor.execute("""
            SELECT b.*, u.fullname, u.email
            FROM bookings b
            JOIN users u ON b.user_id = u.id
            WHERE b.booking_id = %s
        """, (booking_id,))
        
        booking = cursor.fetchone()
        
        if not booking:
            print(f"Booking not found")
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Booking not found'}), 404
        
        print(f"Booking found:")
        print(f"   - Current Status: {booking['booking_status']}")
        print(f"   - Owner: {booking['fullname']} (ID: {booking['user_id']})")
        print(f"   - Room ID: {booking['room_id']}")
        print(f"   - Room Type: {booking['room_type']}")
        print(f"   - Location: {booking['location']}")
        print(f"   - Total Price: GBP{booking['total_price']}")
        
        # Verify ownership
        if booking['user_id'] != user_id:
            print(f"UNAUTHORIZED: User {user_id} trying to cancel booking owned by {booking['user_id']}")
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Unauthorized'}), 403
        
        # Check if already cancelled
        if booking['booking_status'] == 'Cancelled':
            print(f"Already cancelled")
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Booking already cancelled'}), 400
        
        # Calculate cancellation charges
        print(f"Calculating cancellation charges...")
        cancellation_info = calculate_cancellation_charges(
            booking['checkin_date'],
            float(booking['total_price'])
        )
        print(f"   - Days before check-in: {cancellation_info['days_before_checkin']}")
        print(f"   - Charge percent: {cancellation_info['charge_percent']}%")
        print(f"   - Refund amount: GBP{cancellation_info['refund_amount']}")
        
        try:
            room_id = booking['room_id']
            print(f"Starting cancellation transaction...")
            
            # Step 1: Update booking status
            print(f"   Step 1: Updating booking status...")
            cursor.execute("""
                UPDATE bookings 
                SET booking_status = 'Cancelled',
                    cancellation_charge_percent = %s,
                    cancellation_charge = %s,
                    refund_amount = %s
                WHERE booking_id = %s
            """, (
                cancellation_info['charge_percent'],
                cancellation_info['cancellation_charge'],
                cancellation_info['refund_amount'],
                booking_id
            ))
            booking_rows = cursor.rowcount
            print(f"      Booking updated - {booking_rows} rows affected")
            
            if booking_rows == 0:
                print(f"      WARNING: No rows updated for booking!")
                cursor.close()
                db.close()
                return jsonify({'success': False, 'message': 'Failed to update booking'}), 500
            
            # Step 2: Increase room count by 1 (return room to inventory)
            if room_id:
                print(f"   Step 2: Restoring room inventory (room_id: {room_id})...")
                cursor.execute("""
                    UPDATE hotel_rooms 
                    SET no_of_rooms = no_of_rooms + 1 
                    WHERE roomid = %s
                """, (room_id,))
                room_rows = cursor.rowcount
                print(f"      Room inventory updated - {room_rows} rows affected")
            else:
                print(f"   No room_id - skipping room inventory update")
            
            # Step 3: Commit transaction
            print(f"   Step 3: Committing transaction...")
            db.commit()
            print(f"      Transaction committed!")
            
            # Step 4: Verify the update
            cursor.execute("SELECT booking_status FROM bookings WHERE booking_id = %s", (booking_id,))
            verify = cursor.fetchone()
            if verify:
                print(f"VERIFIED: Status is now '{verify['booking_status']}'")
                if verify['booking_status'] != 'Cancelled':
                    print(f"   WARNING: Status verification failed!")
            
            # Prepare user data for email
            user_data = {
                'fullname': booking['fullname'],
                'email': booking['email']
            }
            
            # Send cancellation email with refund info
            print(f"Sending cancellation email to {user_data['email']}...")
            try:
                send_cancellation_email(user_data, booking, booking_id, cancellation_info)
                print(f"   Email sent successfully")
            except Exception as email_error:
                print(f"   Email failed: {email_error}")
                # Continue even if email fails - cancellation is still successful
            
            cursor.close()
            db.close()
            
            print(f"{'='*60}")
            print(f"CANCELLATION SUCCESSFUL")
            print(f"{'='*60}\n")
            
            return jsonify({
                'success': True,
                'message': f"Booking cancelled successfully. {cancellation_info['policy_message']}",
                'cancellation_info': {
                    'refund_amount': cancellation_info['refund_amount'],
                    'refund_percent': cancellation_info['refund_percent'],
                    'charge_percent': cancellation_info['charge_percent'],
                    'policy_message': cancellation_info['policy_message']
                }
            })
            
        except Exception as e:
            db.rollback()
            cursor.close()
            db.close()
            print(f"Transaction error: {e}")
            import traceback
            traceback.print_exc()
            return jsonify({'success': False, 'message': 'Cancellation failed'}), 500
        
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

# ------------------ Booking Routes ------------------

@app.route('/booking/<int:room_id>')
def booking_confirm(room_id):
    """Booking confirmation page - requires login"""
    if 'loggedin' not in session:
        flash('Please login to book a room.', 'error')
        return redirect(url_for('login'))
    
    return render_template('booking_confirm.html', room_id=room_id)

@app.route('/payment/<int:room_id>')
def payment_page(room_id):
    """Payment page - requires login"""
    if 'loggedin' not in session:
        flash('Please login to continue.', 'error')
        return redirect(url_for('login'))
    
    return render_template('payment.html', room_id=room_id)

@app.route('/api/room/<int:room_id>')
def get_room_details(room_id):
    """API endpoint to get details for a specific room"""
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("""
            SELECT roomid, location, room_type, room_image, description, 
                   occupancy, normal_price, peak_price, no_of_rooms, status
            FROM hotel_rooms 
            WHERE roomid = %s
        """, (room_id,))
        
        room = cursor.fetchone()
        
        cursor.close()
        db.close()
        
        if room:
            return jsonify(room)
        else:
            return jsonify({'error': 'Room not found'}), 404
            
    except Exception as e:
        print(f"Error fetching room details: {e}")
        return jsonify({'error': 'Server error'}), 500

# ------------------ Confirm Booking Route ------------------
@app.route('/confirm_booking', methods=['POST'])
def confirm_booking():
    """Process and confirm the booking after payment"""
    if 'loggedin' not in session:
        return jsonify({'success': False, 'message': 'Please login first'}), 401
    
    # ADD THIS DEBUG LINE
    print(f"DEBUG - Received booking data: {request.get_json()}")
    
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['room_id', 'room_type', 'location', 'checkin_date', 
                          'checkout_date', 'adults', 'total']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({
                    'success': False, 
                    'message': f'Missing required field: {field}'
                }), 400
        
        # Validate booking constraints
        checkin_date = datetime.strptime(data['checkin_date'], '%Y-%m-%d').date()
        checkout_date = datetime.strptime(data['checkout_date'], '%Y-%m-%d').date()
        today = datetime.now().date()
        
        # Get constraints from database
        max_booking_days = get_booking_constraint('max_booking_days')
        max_advance_days = get_booking_constraint('max_advance_days')
        
        # Calculate days
        booking_duration = (checkout_date - checkin_date).days
        days_in_advance = (checkin_date - today).days
        
        # Validate constraints
        if booking_duration <= 0:
            return jsonify({
                'success': False, 
                'message': 'Check-out date must be after check-in date'
            }), 400
        
        if booking_duration > max_booking_days:
            return jsonify({
                'success': False, 
                'message': f'Booking exceeds maximum allowed duration of {max_booking_days} days. Your booking is for {booking_duration} days.'
            }), 400
        
        if days_in_advance > max_advance_days:
            return jsonify({
                'success': False, 
                'message': f'Booking too far in advance. Maximum is {max_advance_days} days. You are trying to book {days_in_advance} days in advance.'
            }), 400
        
        if days_in_advance < 0:
            return jsonify({
                'success': False, 
                'message': 'Cannot book for past dates'
            }), 400
        
        # Get user ID from session
        user_id = session['id']
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Check if room exists and is available
        cursor.execute("""
            SELECT roomid, no_of_rooms, location, room_type, normal_price 
            FROM hotel_rooms 
            WHERE roomid = %s AND status = 'Available'
        """, (data['room_id'],))
        
        room = cursor.fetchone()
        
        if not room:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Room not found'}), 404
        
        if room['no_of_rooms'] <= 0:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Room no longer available'}), 400
        
        # Get user details for email
        cursor.execute("SELECT fullname, email FROM users WHERE id=%s", (user_id,))
        user = cursor.fetchone()
        
        if not user:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'User not found'}), 404
        
        # Check for overlapping bookings
        cursor.execute("""
            SELECT COUNT(*) as count FROM bookings 
            WHERE room_id = %s 
            AND booking_status != 'Cancelled'
            AND (
                (checkin_date <= %s AND checkout_date > %s) OR
                (checkin_date < %s AND checkout_date >= %s) OR
                (checkin_date >= %s AND checkout_date <= %s)
            )
        """, (
            data['room_id'],
            checkout_date, checkin_date,
            checkout_date, checkin_date,
            checkin_date, checkout_date
        ))
        
        overlap_count = cursor.fetchone()['count']
        if overlap_count > 0:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Room is already booked for the selected dates'}), 400
        
        # Calculate total price if not provided correctly
        if 'total' not in data or not data['total'] or float(data['total']) <= 0:
            nights = booking_duration
            base_price = float(room['normal_price']) * nights
            # Add any additional charges
            extra_guest_fee = data.get('extra_guest_fee', 0)
            service_fee = data.get('service_fee', 0)
            vat = data.get('vat', 0)
            discount_amount = data.get('discount_amount', 0)
            
            total_price = base_price + float(extra_guest_fee) + float(service_fee) + float(vat) - float(discount_amount)
            data['total'] = round(total_price, 2)
            data['base_price'] = base_price
        else:
            # Ensure total is a float
            data['total'] = float(data['total'])
            if 'base_price' not in data:
                data['base_price'] = data['total']  # Set base price equal to total if not provided
        
        # Make sure room_id is an integer
        data['room_id'] = int(data['room_id'])
        
        # Add nights to data for email
        data['nights'] = booking_duration
        
        # Start transaction
        try:
            # Try the first INSERT with all fields
            try:
                cursor.execute("""
                    INSERT INTO bookings (
                        user_id, room_id, room_type, location,
                        checkin_date, checkout_date, nights,
                        adults,
                        base_price, extra_guest_fee, service_fee, 
                        discount_percent, discount_amount, vat, total_price,
                        booking_status, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """, (
                    user_id,
                    data['room_id'],  # ← THIS MUST BE INCLUDED
                    data['room_type'],
                    data['location'],
                    data['checkin_date'],
                    data['checkout_date'],
                    booking_duration,
                    data['adults'],
                    data.get('base_price', data['total']),
                    data.get('extra_guest_fee', 0),
                    data.get('service_fee', 0),
                    data.get('discount_percent', 0),
                    data.get('discount_amount', 0),
                    data.get('vat', 0),
                    data['total'],
                    'Confirmed'
                ))
            except mysql.connector.Error as e:
                # If columns don't exist, try simpler insert
                print(f"Error with first insert: {e}, trying simplified insert")
                cursor.execute("""
                    INSERT INTO bookings (
                        user_id, room_id, room_type, location,
                        checkin_date, checkout_date, nights,
                        adults,
                        base_price, total_price,
                        booking_status, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """, (
                    user_id,
                    data['room_id'],  # ← THIS MUST BE INCLUDED
                    data['room_type'],
                    data['location'],
                    data['checkin_date'],
                    data['checkout_date'],
                    booking_duration,
                    data['adults'],
                    data.get('base_price', data['total']),
                    data['total'],
                    'Confirmed'
                ))
            
            booking_id = cursor.lastrowid
            
            # Decrease room count by 1
            cursor.execute("""
                UPDATE hotel_rooms 
                SET no_of_rooms = no_of_rooms - 1 
                WHERE roomid = %s
            """, (data['room_id'],))
            
            # Commit transaction
            db.commit()
            
            print(f"Booking created: ID={booking_id}, RoomID={data['room_id']}, UserID={user_id}")
            
            # Send confirmation email
            try:
                send_booking_confirmation_email(user, data, booking_id)
                print(f"Email sent to {user['email']}")
            except Exception as email_error:
                print(f"Email error: {email_error}")
                # Continue even if email fails
            
            cursor.close()
            db.close()
            
            return jsonify({
                'success': True,
                'message': 'Booking confirmed successfully',
                'booking_id': booking_id,
                'constraints_info': {
                    'max_booking_days': max_booking_days,
                    'max_advance_days': max_advance_days,
                    'your_booking_duration': booking_duration,
                    'your_days_in_advance': days_in_advance
                }
            })
            
        except Exception as e:
            db.rollback()
            cursor.close()
            db.close()
            print(f"Booking transaction error: {e}")
            traceback.print_exc()
            return jsonify({'success': False, 'message': f'Booking failed: {str(e)}'}), 500
        
    except Exception as e:
        print(f"Confirm booking error: {e}")
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500
    


@app.route('/booking/receipt/<int:booking_id>')
def booking_receipt(booking_id):
    """Booking receipt page - requires login"""
    if 'loggedin' not in session:
        flash('Please login to view receipt.', 'error')
        return redirect(url_for('login'))
    
    return render_template('receipt.html', booking_id=booking_id)

@app.route('/api/booking/<int:booking_id>')
def get_booking_details(booking_id):
    """API endpoint to get booking details for receipt"""
    if 'loggedin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        user_id = session['id']
        
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Get booking with user details
        cursor.execute("""
            SELECT b.*, u.fullname as guest_name, u.email as guest_email
            FROM bookings b
            JOIN users u ON b.user_id = u.id
            WHERE b.booking_id = %s AND b.user_id = %s
        """, (booking_id, user_id))
        
        booking = cursor.fetchone()
        
        cursor.close()
        db.close()
        
        if booking:
            return jsonify(booking)
        else:
            return jsonify({'error': 'Booking not found'}), 404
            
    except Exception as e:
        print(f"Error fetching booking: {e}")
        return jsonify({'error': 'Server error'}), 500

# ------------------ Other Routes ------------------

@app.route('/logout')
def logout():
    """Logout route"""
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('home'))

@app.route('/rooms')
def rooms():
    """Rooms page route"""
    return "<h1>Rooms Page - Coming Soon</h1><p><a href='/'>← Back to Home</a></p>"

# ------------------ Helper Functions ------------------

def send_booking_confirmation_email(user, booking_data, booking_id):
    """Send booking confirmation email to user"""
    try:
        # FIXED: Removed emoji from subject line
        msg = Message(
            subject="Booking Confirmed - World Hotel",
            recipients=[user['email']],
            sender=app.config['MAIL_USERNAME']
        )
        
        # Format dates
        checkin = datetime.strptime(booking_data['checkin_date'], '%Y-%m-%d').strftime('%B %d, %Y')
        checkout = datetime.strptime(booking_data['checkout_date'], '%Y-%m-%d').strftime('%B %d, %Y')
        
        msg.html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f4f4f4;
            margin: 0;
            padding: 0;
        }}
        .container {{
            max-width: 650px;
            margin: 20px auto;
            background: #ffffff;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 0 30px rgba(0,0,0,0.1);
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0 0 10px 0;
            font-size: 32px;
        }}
        .success-badge {{
            background: #28a745;
            color: white;
            padding: 10px 25px;
            border-radius: 25px;
            display: inline-block;
            margin-top: 15px;
            font-weight: 600;
        }}
        .content {{
            padding: 40px;
        }}
        .booking-id {{
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 15px 20px;
            margin: 25px 0;
            border-radius: 5px;
        }}
        .booking-id strong {{
            color: #667eea;
            font-size: 18px;
        }}
        .details-section {{
            margin: 30px 0;
        }}
        .detail-row {{
            display: flex;
            justify-content: space-between;
            padding: 12px 0;
            border-bottom: 1px solid #e9ecef;
        }}
        .detail-row:last-child {{
            border-bottom: none;
        }}
        .detail-label {{
            color: #6c757d;
            font-weight: 500;
        }}
        .detail-value {{
            color: #2c2e2f;
            font-weight: 600;
        }}
        .total-row {{
            background: #f8f9fa;
            padding: 15px;
            margin-top: 15px;
            border-radius: 8px;
            display: flex;
            justify-content: space-between;
            font-size: 20px;
            font-weight: 700;
        }}
        .footer {{
            background: #f8f9fa;
            padding: 30px;
            text-align: center;
            color: #666;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div style="font-size: 70px; margin-bottom: 15px;">🏨</div>
            <h1>Booking Confirmed!</h1>
            <div class="success-badge">Payment Successful</div>
        </div>
        
        <div class="content">
            <p style="font-size: 20px; margin-bottom: 20px; color: #333;">Dear {user['fullname']},</p>
            
            <p style="font-size: 16px; color: #495057; line-height: 1.8;">
                Great news! Your booking has been confirmed and your payment has been processed successfully. 
                We're excited to welcome you to our hotel!
            </p>
            
            <div class="booking-id">
                <strong>Booking ID:</strong> #{booking_id:06d}
            </div>
            
            <div class="details-section">
                <div style="font-size: 18px; font-weight: 700; color: #2c2e2f; margin-bottom: 15px; border-bottom: 2px solid #667eea; padding-bottom: 10px;">Booking Details</div>
                
                <div class="detail-row">
                    <span class="detail-label">Room Type</span>
                    <span class="detail-value">{booking_data['room_type']} Room</span>
                </div>
                
                <div class="detail-row">
                    <span class="detail-label">Location</span>
                    <span class="detail-value">{booking_data['location']}</span>
                </div>
                
                <div class="detail-row">
                    <span class="detail-label">Check-in Date</span>
                    <span class="detail-value">{checkin}</span>
                </div>
                
                <div class="detail-row">
                    <span class="detail-label">Check-out Date</span>
                    <span class="detail-value">{checkout}</span>
                </div>
                
                <div class="detail-row">
                    <span class="detail-label">Number of Nights</span>
                    <span class="detail-value">{booking_data['nights']} Night{'s' if booking_data['nights'] > 1 else ''}</span>
                </div>
                
                <div class="detail-row">
                    <span class="detail-label">Guests</span>
                    <span class="detail-value">{booking_data['adults']} Adult{'s' if booking_data['adults'] > 1 else ''}</span>
                </div>
            </div>
            
            <div class="total-row">
                <span style="color: #667eea;">Total Paid</span>
                <span style="color: #28a745;">£{booking_data['total']:.2f}</span>
            </div>
        </div>
        
        <div class="footer">
            <p><strong>World Hotel</strong></p>
            <p>Your comfort is our priority</p>
            <p style="margin-top: 20px;">
                Email: <a href="mailto:info@worldhotel.com" style="color: #667eea; text-decoration: none;">info@worldhotel.com</a><br>
                Phone: +44 20 7946 0958
            </p>
            <p style="margin-top: 20px; font-size: 12px; color: #999;">
                This is an automated confirmation email. Please do not reply directly to this message.
            </p>
        </div>
    </div>
</body>
</html>
        """
        
        mail.send(msg)
        print(f"Booking confirmation email sent to {user['email']}")
        
    except Exception as e:
        print(f"Error sending booking confirmation email: {e}")
        raise

def calculate_cancellation_charges(checkin_date, total_price):
    """
    Calculate cancellation charges based on days before check-in
    """
    today = datetime.now().date()
    
    # Convert checkin_date to date object if it's not already
    if isinstance(checkin_date, date):
        checkin = checkin_date
    elif isinstance(checkin_date, datetime):
        checkin = checkin_date.date()
    else:
        try:
            checkin = datetime.strptime(str(checkin_date), '%Y-%m-%d').date()
        except:
            checkin = datetime.strptime(str(checkin_date).split()[0], '%Y-%m-%d').date()
    
    days_before_checkin = (checkin - today).days
    
    print(f"Days before check-in: {days_before_checkin}")
    
    if days_before_checkin >= 60:
        # No cancellation charge
        charge_percent = 0
        refund_percent = 100
        cancellation_charge = 0.00
        refund_amount = total_price
        policy_message = "Free cancellation - Full refund"
    elif days_before_checkin >= 30:
        # 50% cancellation charge
        charge_percent = 50
        refund_percent = 50
        cancellation_charge = total_price * 0.50
        refund_amount = total_price * 0.50
        policy_message = "50% cancellation charge applies"
    else:
        # 100% cancellation charge (no refund)
        charge_percent = 100
        refund_percent = 0
        cancellation_charge = total_price
        refund_amount = 0.00
        policy_message = "100% cancellation charge - No refund"
    
    return {
        'days_before_checkin': days_before_checkin,
        'charge_percent': charge_percent,
        'refund_percent': refund_percent,
        'cancellation_charge': round(cancellation_charge, 2),
        'refund_amount': round(refund_amount, 2),
        'policy_message': policy_message
    }

def send_cancellation_email(user, booking_data, booking_id, cancellation_info):
    """Send booking cancellation email to user with refund details"""
    try:
        # FIXED: Removed emoji from subject line
        msg = Message(
            subject="Booking Cancelled - World Hotel",
            recipients=[user['email']],
            sender=app.config['MAIL_USERNAME']
        )
        
        # Format dates
        if isinstance(booking_data['checkin_date'], (date, datetime)):
            checkin = booking_data['checkin_date'].strftime('%B %d, %Y')
            checkout = booking_data['checkout_date'].strftime('%B %d, %Y')
        else:
            checkin = datetime.strptime(str(booking_data['checkin_date']), '%Y-%m-%d').strftime('%B %d, %Y')
            checkout = datetime.strptime(str(booking_data['checkout_date']), '%Y-%m-%d').strftime('%B %d, %Y')
        
        # Determine refund color
        if cancellation_info['refund_percent'] == 100:
            refund_color = '#28a745'  # Green
        elif cancellation_info['refund_percent'] == 50:
            refund_color = '#ffc107'  # Yellow
        else:
            refund_color = '#dc3545'  # Red
        
        msg.html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background-color: #f4f4f4;
            margin: 0;
            padding: 0;
        }}
        .container {{
            max-width: 650px;
            margin: 20px auto;
            background: #ffffff;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 0 30px rgba(0,0,0,0.1);
        }}
        .header {{
            background: linear-gradient(135deg, #dc3545 0%, #c82333 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0 0 10px 0;
            font-size: 32px;
        }}
        .cancelled-badge {{
            background: #fff;
            color: #dc3545;
            padding: 10px 25px;
            border-radius: 25px;
            display: inline-block;
            margin-top: 15px;
            font-weight: 600;
        }}
        .content {{
            padding: 40px;
        }}
        .booking-id {{
            background: #f8f9fa;
            border-left: 4px solid #dc3545;
            padding: 15px 20px;
            margin: 25px 0;
            border-radius: 5px;
        }}
        .refund-box {{
            background: {refund_color};
            color: white;
            padding: 25px;
            border-radius: 10px;
            margin: 25px 0;
            text-align: center;
        }}
        .refund-box h3 {{
            margin: 0 0 15px 0;
            font-size: 24px;
        }}
        .refund-amount {{
            font-size: 48px;
            font-weight: 700;
            margin: 10px 0;
        }}
        .refund-details {{
            background: rgba(255, 255, 255, 0.2);
            padding: 15px;
            border-radius: 8px;
            margin-top: 15px;
        }}
        .details-section {{
            margin: 30px 0;
        }}
        .detail-row {{
            display: flex;
            justify-content: space-between;
            padding: 12px 0;
            border-bottom: 1px solid #e9ecef;
        }}
        .detail-row:last-child {{
            border-bottom: none;
        }}
        .footer {{
            background: #f8f9fa;
            padding: 30px;
            text-align: center;
            color: #666;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div style="font-size: 70px; margin-bottom: 15px;">❌</div>
            <h1>Booking Cancelled</h1>
            <div class="cancelled-badge">Cancellation Confirmed</div>
        </div>
        
        <div class="content">
            <p style="font-size: 20px; margin-bottom: 20px; color: #333;">Dear {user['fullname']},</p>
            
            <p style="font-size: 16px; color: #495057; line-height: 1.8;">
                Your booking has been cancelled as requested. Below are the details of your cancellation and refund information.
            </p>
            
            <div class="booking-id">
                <strong>Cancelled Booking ID:</strong> #{booking_id:06d}
            </div>
            
            <div class="refund-box">
                <h3>Refund Information</h3>
                <div class="refund-amount">£{cancellation_info['refund_amount']:.2f}</div>
                <p style="margin: 10px 0; font-size: 18px;">{cancellation_info['policy_message']}</p>
                <div class="refund-details">
                    <p style="margin: 5px 0;"><strong>Cancelled:</strong> {cancellation_info['days_before_checkin']} days before check-in</p>
                    <p style="margin: 5px 0;"><strong>Original Amount:</strong> £{booking_data['total_price']:.2f}</p>
                    <p style="margin: 5px 0;"><strong>Cancellation Charge ({cancellation_info['charge_percent']}%):</strong> £{cancellation_info['cancellation_charge']:.2f}</p>
                    <p style="margin: 5px 0;"><strong>Refund ({cancellation_info['refund_percent']}%):</strong> £{cancellation_info['refund_amount']:.2f}</p>
                </div>
            </div>
            
            <div class="details-section">
                <div style="font-size: 18px; font-weight: 700; color: #2c2e2f; margin-bottom: 15px; border-bottom: 2px solid #dc3545; padding-bottom: 10px;">Cancelled Booking Details</div>
                
                <div class="detail-row">
                    <span style="color: #6c757d; font-weight: 500;">Room Type</span>
                    <span style="color: #2c2e2f; font-weight: 600;">{booking_data['room_type']} Room</span>
                </div>
                
                <div class="detail-row">
                    <span style="color: #6c757d; font-weight: 500;">Location</span>
                    <span style="color: #2c2e2f; font-weight: 600;">{booking_data['location']}</span>
                </div>
                
                <div class="detail-row">
                    <span style="color: #6c757d; font-weight: 500;">Check-in Date</span>
                    <span style="color: #2c2e2f; font-weight: 600;">{checkin}</span>
                </div>
                
                <div class="detail-row">
                    <span style="color: #6c757d; font-weight: 500;">Check-out Date</span>
                    <span style="color: #2c2e2f; font-weight: 600;">{checkout}</span>
                </div>
            </div>
        </div>
        
        <div class="footer">
            <p><strong>World Hotel</strong></p>
            <p>Your comfort is our priority</p>
            <p style="margin-top: 20px;">
                Email: <a href="mailto:info@worldhotel.com" style="color: #667eea; text-decoration: none;">info@worldhotel.com</a><br>
                Phone: +44 20 7946 0958
            </p>
            <p style="margin-top: 20px; font-size: 12px; color: #999;">
                This is an automated cancellation confirmation email. Please do not reply directly to this message.
            </p>
        </div>
    </div>
</body>
</html>
        """
        
        mail.send(msg)
        print(f"Cancellation email sent to {user['email']}")
        
    except Exception as e:
        print(f"Error sending cancellation email: {e}")
        raise

# ------------------ Debug Route ------------------
@app.route('/debug/hotels')
def debug_hotels():
    """Debug route to check hotel data"""
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        # Check hotel table
        cursor.execute("SELECT * FROM hotel")
        hotels = cursor.fetchall()
        
        # Check hotel_rooms table
        cursor.execute("SELECT DISTINCT location FROM hotel_rooms")
        room_locations_data = cursor.fetchall()
        room_locations = [loc['location'] for loc in room_locations_data]
        
        # Check hotel_rooms data
        cursor.execute("SELECT location, COUNT(*) as room_count FROM hotel_rooms GROUP BY location")
        room_counts = cursor.fetchall()
        
        cursor.close()
        db.close()
        
        return jsonify({
            'hotel_table': hotels,
            'hotel_count': len(hotels),
            'room_locations': room_locations,
            'room_location_count': len(room_locations),
            'room_counts': room_counts
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
#currency change
@app.route('/admin/currency-management')
@admin_required
def currency_management():
    """Display the currency management page"""
    return render_template('admin/change_currency.html')

# ===== API: GET ALL CURRENCIES =====
@app.route('/api/currencies')
def get_currencies():
    """API endpoint to get all 7 active currencies"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT currency_code, currency_name, currency_symbol, 
                   flag_emoji, exchange_rate, is_base_currency,
                   last_updated
            FROM currencies
            WHERE is_active = 1
            ORDER BY is_base_currency DESC, 
                     CASE currency_code 
                         WHEN 'GBP' THEN 1
                         WHEN 'USD' THEN 2
                         WHEN 'EUR' THEN 3
                         WHEN 'AUD' THEN 4
                         WHEN 'INR' THEN 5
                         WHEN 'CNY' THEN 6
                         WHEN 'CAD' THEN 7
                     END
        """)
        
        rows = cursor.fetchall()
        currencies = []
        for row in rows:
            currencies.append({
                'code': row[0],
                'name': row[1],
                'symbol': row[2],
                'flag': row[3],
                'rate': float(row[4]),
                'is_base': row[5],
                'last_updated': row[6]
            })
        
        cursor.close()
        conn.close()
        return jsonify(currencies)
        
    except Exception as e:
        print(f"Error getting currencies: {e}")
        # Return default currencies as fallback
        return jsonify([
            {'code': 'GBP', 'symbol': '£', 'name': 'British Pound', 'flag': '🇬🇧', 'rate': 1.0000, 'is_base': 1},
            {'code': 'USD', 'symbol': '$', 'name': 'US Dollar', 'flag': '🇺🇸', 'rate': 1.2700, 'is_base': 0},
            {'code': 'EUR', 'symbol': '€', 'name': 'Euro', 'flag': '🇪🇺', 'rate': 1.1700, 'is_base': 0},
            {'code': 'AUD', 'symbol': 'A$', 'name': 'Australian Dollar', 'flag': '🇦🇺', 'rate': 2.0100, 'is_base': 0},
            {'code': 'INR', 'symbol': '₹', 'name': 'Indian Rupee', 'flag': '🇮🇳', 'rate': 106.5000, 'is_base': 0},
            {'code': 'CNY', 'symbol': '¥', 'name': 'Chinese Yuan', 'flag': '🇨🇳', 'rate': 9.2100, 'is_base': 0},
            {'code': 'CAD', 'symbol': 'C$', 'name': 'Canadian Dollar', 'flag': '🇨🇦', 'rate': 1.7800, 'is_base': 0}
        ])


# ===== UPDATE CURRENCY EXCHANGE RATE (ADMIN ONLY) =====
@app.route('/admin/update_currency_rate', methods=['POST'])
@admin_required
def update_currency_rate():
    """Update exchange rate for a currency - Admin only"""
    try:
        currency_code = request.form.get('currency_code')
        new_rate = float(request.form.get('exchange_rate'))
        
        if not currency_code or new_rate <= 0:
            return jsonify({
                'success': False,
                'message': 'Invalid currency code or exchange rate'
            }), 400
        
        # Prevent updating base currency rate
        if currency_code == 'GBP':
            return jsonify({
                'success': False,
                'message': 'Cannot modify base currency exchange rate'
            }), 400
        
        # Ensure only the 7 allowed currencies can be updated
        allowed_currencies = ['USD', 'EUR', 'AUD', 'INR', 'CNY', 'CAD']
        if currency_code not in allowed_currencies:
            return jsonify({
                'success': False,
                'message': f'Currency {currency_code} is not supported'
            }), 400
        
        db = get_db_connection()
        cursor = db.cursor()
        
        # Update the currency rate
        cursor.execute("""
            UPDATE currencies
            SET exchange_rate = %s,
                last_updated = CURRENT_TIMESTAMP,
                updated_by = %s
            WHERE currency_code = %s AND is_active = 1
        """, (new_rate, session.get('username'), currency_code))
        
        db.commit()
        
        if cursor.rowcount == 0:
            cursor.close()
            db.close()
            return jsonify({
                'success': False,
                'message': 'Currency not found'
            }), 404
        
        cursor.close()
        db.close()
        
        flash(f'{currency_code} exchange rate updated successfully to {new_rate:.4f}', 'success')
        return jsonify({
            'success': True,
            'message': f'{currency_code} rate updated to {new_rate:.4f}'
        })
        
    except ValueError:
        return jsonify({
            'success': False,
            'message': 'Invalid exchange rate format'
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error updating currency: {str(e)}'
        }), 500
    
# ------------------ Constraint Management ------------------

@app.route('/admin/constraint-management')
@admin_required
def constraint_management():
    """Display the constraint management page"""
    db = get_db_connection()
    cursor = get_dict_cursor(db)
    
    try:
        cursor.execute("SELECT * FROM booking_constraints ORDER BY id")
        constraints = cursor.fetchall()
    except Exception as e:
        print(f"Error fetching constraints: {e}")
        constraints = []
    finally:
        cursor.close()
        db.close()
    
    return render_template('admin/constraint_management.html', constraints=constraints)

@app.route('/api/constraints')
@admin_required
def get_constraints():
    """API endpoint to get all constraints"""
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("SELECT * FROM booking_constraints ORDER BY id")
        constraints = cursor.fetchall()
        
        cursor.close()
        db.close()
        
        return jsonify(constraints)
    except Exception as e:
        print(f"Error getting constraints: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/admin/update_constraint', methods=['POST'])
@admin_required
def update_constraint():
    """Update a constraint value"""
    try:
        constraint_id = request.form.get('constraint_id')
        constraint_name = request.form.get('constraint_name')
        constraint_value = request.form.get('constraint_value')
        
        if not all([constraint_id, constraint_name, constraint_value]):
            return jsonify({'success': False, 'message': 'All fields are required'}), 400
        
        try:
            constraint_value = int(constraint_value)
            if constraint_value <= 0:
                return jsonify({'success': False, 'message': 'Constraint value must be positive'}), 400
        except ValueError:
            return jsonify({'success': False, 'message': 'Constraint value must be a number'}), 400
        
        db = get_db_connection()
        cursor = db.cursor()
        
        cursor.execute("""
            UPDATE booking_constraints 
            SET constraint_value = %s, 
                updated_at = CURRENT_TIMESTAMP,
                updated_by = %s
            WHERE id = %s
        """, (constraint_value, session.get('username'), constraint_id))
        
        db.commit()
        
        if cursor.rowcount == 0:
            cursor.close()
            db.close()
            return jsonify({'success': False, 'message': 'Constraint not found'}), 404
        
        cursor.close()
        db.close()
        
        flash(f'{constraint_name} updated successfully to {constraint_value} days', 'success')
        return jsonify({
            'success': True, 
            'message': f'{constraint_name} updated to {constraint_value} days'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error updating constraint: {str(e)}'}), 500

# Add these helper functions for use in booking validation
def get_booking_constraint(constraint_name):
    """Get a specific constraint value"""
    try:
        db = get_db_connection()
        cursor = get_dict_cursor(db)
        
        cursor.execute("SELECT constraint_value FROM booking_constraints WHERE constraint_name = %s", (constraint_name,))
        result = cursor.fetchone()
        
        cursor.close()
        db.close()
        
        if result:
            return result['constraint_value']
        else:
            # Return default values if not found in database
            defaults = {
                'max_booking_days': 30,
                'max_advance_days': 365
            }
            return defaults.get(constraint_name, 30)
    except Exception as e:
        print(f"Error getting constraint {constraint_name}: {e}")
        return 30  # Default fallback
    

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/terms')
def terms():
    return render_template('terms.html')

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)