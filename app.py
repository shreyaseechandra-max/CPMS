
import os
import sqlite3
from datetime import date
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, session, url_for, flash
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "change-this-to-a-long-random-secret"
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "students.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_table():

    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            department TEXT NOT NULL,
            cgpa REAL NOT NULL,
            phone TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            job_role TEXT NOT NULL,
            package REAL NOT NULL,
            eligibility_cgpa REAL NOT NULL,
            location TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS placement_drives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            job_title TEXT NOT NULL,
            job_description TEXT,
            package REAL NOT NULL,
            eligibility_cgpa REAL NOT NULL,
            drive_date TEXT NOT NULL,
            application_deadline TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            drive_id INTEGER NOT NULL,
            application_date TEXT NOT NULL,
            status TEXT DEFAULT 'Applied'
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            student_id INTEGER
        )
    """)

    # Migration for an existing users table
    columns = conn.execute(
        "PRAGMA table_info(users)"
    ).fetchall()

    column_names = [column["name"] for column in columns]

    if "student_id" not in column_names:
        conn.execute(
            "ALTER TABLE users ADD COLUMN student_id INTEGER"
        )

    conn.commit()
    conn.close()


# ==========================================
# LOGIN PROTECTION
# ==========================================

def login_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        return func(*args, **kwargs)

    return wrapper


def admin_required(func):

    @wraps(func)
    @login_required
    def wrapper(*args, **kwargs):

        if session.get("role") != "admin":
            return "Access Denied: Admin only", 403

        return func(*args, **kwargs)

    return wrapper


def student_required(func):

    @wraps(func)
    @login_required
    def wrapper(*args, **kwargs):

        if session.get("role") != "student":
            return "Access Denied: Student only", 403

        return func(*args, **kwargs)

    return wrapper


# ==========================================
# FIRST-TIME ADMIN REGISTRATION
# ==========================================

@app.route("/setup_admin", methods=["GET", "POST"])
def setup_admin():

    conn = get_db_connection()

    user_count = conn.execute(
    "SELECT COUNT(*) FROM users WHERE role = 'admin'"
).fetchone()[0]

    conn.close()

    if user_count > 0:
        return redirect(url_for("admin_login"))

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        if not username or len(password) < 8:
            flash("Username is required and password must contain at least 8 characters.")
            return redirect(url_for("setup_admin"))

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO users (username, password, role)
                VALUES (?, ?, 'admin')
            """, (
                username,
                generate_password_hash(password)
            ))

            conn.commit()
            flash("Admin account created successfully!")

        except sqlite3.IntegrityError:
            flash("Username already exists.")

        finally:
            conn.close()

        return redirect(url_for("admin_login"))

    return render_template("setup_admin.html")

@app.route('/reset_live_admin', methods=['GET', 'POST'])
def reset_live_admin():
    if request.method == 'POST':
        reset_key = request.form['reset_key']
        username = request.form['username'].strip()
        password = request.form['password']

        if reset_key != os.environ.get('ADMIN_RESET_KEY'):
            return "Invalid reset key!"

        conn = get_db_connection()
        users = conn.execute(
    "SELECT id, username, role FROM users"
).fetchall()

print("LIVE USERS:", [dict(user) for user in users])

        hashed_password = generate_password_hash(password)

        cursor = conn.execute(
            """UPDATE users
               SET username = ?, password = ?
               WHERE role = 'admin'""",
            (username, hashed_password)
        )

        updated_count = cursor.rowcount

        conn.commit()
        conn.close()

        return f"Admin records updated: {updated_count}"

    return render_template('reset_live_admin.html')
# ==========================================
# STUDENT REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"].strip()
        email = request.form["email"].strip()
        department = request.form["department"].strip()
        phone = request.form.get("phone", "").strip()
        username = request.form["username"].strip()
        password = request.form["password"]

        try:
            cgpa = float(request.form["cgpa"])

            if not 0 <= cgpa <= 10:
                raise ValueError

        except ValueError:
            flash("Please enter a valid CGPA between 0 and 10.")
            return redirect(url_for("register"))

        if not all([name, email, department, username]):
            flash("Please fill all required fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        conn = get_db_connection()

        try:

            cursor = conn.execute("""
                INSERT INTO students
                (name, email, department, cgpa, phone)
                VALUES (?, ?, ?, ?, ?)
            """, (
                name, email, department, cgpa, phone
            ))

            student_id = cursor.lastrowid

            conn.execute("""
                INSERT INTO users
                (username, password, role, student_id)
                VALUES (?, ?, 'student', ?)
            """, (
                username,
                generate_password_hash(password),
                student_id
            ))

            conn.commit()
            flash("Registration successful! Please login.")

        except sqlite3.IntegrityError:
            conn.rollback()
            flash("Username already exists. Choose another username.")

        finally:
            conn.close()

        return redirect(url_for("student_login"))

    return render_template("register.html")


# ==========================================
# LOGIN SELECTION
# ==========================================

@app.route("/login")
def login():

    if session.get("role") == "admin":
        return redirect(url_for("home"))

    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))

    return render_template("login_choice.html")


# ==========================================
# ADMIN LOGIN
# ==========================================

@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ? AND role = 'admin'
        """, (username,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = "admin"

            return redirect(url_for("home"))

        flash("Invalid admin username or password!")

    return render_template("admin_login.html")


# ==========================================
# STUDENT LOGIN
# ==========================================

@app.route("/student_login", methods=["GET", "POST"])
def student_login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ? AND role = 'student'
        """, (username,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = "student"
            session["student_id"] = user["student_id"]

            return redirect(url_for("student_dashboard"))

        flash("Invalid student username or password!")

    return render_template("student_login.html")


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ==========================================
# ADMIN DASHBOARD
# ==========================================

@app.route("/")
@admin_required
def home():

    return render_template("dashboard.html")


# ==========================================
# STUDENT DASHBOARD
# ==========================================

@app.route("/student_dashboard")
@student_required
def student_dashboard():

    conn = get_db_connection()

    student = conn.execute("""
        SELECT * FROM students WHERE id = ?
    """, (session["student_id"],)).fetchone()

    applications = conn.execute("""
        SELECT applications.*,
               placement_drives.job_title,
               companies.company_name
        FROM applications
        JOIN placement_drives
        ON applications.drive_id = placement_drives.id
        JOIN companies
        ON placement_drives.company_id = companies.id
        WHERE applications.student_id = ?
        ORDER BY applications.id DESC
    """, (session["student_id"],)).fetchall()

    conn.close()

    return render_template(
        "student_dashboard.html",
        student=student,
        applications=applications
    )


# ==========================================
# ADMIN: VIEW AND ADD STUDENTS
# ==========================================

@app.route("/students", methods=["GET", "POST"])
@admin_required
def students():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        department = request.form["department"]
        cgpa = request.form["cgpa"]
        phone = request.form["phone"]

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO students
            (name, email, department, cgpa, phone)
            VALUES (?, ?, ?, ?, ?)
        """, (name, email, department, cgpa, phone))

        conn.commit()
        conn.close()

        return redirect(url_for("students"))

    conn = get_db_connection()

    search = request.args.get("search", "")

    student_list = conn.execute("""
        SELECT * FROM students
        WHERE name LIKE ?
        OR email LIKE ?
        OR department LIKE ?
        ORDER BY id DESC
    """, (
        "%" + search + "%",
        "%" + search + "%",
        "%" + search + "%"
    )).fetchall()

    conn.close()

    return render_template(
        "students.html",
        students=student_list
    )


# ==========================================
# ADMIN: COMPANIES
# ==========================================

@app.route("/companies", methods=["GET", "POST"])
@admin_required
def companies():

    if request.method == "POST":

        company_name = request.form["company_name"]
        job_role = request.form["job_role"]
        package = request.form["package"]
        eligibility_cgpa = request.form["eligibility_cgpa"]
        location = request.form["location"]

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO companies
            (company_name, job_role, package,
             eligibility_cgpa, location)
            VALUES (?, ?, ?, ?, ?)
        """, (
            company_name, job_role, package,
            eligibility_cgpa, location
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("companies"))

    conn = get_db_connection()

    search = request.args.get("search", "")

    company_list = conn.execute("""
        SELECT * FROM companies
        WHERE company_name LIKE ?
        OR job_role LIKE ?
        OR location LIKE ?
        ORDER BY id DESC
    """, (
        "%" + search + "%",
        "%" + search + "%",
        "%" + search + "%"
    )).fetchall()

    conn.close()

    return render_template(
        "companies.html",
        companies=company_list
    )


# ==========================================
# ADMIN: PLACEMENT DRIVES
# ==========================================

@app.route("/placement_drives", methods=["GET", "POST"])
@admin_required
def placement_drives():

    if request.method == "POST":

        company_id = request.form["company_id"]
        job_title = request.form["job_title"]
        job_description = request.form["job_description"]
        package = request.form["package"]
        eligibility_cgpa = request.form["eligibility_cgpa"]
        drive_date = request.form["drive_date"]
        application_deadline = request.form["application_deadline"]

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO placement_drives
            (company_id, job_title, job_description,
             package, eligibility_cgpa, drive_date,
             application_deadline)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            company_id, job_title, job_description,
            package, eligibility_cgpa, drive_date,
            application_deadline
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("placement_drives"))

    conn = get_db_connection()

    company_list = conn.execute(
        "SELECT * FROM companies ORDER BY company_name"
    ).fetchall()

    drive_list = conn.execute("""
        SELECT placement_drives.*,
               companies.company_name
        FROM placement_drives
        JOIN companies
        ON placement_drives.company_id = companies.id
        ORDER BY placement_drives.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "placement_drives.html",
        companies=company_list,
        drives=drive_list
    )


# ==========================================
# ADMIN: EDIT STUDENT
# ==========================================

@app.route("/edit/<int:id>", methods=["GET", "POST"])
@admin_required
def edit_student(id):

    conn = get_db_connection()

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        department = request.form["department"]
        cgpa = request.form["cgpa"]
        phone = request.form["phone"]

        conn.execute("""
            UPDATE students
            SET name=?, email=?, department=?, cgpa=?, phone=?
            WHERE id=?
        """, (name, email, department, cgpa, phone, id))

        conn.commit()
        conn.close()

        return redirect(url_for("students"))

    student = conn.execute(
        "SELECT * FROM students WHERE id=?", (id,)
    ).fetchone()

    conn.close()

    if student is None:
        return "Student not found", 404

    return render_template("edit.html", student=student)


# ==========================================
# ADMIN: EDIT COMPANY
# ==========================================

@app.route("/edit_company/<int:id>", methods=["GET", "POST"])
@admin_required
def edit_company(id):

    conn = get_db_connection()

    if request.method == "POST":

        company_name = request.form["company_name"]
        job_role = request.form["job_role"]
        package = request.form["package"]
        eligibility_cgpa = request.form["eligibility_cgpa"]
        location = request.form["location"]

        conn.execute("""
            UPDATE companies
            SET company_name=?, job_role=?, package=?,
                eligibility_cgpa=?, location=?
            WHERE id=?
        """, (
            company_name, job_role, package,
            eligibility_cgpa, location, id
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("companies"))

    company = conn.execute(
        "SELECT * FROM companies WHERE id=?", (id,)
    ).fetchone()

    conn.close()

    if company is None:
        return "Company not found", 404

    return render_template(
        "edit_company.html",
        company=company
    )


# ==========================================
# ADMIN: DELETE COMPANY
# ==========================================

@app.route("/delete_company/<int:id>")
@admin_required
def delete_company(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM companies WHERE id=?", (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("companies"))


# ==========================================
# ADMIN: DELETE STUDENT
# ==========================================

@app.route("/delete/<int:id>")
@admin_required
def delete_student(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM students WHERE id=?", (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("students"))


# ==========================================
# ADMIN: EDIT PLACEMENT DRIVE
# ==========================================

@app.route("/edit_drive/<int:id>", methods=["GET", "POST"])
@admin_required
def edit_drive(id):

    conn = get_db_connection()

    if request.method == "POST":

        job_title = request.form["job_title"]
        job_description = request.form["job_description"]
        package = request.form["package"]
        eligibility_cgpa = request.form["eligibility_cgpa"]
        drive_date = request.form["drive_date"]
        application_deadline = request.form["application_deadline"]

        conn.execute("""
            UPDATE placement_drives
            SET job_title=?, job_description=?, package=?,
                eligibility_cgpa=?, drive_date=?,
                application_deadline=?
            WHERE id=?
        """, (
            job_title, job_description, package,
            eligibility_cgpa, drive_date,
            application_deadline, id
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("placement_drives"))

    drive = conn.execute(
        "SELECT * FROM placement_drives WHERE id=?", (id,)
    ).fetchone()

    conn.close()

    if drive is None:
        return "Placement drive not found", 404

    return render_template("edit_drive.html", drive=drive)


# ==========================================
# ADMIN: DELETE PLACEMENT DRIVE
# ==========================================

@app.route("/delete_drive/<int:id>")
@admin_required
def delete_drive(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM placement_drives WHERE id=?", (id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("placement_drives"))


# ==========================================
# STUDENT: VIEW ELIGIBLE PLACEMENT DRIVES
# ==========================================

@app.route("/available_drives")
@student_required
def available_drives():

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (session["student_id"],)
    ).fetchone()

    if student is None:
        conn.close()
        return "Student profile not found", 404

    drives = conn.execute("""
        SELECT placement_drives.*,
               companies.company_name
        FROM placement_drives
        JOIN companies
        ON placement_drives.company_id = companies.id
        WHERE placement_drives.eligibility_cgpa <= ?
        AND placement_drives.application_deadline >= ?
        ORDER BY placement_drives.drive_date
    """, (
        student["cgpa"],
        date.today().isoformat()
    )).fetchall()

    conn.close()

    return render_template(
        "available_drives.html",
        drives=drives
    )


# ==========================================
# STUDENT: APPLY FOR PLACEMENT
# ==========================================

@app.route("/apply/<int:drive_id>", methods=["POST"])
@student_required
def apply_for_drive(drive_id):

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (session["student_id"],)
    ).fetchone()

    drive = conn.execute(
        "SELECT * FROM placement_drives WHERE id = ?",
        (drive_id,)
    ).fetchone()

    if student is None or drive is None:
        conn.close()
        return "Student or placement drive not found", 404

    if student["cgpa"] < drive["eligibility_cgpa"]:
        conn.close()
        flash("You are not eligible for this placement drive.")
        return redirect(url_for("available_drives"))

    if drive["application_deadline"] < date.today().isoformat():
        conn.close()
        flash("Application deadline has expired.")
        return redirect(url_for("available_drives"))

    existing = conn.execute("""
        SELECT * FROM applications
        WHERE student_id = ? AND drive_id = ?
    """, (
        session["student_id"], drive_id
    )).fetchone()

    if existing:
        flash("You have already applied for this drive.")

    else:
        conn.execute("""
            INSERT INTO applications
            (student_id, drive_id, application_date, status)
            VALUES (?, ?, ?, 'Applied')
        """, (
            session["student_id"],
            drive_id,
            date.today().isoformat()
        ))

        conn.commit()
        flash("Application submitted successfully!")

    conn.close()

    return redirect(url_for("available_drives"))


# ==========================================
# ADMIN: APPLICATION MANAGEMENT
# ==========================================

@app.route("/applications", methods=["GET", "POST"])
@admin_required
def applications():

    message = ""

    conn = get_db_connection()

    if request.method == "POST":

        student_id = request.form["student_id"]
        drive_id = request.form["drive_id"]

        student = conn.execute(
            "SELECT * FROM students WHERE id=?",
            (student_id,)
        ).fetchone()

        drive = conn.execute(
            "SELECT * FROM placement_drives WHERE id=?",
            (drive_id,)
        ).fetchone()

        if student is None:
            message = "Invalid Student ID!"

        elif drive is None:
            message = "Invalid Placement Drive ID!"

        elif student["cgpa"] < drive["eligibility_cgpa"]:
            message = "Student is not eligible for this drive."

        elif drive["application_deadline"] < date.today().isoformat():
            message = "Application deadline has expired!"

        else:
            existing = conn.execute("""
                SELECT * FROM applications
                WHERE student_id=? AND drive_id=?
            """, (student_id, drive_id)).fetchone()

            if existing:
                message = "Student has already applied!"

            else:
                conn.execute("""
                    INSERT INTO applications
                    (student_id, drive_id, application_date, status)
                    VALUES (?, ?, ?, 'Applied')
                """, (
                    student_id,
                    drive_id,
                    date.today().isoformat()
                ))

                conn.commit()
                message = "Application submitted successfully!"

    student_list = conn.execute(
        "SELECT * FROM students ORDER BY id"
    ).fetchall()

    drive_list = conn.execute("""
        SELECT placement_drives.*, companies.company_name
        FROM placement_drives
        JOIN companies
        ON placement_drives.company_id = companies.id
        ORDER BY placement_drives.id DESC
    """).fetchall()

    application_list = conn.execute("""
        SELECT applications.*,
               students.name,
               placement_drives.job_title,
               companies.company_name
        FROM applications
        JOIN students
        ON applications.student_id = students.id
        JOIN placement_drives
        ON applications.drive_id = placement_drives.id
        JOIN companies
        ON placement_drives.company_id = companies.id
        ORDER BY applications.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "applications.html",
        students=student_list,
        drives=drive_list,
        applications=application_list,
        message=message
    )


# ==========================================
# ADMIN: UPDATE APPLICATION STATUS
# ==========================================

@app.route("/update_application/<int:id>", methods=["POST"])
@admin_required
def update_application(id):

    status = request.form["status"]

    allowed_statuses = [
        "Applied",
        "Shortlisted",
        "Selected",
        "Rejected"
    ]

    if status not in allowed_statuses:
        return "Invalid application status", 400

    conn = get_db_connection()

    conn.execute("""
        UPDATE applications
        SET status=?
        WHERE id=?
    """, (status, id))

    conn.commit()
    conn.close()

    return redirect(url_for("applications"))


# ==========================================
# ADMIN: PLACEMENT REPORTS
# ==========================================

@app.route("/reports")
@admin_required
def reports():

    conn = get_db_connection()

    total_students = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    total_companies = conn.execute(
        "SELECT COUNT(*) FROM companies"
    ).fetchone()[0]

    total_drives = conn.execute(
        "SELECT COUNT(*) FROM placement_drives"
    ).fetchone()[0]

    total_applications = conn.execute(
        "SELECT COUNT(*) FROM applications"
    ).fetchone()[0]

    total_selected = conn.execute("""
        SELECT COUNT(*) FROM applications
        WHERE status = 'Selected'
    """).fetchone()[0]

    selected_students = conn.execute("""
        SELECT students.name,
               students.department,
               students.cgpa,
               companies.company_name,
               placement_drives.job_title
        FROM applications
        JOIN students
        ON applications.student_id = students.id
        JOIN placement_drives
        ON applications.drive_id = placement_drives.id
        JOIN companies
        ON placement_drives.company_id = companies.id
        WHERE applications.status = 'Selected'
    """).fetchall()

    conn.close()

    return render_template(
        "reports.html",
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applications=total_applications,
        total_selected=total_selected,
        selected_students=selected_students
    )


# ==========================================
# START APPLICATION
# ==========================================

create_table()

if __name__ == "__main__":
    app.run(debug=False)
