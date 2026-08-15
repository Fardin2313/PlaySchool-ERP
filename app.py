from flask import Flask, render_template, redirect, url_for, request, flash, session, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import mysql.connector
from functools import wraps
import os, datetime
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ─────────────────────────────────────────────
# DB Helper
# ─────────────────────────────────────────────
def get_db():
    return mysql.connector.connect(
        host=app.config['MYSQL_HOST'],
        user=app.config['MYSQL_USER'],
        password=app.config['MYSQL_PASSWORD'],
        database=app.config['MYSQL_DB'],
        port=app.config['MYSQL_PORT'],
        charset='utf8mb4'
    )

def query_db(sql, args=(), one=False, commit=False):
    conn = get_db()
    cur  = conn.cursor(dictionary=True, buffered=True)
    cur.execute(sql, args)
    if commit:
        conn.commit()
        last_id = cur.lastrowid
        cur.close(); conn.close()
        return last_id
    rv = cur.fetchone() if one else cur.fetchall()
    cur.close(); conn.close()
    return rv

# ─────────────────────────────────────────────
# Auth Helpers
# ─────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first!', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                flash('Access denied!', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated
    return decorator

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def current_user():
    if 'user_id' in session:
        return query_db("SELECT * FROM users WHERE id=%s", (session['user_id'],), one=True)
    return None

def get_week_number():
    return datetime.date.today().isocalendar()[1]

def letter_grade(marks, total):
    if total == 0: return 'N/A'
    pct = (marks / total) * 100
    if pct >= 90: return 'A+'
    elif pct >= 80: return 'A'
    elif pct >= 70: return 'B+'
    elif pct >= 60: return 'B'
    elif pct >= 50: return 'C'
    else: return 'D'

# ─────────────────────────────────────────────
# Context Processor
# ─────────────────────────────────────────────
@app.context_processor
def inject_user():
    return dict(current_user=current_user())

# ─────────────────────────────────────────────
# INDEX
# ─────────────────────────────────────────────
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email    = request.form['email'].strip()
        password = request.form['password']
        user = query_db("SELECT * FROM users WHERE email=%s AND is_active=1", (email,), one=True)
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['role']    = user['role']
            session['name']    = user['name']
            flash(f"Welcome back, {user['name']}! 🎉", 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid email or password!', 'danger')
    return render_template('auth/login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name        = request.form['name'].strip()
        email       = request.form['email'].strip()
        phone       = request.form.get('phone', '').strip()
        if not phone.isdigit() or len(phone) != 10:
            flash('Phone number must be exactly 10 digits!', 'danger')
            return redirect(url_for('register'))
        password    = request.form['password']

        role        = request.form['role']
        class_level = request.form.get('class_level', None) if role == 'student' else None
        parent_name = request.form.get('parent_name', '').strip()
        parent_phone= request.form.get('parent_phone', '').strip()

        # Admin can only be 1
        if role == 'admin':
            existing_admin = query_db("SELECT id FROM users WHERE role='admin'", one=True)
            if existing_admin:
                flash('Admin account already exists! Please login or contact admin.', 'danger')
                return redirect(url_for('register'))

        existing = query_db("SELECT id FROM users WHERE email=%s", (email,), one=True)
        if existing:
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))
        existing_phone = query_db("SELECT id FROM users WHERE phone=%s", (phone,), one=True)
        if existing_phone:
            flash('Phone number already registered!', 'danger')
            return redirect(url_for('register'))
        pw_hash = generate_password_hash(password)
        query_db(
            "INSERT INTO users (name,email,phone,password_hash,role,class_level,parent_name,parent_phone) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (name, email, phone, pw_hash, role, class_level, parent_name, parent_phone),
            commit=True
        )
        flash('Account created successfully! Please login. 🎊', 'success')
        return redirect(url_for('login'))
    return render_template('auth/register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'info')
    return redirect(url_for('login'))

# ─────────────────────────────────────────────
# DASHBOARD (role-based redirect)
# ─────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    role = session.get('role')
    if role == 'admin':
        return redirect(url_for('admin_dashboard'))
    elif role == 'teacher':
        return redirect(url_for('teacher_dashboard'))
    else:
        return redirect(url_for('student_dashboard'))

# ═══════════════════════════════════════════════════════
#  ADMIN ROUTES
# ═══════════════════════════════════════════════════════
@app.route('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    stats = {
        'total_students': query_db("SELECT COUNT(*) as c FROM users WHERE role='student'", one=True)['c'],
        'total_teachers': query_db("SELECT COUNT(*) as c FROM users WHERE role='teacher'", one=True)['c'],
        'total_homework': query_db("SELECT COUNT(*) as c FROM homework", one=True)['c'],
        'total_submissions': query_db("SELECT COUNT(*) as c FROM submissions", one=True)['c'],
        'nursery_count': query_db("SELECT COUNT(*) as c FROM users WHERE role='student' AND class_level='nursery'", one=True)['c'],
        'lkg_count':     query_db("SELECT COUNT(*) as c FROM users WHERE role='student' AND class_level='lkg'", one=True)['c'],
        'ukg_count':     query_db("SELECT COUNT(*) as c FROM users WHERE role='student' AND class_level='ukg'", one=True)['c'],
    }
    recent_hw = query_db("""
        SELECT h.*, u.name as teacher_name 
        FROM homework h JOIN users u ON h.teacher_id=u.id 
        ORDER BY h.created_at DESC LIMIT 5
    """)
    top_students = query_db("""
        SELECT u.name, u.class_level,
               ROUND(AVG(s.marks/h.max_marks*100),1) as avg_pct,
               COUNT(s.id) as total_subs
        FROM submissions s
        JOIN users u ON s.student_id=u.id
        JOIN homework h ON s.homework_id=h.id
        WHERE s.marks IS NOT NULL
        GROUP BY u.id
        ORDER BY avg_pct DESC LIMIT 5
    """)
    announcements = query_db("SELECT * FROM announcements ORDER BY created_at DESC LIMIT 3")
    return render_template('admin/dashboard.html', stats=stats, recent_hw=recent_hw,
                           top_students=top_students, announcements=announcements)

@app.route('/admin/users')
@role_required('admin')
def admin_users():
    role_filter = request.args.get('role', 'all')
    class_filter = request.args.get('class', 'all')
    sql = "SELECT * FROM users WHERE 1=1"
    args = []
    if role_filter != 'all':
        sql += " AND role=%s"; args.append(role_filter)
    if class_filter != 'all':
        sql += " AND class_level=%s"; args.append(class_filter)
    sql += " ORDER BY created_at DESC"
    users = query_db(sql, tuple(args))
    return render_template('admin/users.html', users=users, role_filter=role_filter, class_filter=class_filter)

@app.route('/admin/user/toggle/<int:uid>')
@role_required('admin')
def toggle_user(uid):
    user = query_db("SELECT * FROM users WHERE id=%s", (uid,), one=True)
    if user and user['role'] != 'admin':
        new_status = 0 if user['is_active'] else 1
        query_db("UPDATE users SET is_active=%s WHERE id=%s", (new_status, uid), commit=True)
        flash(f"User {'activated' if new_status else 'deactivated'} successfully!", 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/user/delete/<int:uid>')
@role_required('admin')
def delete_user(uid):
    user = query_db("SELECT * FROM users WHERE id=%s", (uid,), one=True)
    if user and user['role'] != 'admin':
        query_db("DELETE FROM users WHERE id=%s", (uid,), commit=True)
        flash('User deleted!', 'success')
    return redirect(url_for('admin_users'))

@app.route('/admin/reports')
@role_required('admin')
def admin_reports():
    class_stats = query_db("""
        SELECT u.class_level,
               COUNT(DISTINCT u.id) as students,
               COUNT(DISTINCT h.id) as homeworks,
               COUNT(DISTINCT s.id) as submissions,
               ROUND(AVG(s.marks/h.max_marks*100), 1) as avg_pct
        FROM users u
        LEFT JOIN submissions s ON s.student_id=u.id
        LEFT JOIN homework h ON s.homework_id=h.id
        WHERE u.role='student'
        GROUP BY u.class_level
    """)
    student_progress = query_db("""
        SELECT u.name, u.class_level, u.parent_name,
               COUNT(s.id) as total_hw,
               SUM(CASE WHEN s.marks IS NOT NULL THEN 1 ELSE 0 END) as graded,
               ROUND(AVG(s.marks/h.max_marks*100), 1) as avg_pct
        FROM users u
        LEFT JOIN submissions s ON s.student_id=u.id
        LEFT JOIN homework h ON s.homework_id=h.id
        WHERE u.role='student'
        GROUP BY u.id
        ORDER BY avg_pct DESC
    """)
    return render_template('admin/reports.html', class_stats=class_stats, student_progress=student_progress)

@app.route('/admin/announcement', methods=['GET', 'POST'])
@role_required('admin')
def admin_announcement():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        target_role = request.form.get('target_role', 'all')
        target_class = request.form.get('target_class', 'all')
        query_db(
            "INSERT INTO announcements (author_id,title,content,target_role,target_class) VALUES (%s,%s,%s,%s,%s)",
            (session['user_id'], title, content, target_role, target_class), commit=True
        )
        flash('Announcement posted! 📢', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/announcement.html')

# ═══════════════════════════════════════════════════════
#  TEACHER ROUTES
# ═══════════════════════════════════════════════════════
@app.route('/teacher/dashboard')
@role_required('teacher')
def teacher_dashboard():
    tid = session['user_id']
    stats = {
        'my_homework': query_db("SELECT COUNT(*) as c FROM homework WHERE teacher_id=%s", (tid,), one=True)['c'],
        'pending_grade': query_db("""
            SELECT COUNT(*) as c FROM submissions s
            JOIN homework h ON s.homework_id=h.id
            WHERE h.teacher_id=%s AND s.marks IS NULL
        """, (tid,), one=True)['c'],
        'students_nursery': query_db("SELECT COUNT(*) as c FROM users WHERE role='student' AND class_level='nursery'", one=True)['c'],
        'students_lkg':     query_db("SELECT COUNT(*) as c FROM users WHERE role='student' AND class_level='lkg'", one=True)['c'],
        'students_ukg':     query_db("SELECT COUNT(*) as c FROM users WHERE role='student' AND class_level='ukg'", one=True)['c'],
    }
    recent_hw = query_db("""
        SELECT h.*, COUNT(s.id) as sub_count
        FROM homework h LEFT JOIN submissions s ON s.homework_id=h.id
        WHERE h.teacher_id=%s GROUP BY h.id ORDER BY h.created_at DESC LIMIT 5
    """, (tid,))
    announcements = query_db("SELECT * FROM announcements WHERE target_role IN ('all','teacher') ORDER BY created_at DESC LIMIT 3")
    return render_template('teacher/dashboard.html', stats=stats, recent_hw=recent_hw, announcements=announcements)

@app.route('/teacher/homework')
@role_required('teacher')
def teacher_homework():
    tid = session['user_id']
    homeworks = query_db("""
        SELECT h.*, COUNT(s.id) as sub_count,
               SUM(CASE WHEN s.marks IS NOT NULL THEN 1 ELSE 0 END) as graded_count
        FROM homework h LEFT JOIN submissions s ON s.homework_id=h.id
        WHERE h.teacher_id=%s GROUP BY h.id ORDER BY h.created_at DESC
    """, (tid,))
    return render_template('teacher/homework.html', homeworks=homeworks)

@app.route('/teacher/homework/create', methods=['GET', 'POST'])
@role_required('teacher')
def create_homework():
    if request.method == 'POST':
        title       = request.form['title']
        description = request.form.get('description', '')
        class_level = request.form['class_level']
        hw_type     = request.form['homework_type']
        due_date    = request.form['due_date']
        max_marks   = int(request.form.get('max_marks', 10))
        file_path   = None
        if 'file' in request.files:
            f = request.files['file']
            if f and f.filename and allowed_file(f.filename):
                fname = secure_filename(f.filename)
                fname = f"hw_{session['user_id']}_{int(datetime.datetime.now().timestamp())}_{fname}"
                f.save(os.path.join(app.config['UPLOAD_FOLDER'], fname))
                file_path = fname
        query_db(
            "INSERT INTO homework (teacher_id,class_level,title,description,file_path,homework_type,due_date,max_marks) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (session['user_id'], class_level, title, description, file_path, hw_type, due_date, max_marks),
            commit=True
        )
        flash('Homework assigned successfully! 📝', 'success')
        return redirect(url_for('teacher_homework'))
    return render_template('teacher/create_homework.html')
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']

        user = query_db("SELECT * FROM users WHERE email=%s", (email,), one=True)

        if not user:
            flash('Email not found!', 'danger')
            return redirect(url_for('forgot_password'))

        # simple reset (without OTP for now)
        new_password = "123456"
        pw_hash = generate_password_hash(new_password)

        query_db("UPDATE users SET password_hash=%s WHERE email=%s",
                 (pw_hash, email), commit=True)

        flash('Password reset to 123456. Please login and change it.', 'success')
        return redirect(url_for('login'))

    return render_template('auth/forgot_password.html')

@app.route('/teacher/homework/<int:hw_id>/submissions')
@role_required('teacher')
def hw_submissions(hw_id):
    hw = query_db("SELECT * FROM homework WHERE id=%s", (hw_id,), one=True)
    if not hw or hw['teacher_id'] != session['user_id']:
        flash('Access denied!', 'danger')
        return redirect(url_for('teacher_homework'))
    # Get all students for this class and their submission status
    students = query_db("""
        SELECT u.id, u.name, u.class_level, u.parent_name, u.parent_phone,
               s.id as sub_id, s.file_path as sub_file, s.submitted_at,
               s.marks, s.grade, s.feedback, s.remarks
        FROM users u
        LEFT JOIN submissions s ON s.student_id=u.id AND s.homework_id=%s
        WHERE u.role='student' AND (u.class_level=%s OR %s='all')
        ORDER BY u.name
    """, (hw_id, hw['class_level'], hw['class_level']))
    return render_template('teacher/submissions.html', hw=hw, students=students)

@app.route('/teacher/grade/<int:sub_id>', methods=['POST'])
@role_required('teacher')
def grade_submission(sub_id):
    marks    = int(request.form['marks'])
    feedback = request.form.get('feedback', '')
    sub = query_db("SELECT s.*, h.max_marks FROM submissions s JOIN homework h ON s.homework_id=h.id WHERE s.id=%s", (sub_id,), one=True)
    if sub:
        grade = letter_grade(marks, sub['max_marks'])
        query_db(
            "UPDATE submissions SET marks=%s, grade=%s, feedback=%s, graded_at=NOW() WHERE id=%s",
            (marks, grade, feedback, sub_id), commit=True
        )
        flash('Graded successfully! ⭐', 'success')
    return redirect(request.referrer or url_for('teacher_homework'))

@app.route('/teacher/progress')
@role_required('teacher')
def teacher_progress():
    class_filter = request.args.get('class', 'all')
    sql = """
        SELECT u.id, u.name, u.class_level, u.parent_name, u.parent_phone,
               COUNT(s.id) as total_hw,
               SUM(CASE WHEN s.marks IS NOT NULL THEN 1 ELSE 0 END) as graded,
               ROUND(AVG(s.marks/h.max_marks*100), 1) as avg_pct
        FROM users u
        LEFT JOIN submissions s ON s.student_id=u.id
        LEFT JOIN homework h ON s.homework_id=h.id
        WHERE u.role='student'
    """
    args = []
    if class_filter != 'all':
        sql += " AND u.class_level=%s"
        args.append(class_filter)
    sql += " GROUP BY u.id ORDER BY avg_pct DESC"
    students = query_db(sql, tuple(args))
    return render_template('teacher/progress.html', students=students, class_filter=class_filter)

@app.route('/teacher/progress/weekly', methods=['GET', 'POST'])
@role_required('teacher')
def weekly_report():
    if request.method == 'POST':
        student_id = int(request.form['student_id'])
        marks      = float(request.form['marks_obtained'])
        total      = float(request.form.get('total_marks', 100))
        remarks    = request.form.get('remarks', '')
        week       = get_week_number()
        year       = datetime.date.today().year
        grade      = letter_grade(marks, total)
        query_db("""
            INSERT INTO weekly_progress (student_id,teacher_id,week_number,year,marks_obtained,total_marks,grade,teacher_remarks)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE marks_obtained=%s, total_marks=%s, grade=%s, teacher_remarks=%s
        """, (student_id, session['user_id'], week, year, marks, total, grade, remarks,
              marks, total, grade, remarks), commit=True)
        flash('Weekly progress saved! 📊', 'success')
        return redirect(url_for('weekly_report'))
    students = query_db("SELECT * FROM users WHERE role='student' ORDER BY class_level, name")
    weekly   = query_db("""
        SELECT wp.*, u.name as student_name, u.class_level
        FROM weekly_progress wp JOIN users u ON wp.student_id=u.id
        WHERE wp.teacher_id=%s AND wp.week_number=%s AND wp.year=%s
        ORDER BY u.class_level, u.name
    """, (session['user_id'], get_week_number(), datetime.date.today().year))
    return render_template('teacher/weekly_report.html', students=students, weekly=weekly,
                           current_week=get_week_number())

# ═══════════════════════════════════════════════════════
#  STUDENT ROUTES
# ═══════════════════════════════════════════════════════
@app.route('/student/dashboard')
@role_required('student')
def student_dashboard():
    sid  = session['user_id']
    user = current_user()
    stats = {
        'pending_hw': query_db("""
            SELECT COUNT(*) as c FROM homework h
            WHERE (h.class_level=%(cl)s OR h.class_level='all')
            AND h.id NOT IN (SELECT homework_id FROM submissions WHERE student_id=%(sid)s)
            AND h.due_date >= CURDATE()
        """, {'cl': user['class_level'], 'sid': sid}, one=True)['c'],
        'submitted_hw': query_db("SELECT COUNT(*) as c FROM submissions WHERE student_id=%s", (sid,), one=True)['c'],
        'graded_hw': query_db("SELECT COUNT(*) as c FROM submissions WHERE student_id=%s AND marks IS NOT NULL", (sid,), one=True)['c'],
        'avg_marks': query_db("""
            SELECT ROUND(AVG(s.marks/h.max_marks*100),1) as a
            FROM submissions s JOIN homework h ON s.homework_id=h.id
            WHERE s.student_id=%s AND s.marks IS NOT NULL
        """, (sid,), one=True)['a'] or 0,
        'game_stars': query_db("SELECT COALESCE(SUM(stars),0) as s FROM game_scores WHERE student_id=%s", (sid,), one=True)['s'],
    }
    recent_grades = query_db("""
        SELECT h.title, s.marks, h.max_marks, s.grade, s.feedback, s.graded_at
        FROM submissions s JOIN homework h ON s.homework_id=h.id
        WHERE s.student_id=%s AND s.marks IS NOT NULL
        ORDER BY s.graded_at DESC LIMIT 4
    """, (sid,))
    pending_hw = query_db("""
        SELECT h.*, u.name as teacher_name
        FROM homework h JOIN users u ON h.teacher_id=u.id
        WHERE (h.class_level=%s OR h.class_level='all')
        AND h.id NOT IN (SELECT homework_id FROM submissions WHERE student_id=%s)
        AND h.due_date >= CURDATE()
        ORDER BY h.due_date ASC LIMIT 3
    """, (user['class_level'], sid))
    announcements = query_db("""
        SELECT * FROM announcements 
        WHERE target_role IN ('all','student') AND (target_class='all' OR target_class=%s)
        ORDER BY created_at DESC LIMIT 3
    """, (user['class_level'],))
    return render_template('student/dashboard.html', stats=stats, recent_grades=recent_grades,
                           pending_hw=pending_hw, announcements=announcements)

@app.route('/student/homework')
@role_required('student')
def student_homework():
    sid  = session['user_id']
    user = current_user()
    tab  = request.args.get('tab', 'pending')
    pending = query_db("""
        SELECT h.*, u.name as teacher_name
        FROM homework h JOIN users u ON h.teacher_id=u.id
        WHERE (h.class_level=%s OR h.class_level='all')
        AND h.id NOT IN (SELECT homework_id FROM submissions WHERE student_id=%s)
        ORDER BY h.due_date ASC
    """, (user['class_level'], sid))
    submitted = query_db("""
        SELECT h.*, u.name as teacher_name, s.submitted_at, s.marks, s.grade, s.feedback, s.file_path as sub_file, s.id as sub_id
        FROM submissions s JOIN homework h ON s.homework_id=h.id JOIN users u ON h.teacher_id=u.id
        WHERE s.student_id=%s ORDER BY s.submitted_at DESC
    """, (sid,))
    return render_template(
    'student/homework.html',
    pending=pending,
    submitted=submitted,
    tab=tab,
    now=datetime.date.today()   # 👈 ye add kar
)

@app.route('/student/homework/<int:hw_id>/submit', methods=['GET', 'POST'])
@role_required('student')
def submit_homework(hw_id):
    sid = session['user_id']
    hw  = query_db("SELECT h.*, u.name as teacher_name FROM homework h JOIN users u ON h.teacher_id=u.id WHERE h.id=%s", (hw_id,), one=True)
    if not hw:
        flash('Homework not found!', 'danger')
        return redirect(url_for('student_homework'))
    already = query_db("SELECT id FROM submissions WHERE homework_id=%s AND student_id=%s", (hw_id, sid), one=True)
    if already:
        flash('Already submitted!', 'info')
        return redirect(url_for('student_homework'))
    if request.method == 'POST':
        remarks   = request.form.get('remarks', '')
        file_path = None
        if 'file' in request.files:
            f = request.files['file']
            if f and f.filename and allowed_file(f.filename):
                fname = secure_filename(f.filename)
                fname = f"sub_{sid}_{hw_id}_{int(datetime.datetime.now().timestamp())}_{fname}"
                f.save(os.path.join(app.config['UPLOAD_FOLDER'], fname))
                file_path = fname
        query_db(
            "INSERT INTO submissions (homework_id,student_id,file_path,remarks) VALUES (%s,%s,%s,%s)",
            (hw_id, sid, file_path, remarks), commit=True
        )
        flash('Homework submitted successfully! Great job! 🌟', 'success')
        return redirect(url_for('student_homework'))
    return render_template('student/submit_homework.html', hw=hw)

@app.route('/student/games')
@role_required('student')
def student_games():
    sid = session['user_id']
    scores = query_db("""
        SELECT game_name, MAX(score) as best_score, SUM(stars) as total_stars, COUNT(*) as plays
        FROM game_scores WHERE student_id=%s GROUP BY game_name
    """, (sid,))
    total_stars = query_db("SELECT COALESCE(SUM(stars),0) as s FROM game_scores WHERE student_id=%s", (sid,), one=True)['s']
    return render_template('student/games.html', scores=scores, total_stars=total_stars)

@app.route('/student/game/score', methods=['POST'])
@role_required('student')
def save_game_score():
    data = request.get_json()
    game_name = data.get('game_name', '')
    score     = int(data.get('score', 0))
    stars     = int(data.get('stars', 0))
    query_db(
        "INSERT INTO game_scores (student_id, game_name, score, stars) VALUES (%s,%s,%s,%s)",
        (session['user_id'], game_name, score, stars), commit=True
    )
    return jsonify({'status': 'ok'})

@app.route('/student/progress')
@role_required('student')
def student_progress():
    sid = session['user_id']
    grades = query_db("""
        SELECT h.title, h.homework_type, h.class_level, s.marks, h.max_marks,
               s.grade, s.feedback, s.graded_at
        FROM submissions s JOIN homework h ON s.homework_id=h.id
        WHERE s.student_id=%s AND s.marks IS NOT NULL
        ORDER BY s.graded_at DESC
    """, (sid,))
    weekly = query_db("""
        SELECT wp.*, u.name as teacher_name
        FROM weekly_progress wp JOIN users u ON wp.teacher_id=u.id
        WHERE wp.student_id=%s ORDER BY wp.year DESC, wp.week_number DESC LIMIT 12
    """, (sid,))
    overall_avg = query_db("""
        SELECT ROUND(AVG(s.marks/h.max_marks*100),1) as avg
        FROM submissions s JOIN homework h ON s.homework_id=h.id
        WHERE s.student_id=%s AND s.marks IS NOT NULL
    """, (sid,), one=True)['avg'] or 0
    game_stats = query_db("""
        SELECT game_name, MAX(score) as best, SUM(stars) as stars
        FROM game_scores WHERE student_id=%s GROUP BY game_name
    """, (sid,))
    return render_template('student/progress.html', grades=grades, weekly=weekly,
                           overall_avg=overall_avg, game_stats=game_stats)

# File serving
@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
@app.route('/test')
def test():
    return "Flask is working!"
# ─────────────────────────────────────────────
# DB Init route (run once)
# ─────────────────────────────────────────────
@app.route('/init-db')
def init_db():
    try:
        conn = mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            port=app.config['MYSQL_PORT'],
            charset='utf8mb4'
        )
        cur = conn.cursor()
        with open('schema.sql', 'r') as f:
            sql = f.read()
        for stmt in sql.split(';'):
            stmt = stmt.strip()
            if stmt:
                try: cur.execute(stmt)
                except: pass
        conn.commit()
        # Create default admin
        pw = generate_password_hash('admin123')
        cur.execute("UPDATE users SET password_hash=%s WHERE email='admin@playschool.com'", (pw,))
        conn.commit()
        cur.close(); conn.close()
        return '<h2 style="font-family:sans-serif;color:green">✅ Database initialized! Default admin: admin@playschool.com / admin123 — <a href="/login">Login now</a></h2>'
    except Exception as e:
        return f'<h2 style="color:red">❌ Error: {e}</h2>'

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
