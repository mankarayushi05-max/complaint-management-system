import os
import random
import string
import bcrypt
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_db_connection, init_db
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "super-secret-glass-key")

# Initialize database on startup
init_db()

def generate_tracking_id():
    """Generate a unique tracking ID like CMP-123456"""
    return "CMP-" + "".join(random.choices(string.digits, k=6))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/track', methods=['GET', 'POST'])
def track():
    if request.method == 'POST':
        tracking_id = request.form.get('tracking_id')
        if not tracking_id:
            flash('Please enter a tracking ID.', 'error')
            return redirect(url_for('index'))
            
        conn = get_db_connection()
        if not conn:
            flash('Database connection failed.', 'error')
            return redirect(url_for('index'))
            
        try:
            with conn.cursor() as cursor:
                cursor.execute('SELECT * FROM complaints WHERE tracking_id = %s', (tracking_id,))
                complaint = cursor.fetchone()
                
                if complaint:
                    return render_template('index.html', complaint=complaint)
                else:
                    flash(f'No complaint found with ID {tracking_id}.', 'error')
                    return redirect(url_for('index'))
        finally:
            conn.close()
            
    return redirect(url_for('index'))

@app.route('/all_complaints')
def all_complaints():
    search_query = request.args.get('search', '')
    sort_by = request.args.get('sort', 'newest')
        
    conn = get_db_connection()
    complaints = []
    if conn:
        try:
            with conn.cursor() as cursor:
                base_sql = '''
                    SELECT c.tracking_id, c.title, c.description, c.status, c.created_at, u.name as user_name
                    FROM complaints c 
                    LEFT JOIN users u ON c.user_id = u.id 
                '''
                
                params = []
                if search_query:
                    search_term = f"%{search_query}%"
                    base_sql += ' WHERE c.title LIKE %s OR u.name LIKE %s'
                    params.extend([search_term, search_term])
                    
                if sort_by == 'oldest':
                    base_sql += ' ORDER BY c.created_at ASC'
                elif sort_by == 'pending':
                    base_sql += " ORDER BY CASE WHEN c.status = 'Pending' THEN 1 WHEN c.status = 'In Progress' THEN 2 ELSE 3 END, c.created_at DESC"
                elif sort_by == 'resolved':
                    base_sql += " ORDER BY CASE WHEN c.status = 'Resolved' THEN 1 ELSE 2 END, c.created_at DESC"
                else: # newest
                    base_sql += ' ORDER BY c.created_at DESC'

                cursor.execute(base_sql, tuple(params))
                complaints = cursor.fetchall()
        finally:
            conn.close()
            
    return render_template('all_complaints.html', complaints=complaints, search_query=search_query, sort_by=sort_by)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        if conn:
            try:
                with conn.cursor() as cursor:
                    cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
                    user = cursor.fetchone()
                    
                    if user and bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
                        session['user_id'] = user['id']
                        session['username'] = user['username']
                        session['is_admin'] = user['is_admin']
                        
                        if user['is_admin']:
                            return redirect(url_for('admin_dashboard'))
                        else:
                            return redirect(url_for('user_dashboard'))
                    else:
                        flash('Invalid username or password.', 'error')
            finally:
                conn.close()
        else:
            flash('Database connection failed.', 'error')
            
    return render_template('auth.html', form_type='login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        name = request.form.get('name')
        email = request.form.get('email')
        admin_code = request.form.get('admin_code')
        
        is_admin = False
        if admin_code == "SECRET":
            is_admin = True
            
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        conn = get_db_connection()
        if conn:
            try:
                with conn.cursor() as cursor:
                    cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
                    existing_user = cursor.fetchone()
                    if existing_user:
                        flash('Username already exists.', 'error')
                        return render_template('auth.html', form_type='register')
                        
                    cursor.execute('INSERT INTO users (username, password, name, email, is_admin) VALUES (%s, %s, %s, %s, %s)',
                                   (username, hashed_password, name, email, is_admin))
                conn.commit()
                flash('Registration successful! Please log in.', 'success')
                return redirect(url_for('login'))
            except Exception as e:
                flash(f'An error occurred: {str(e)}', 'error')
            finally:
                conn.close()
        else:
            flash('Database connection failed.', 'error')

    return render_template('auth.html', form_type='register')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def user_dashboard():
    if 'user_id' not in session or session.get('is_admin'):
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    complaints = []
    if conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute('SELECT * FROM complaints WHERE user_id = %s ORDER BY created_at DESC', (session['user_id'],))
                complaints = cursor.fetchall()
        finally:
            conn.close()
            
    return render_template('user_dashboard.html', complaints=complaints)

@app.route('/submit_complaint', methods=['POST'])
def submit_complaint():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    title = request.form.get('title')
    description = request.form.get('description')
    
    if not title or not description:
        flash('Title and description are required.', 'error')
        return redirect(url_for('user_dashboard'))
        
    tracking_id = generate_tracking_id()
    
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cursor:
                # Ensure tracking_id is unique
                while True:
                    cursor.execute('SELECT id FROM complaints WHERE tracking_id = %s', (tracking_id,))
                    if not cursor.fetchone():
                        break
                    tracking_id = generate_tracking_id()
                    
                cursor.execute('''
                    INSERT INTO complaints (tracking_id, user_id, title, description, status)
                    VALUES (%s, %s, %s, %s, 'Pending')
                ''', (tracking_id, session['user_id'], title, description))
            conn.commit()
            flash(f'Complaint submitted successfully! Your Tracking ID is {tracking_id}', 'success')
        except Exception as e:
            flash(f'An error occurred: {str(e)}', 'error')
        finally:
            conn.close()

    return redirect(url_for('user_dashboard'))

@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))
        
    search_query = request.args.get('search', '')
    sort_by = request.args.get('sort', 'newest')
        
    conn = get_db_connection()
    complaints = []
    if conn:
        try:
            with conn.cursor() as cursor:
                base_sql = '''
                    SELECT c.*, u.name as user_name, u.email as user_email
                    FROM complaints c 
                    LEFT JOIN users u ON c.user_id = u.id 
                '''
                
                params = []
                if search_query:
                    search_term = f"%{search_query}%"
                    base_sql += ' WHERE c.title LIKE %s OR u.name LIKE %s OR u.email LIKE %s'
                    params.extend([search_term, search_term, search_term])
                    
                if sort_by == 'oldest':
                    base_sql += ' ORDER BY c.created_at ASC'
                elif sort_by == 'pending':
                    base_sql += " ORDER BY CASE WHEN c.status = 'Pending' THEN 1 WHEN c.status = 'In Progress' THEN 2 ELSE 3 END, c.created_at DESC"
                elif sort_by == 'resolved':
                    base_sql += " ORDER BY CASE WHEN c.status = 'Resolved' THEN 1 ELSE 2 END, c.created_at DESC"
                else: # newest
                    base_sql += ' ORDER BY c.created_at DESC'

                cursor.execute(base_sql, tuple(params))
                complaints = cursor.fetchall()
        finally:
            conn.close()
            
    return render_template('admin_dashboard.html', complaints=complaints, search_query=search_query, sort_by=sort_by)

@app.route('/admin/update_status/<int:complaint_id>', methods=['POST'])
def update_status(complaint_id):
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))
        
    new_status = request.form.get('status')
    valid_statuses = ['Pending', 'In Progress', 'Resolved', 'Rejected']
    
    if new_status in valid_statuses:
        conn = get_db_connection()
        if conn:
            try:
                with conn.cursor() as cursor:
                    cursor.execute('UPDATE complaints SET status = %s WHERE id = %s', (new_status, complaint_id))
                conn.commit()
                flash('Status updated successfully.', 'success')
            except Exception as e:
                flash(f'An error occurred: {str(e)}', 'error')
            finally:
                conn.close()
                
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
