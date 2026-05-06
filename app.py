from flask import Flask, render_template, request, jsonify, send_file, url_for, redirect, session, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
import csv
import io
import json
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from pathlib import Path
import base64
from functools import wraps

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Login Manager Setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Define roles and permissions
ROLES = {
    'admin': ['view_all_reports', 'view_dept_reports', 'view_own_reports', 'submit_report', 'view_analytics', 'manage_users', 'manage_departments', 'export_data', 'delete_reports'],
    'manager': ['view_dept_reports', 'view_analytics', 'export_data'],
    'employee': ['view_own_reports', 'submit_report'],
    'viewer': ['view_all_reports', 'view_analytics']
}

def permission_required(permission):
    """Decorator to check if user has specific permission"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect('/login')
            if permission not in ROLES.get(current_user.role, []):
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Database configuration
if os.environ.get('FLASK_ENV') == 'production':
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', '').replace('postgres://', 'postgresql://', 1) or 'sqlite:///reports.db'
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///reports.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Database Models

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(150))
    role = db.Column(db.String(50), default='employee')  # admin, manager, employee, viewer
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password, password)
    
    def has_permission(self, permission):
        """Check if user has specific permission"""
        return permission in ROLES.get(self.role, [])

class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description
        }

class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user = db.relationship('User', backref='reports')
    employee_name = db.Column(db.String(150), nullable=False)
    department = db.Column(db.String(150), nullable=False)
    report_text = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default='Submitted')
    images = db.Column(db.JSON, default=[])
    date_submitted = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'employee_name': self.employee_name,
            'department': self.department,
            'report_text': self.report_text,
            'status': self.status,
            'images': self.images or [],
            'date_submitted': self.date_submitted.strftime('%Y-%m-%d %H:%M')
        }

# Create database tables
with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Auth Routes

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """User signup"""
    if request.method == 'GET':
        return render_template('signup.html')
    
    if request.method == 'POST':
        try:
            data = request.get_json()
            username = data.get('username')
            email = data.get('email')
            password = data.get('password')
            full_name = data.get('full_name')
            
            # Check if user exists
            if User.query.filter_by(username=username).first():
                return jsonify({'success': False, 'error': 'Username already exists'}), 400
            
            if User.query.filter_by(email=email).first():
                return jsonify({'success': False, 'error': 'Email already exists'}), 400
            
            # First user becomes admin, rest are employees by default
            is_first_user = User.query.count() == 0
            user = User(username=username, email=email, full_name=full_name, role='admin' if is_first_user else 'employee')
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()
            
            login_user(user)
            return jsonify({'success': True, 'message': 'Account created successfully!'}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'GET':
        return render_template('login.html')
    
    if request.method == 'POST':
        try:
            data = request.get_json()
            username = data.get('username')
            password = data.get('password')
            
            user = User.query.filter_by(username=username).first()
            
            if user and user.check_password(password):
                login_user(user)
                return jsonify({'success': True, 'message': 'Logged in successfully!'}), 200
            else:
                return jsonify({'success': False, 'error': 'Invalid username or password'}), 401
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/logout')
@login_required
def logout():
    """User logout"""
    logout_user()
    return redirect('/login')

@app.route('/')
@login_required
def index():
    """Home page - Dashboard"""
    total_reports = Report.query.count()
    today_reports = Report.query.filter(
        db.func.date(Report.date_submitted) == datetime.now().date()
    ).count()
    departments = db.session.query(Department).all()
    
    return render_template('index.html', 
                         total_reports=total_reports,
                         today_reports=today_reports,
                         departments=departments)

@app.route('/submit', methods=['GET', 'POST'])
def submit_report():
    """Submit a new report"""
    if not current_user.is_authenticated:
        return redirect('/login')
    
    if request.method == 'GET':
        departments = db.session.query(Department).all()
        return render_template('submit.html', departments=departments)
    
    if request.method == 'POST':
        try:
            employee_name = request.form.get('employee_name')
            department = request.form.get('department')
            report_text = request.form.get('report_text')
            
            # Handle image uploads
            uploaded_images = []
            if 'images' in request.files:
                files = request.files.getlist('images')
                for file in files:
                    if file and file.filename and allowed_file(file.filename):
                        filename = secure_filename(f"{datetime.now().timestamp()}_{file.filename}")
                        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                        uploaded_images.append(filename)
            
            report = Report(
                user_id=current_user.id,
                employee_name=employee_name,
                department=department,
                report_text=report_text,
                status='Submitted',
                images=uploaded_images
            )
            
            db.session.add(report)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Report submitted successfully!'}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/view')
@login_required
def view_reports():
    """View all reports with filters"""
    page = request.args.get('page', 1, type=int)
    department = request.args.get('department', '', type=str)
    employee = request.args.get('employee', '', type=str)
    search_date = request.args.get('date', '', type=str)
    
    query = Report.query
    
    # Apply role-based filters
    if current_user.role == 'employee':
        # Employees can only see their own reports
        query = query.filter_by(user_id=current_user.id)
    elif current_user.role == 'manager':
        # Managers can see reports from their department
        # For now, show all (you can customize this)
        pass
    elif current_user.role == 'viewer':
        # Viewers can see all reports (read-only)
        pass
    # Admin sees everything
    
    if department and current_user.has_permission('view_dept_reports'):
        query = query.filter_by(department=department)
    if employee:
        query = query.filter(Report.employee_name.ilike(f'%{employee}%'))
    if search_date:
        query = query.filter(db.func.date(Report.date_submitted) == search_date)
    
    reports = query.order_by(Report.date_submitted.desc()).paginate(page=page, per_page=10)
    
    departments = db.session.query(Department).all()
    
    return render_template('view.html', 
                         reports=reports,
                         departments=departments,
                         selected_dept=department,
                         selected_employee=employee,
                         selected_date=search_date)

@app.route('/report/<int:report_id>')
@login_required
def view_single_report(report_id):
    """View single report details"""
    report = Report.query.get_or_404(report_id)
    return render_template('single_report.html', report=report)

@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    """Serve uploaded images"""
    return send_file(os.path.join(app.config['UPLOAD_FOLDER'], filename))

@app.route('/analytics')
@login_required
@permission_required('view_analytics')
def analytics():
    """Analytics dashboard"""
    total_reports = Report.query.count()
    total_employees = db.session.query(Report.employee_name).distinct().count()
    total_departments = db.session.query(Department).count()
    today_reports = Report.query.filter(
        db.func.date(Report.date_submitted) == datetime.now().date()
    ).count()
    
    # Reports by department
    dept_stats = db.session.query(
        Report.department, 
        db.func.count(Report.id).label('count')
    ).group_by(Report.department).all()
    
    # Reports by employee
    emp_stats = db.session.query(
        Report.employee_name, 
        db.func.count(Report.id).label('count')
    ).group_by(Report.employee_name).order_by(db.func.count(Report.id).desc()).limit(10).all()
    
    # Reports by date (last 7 days)
    seven_days_ago = datetime.now() - timedelta(days=7)
    date_stats = db.session.query(
        db.func.date(Report.date_submitted).label('date'),
        db.func.count(Report.id).label('count')
    ).filter(Report.date_submitted >= seven_days_ago).group_by(
        db.func.date(Report.date_submitted)
    ).all()
    
    return render_template('analytics.html',
                         total_reports=total_reports,
                         total_employees=total_employees,
                         total_departments=total_departments,
                         today_reports=today_reports,
                         dept_stats=dept_stats,
                         emp_stats=emp_stats,
                         date_stats=date_stats)

@app.route('/api/reports')
def api_reports():
    """API endpoint for getting reports as JSON"""
    page = request.args.get('page', 1, type=int)
    department = request.args.get('department', '', type=str)
    
    query = Report.query
    if department:
        query = query.filter_by(department=department)
    
    reports = query.order_by(Report.date_submitted.desc()).paginate(page=page, per_page=50)
    
    return jsonify({
        'success': True,
        'reports': [r.to_dict() for r in reports.items],
        'total': reports.total,
        'pages': reports.pages
    })

@app.route('/export')
@login_required
def export_reports():
    """Export reports as CSV"""
    department = request.args.get('department', '', type=str)
    
    query = Report.query
    if department:
        query = query.filter_by(department=department)
    
    reports = query.order_by(Report.date_submitted.desc()).all()
    
    # Create CSV in memory
    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(['ID', 'Employee', 'Department', 'Report', 'Status', 'Images', 'Date Submitted'])
    
    for report in reports:
        writer.writerow([
            report.id,
            report.employee_name,
            report.department,
            report.report_text,
            report.status,
            ', '.join(report.images) if report.images else 'None',
            report.date_submitted.strftime('%Y-%m-%d %H:%M')
        ])
    
    si.seek(0)
    output = io.BytesIO()
    output.write(si.getvalue().encode('utf-8'))
    output.seek(0)
    
    return send_file(
        output,
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'reports_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    )

@app.route('/delete/<int:report_id>', methods=['DELETE'])
@login_required
def delete_report(report_id):
    """Delete a report"""
    try:
        report = Report.query.get_or_404(report_id)
        
        # Delete associated images
        if report.images:
            for img in report.images:
                img_path = os.path.join(app.config['UPLOAD_FOLDER'], img)
                if os.path.exists(img_path):
                    os.remove(img_path)
        
        db.session.delete(report)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Report deleted successfully'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/audit-log')
@login_required
def audit_log():
    """View audit log of all submissions"""
    page = request.args.get('page', 1, type=int)
    
    logs = Report.query.order_by(Report.date_submitted.desc()).paginate(page=page, per_page=20)
    
    return render_template('audit_log.html', logs=logs)

# Admin Routes - Department Management

@app.route('/admin/departments', methods=['GET', 'POST'])
@login_required
def manage_departments():
    """Manage departments"""
    if request.method == 'GET':
        departments = db.session.query(Department).all()
        return render_template('admin_departments.html', departments=departments)
    
    if request.method == 'POST':
        try:
            data = request.get_json()
            name = data.get('name')
            description = data.get('description', '')
            
            # Check if department exists
            existing = Department.query.filter_by(name=name).first()
            if existing:
                return jsonify({'success': False, 'error': 'Department already exists'}), 400
            
            dept = Department(name=name, description=description)
            db.session.add(dept)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Department added successfully!', 'department': dept.to_dict()}), 201
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/admin/departments/<int:dept_id>', methods=['PUT', 'DELETE'])
@login_required
def manage_single_department(dept_id):
    """Edit or delete a department"""
    try:
        dept = Department.query.get_or_404(dept_id)
        
        if request.method == 'PUT':
            data = request.get_json()
            dept.name = data.get('name', dept.name)
            dept.description = data.get('description', dept.description)
            db.session.commit()
            return jsonify({'success': True, 'department': dept.to_dict()})
        
        if request.method == 'DELETE':
            db.session.delete(dept)
            db.session.commit()
            return jsonify({'success': True, 'message': 'Department deleted'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

# Admin Routes - User Management

@app.route('/admin/users', methods=['GET', 'POST'])
@login_required
@permission_required('manage_users')
def manage_users():
    """Manage users and their roles"""
    if request.method == 'GET':
        users = User.query.all()
        return render_template('admin_users.html', users=users, roles=ROLES)
    
    if request.method == 'POST':
        try:
            data = request.get_json()
            user_id = data.get('user_id')
            role = data.get('role')
            
            if role not in ROLES:
                return jsonify({'success': False, 'error': 'Invalid role'}), 400
            
            user = User.query.get_or_404(user_id)
            user.role = role
            db.session.commit()
            
            return jsonify({'success': True, 'message': f'User role updated to {role}'}), 200
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/admin/users/<int:user_id>', methods=['DELETE'])
@login_required
@permission_required('manage_users')
def delete_user(user_id):
    """Delete a user"""
    try:
        if user_id == current_user.id:
            return jsonify({'success': False, 'error': 'Cannot delete your own account'}), 400
        
        user = User.query.get_or_404(user_id)
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'User deleted'}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/health')
def health():
    """Health check for Railway"""
    return jsonify({'status': 'healthy'}), 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=os.environ.get('FLASK_ENV') != 'production', host='0.0.0.0', port=port)
