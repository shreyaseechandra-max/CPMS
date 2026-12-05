import os
from datetime import date
from flask import Flask, render_template, request, redirect
import sqlite3

app = Flask(__name__)

# Database connection
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "students.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
# Create student table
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

    # Create company table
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

    # Create placement drive table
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

    # Create application table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            drive_id INTEGER NOT NULL,
            application_date TEXT NOT NULL,
            status TEXT DEFAULT 'Applied'
        )
    """)


    conn.commit()
    conn.close()


# Home Dashboard
@app.route("/")
def home():
    return render_template("dashboard.html")


# View and add students
@app.route("/students", methods=["GET", "POST"])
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

        return redirect("/students")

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



@app.route("/companies", methods=["GET", "POST"])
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
            company_name,
            job_role,
            package,
            eligibility_cgpa,
            location
        ))

        conn.commit()
        conn.close()

        return redirect("/companies")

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


# View and add placement drives
@app.route("/placement_drives", methods=["GET", "POST"])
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
            company_id,
            job_title,
            job_description,
            package,
            eligibility_cgpa,
            drive_date,
            application_deadline
        ))

        conn.commit()
        conn.close()

        return redirect("/placement_drives")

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

# Edit student
@app.route("/edit/<int:id>", methods=["GET", "POST"])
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

        return redirect("/students")

    student = conn.execute(
        "SELECT * FROM students WHERE id=?", (id,)
    ).fetchone()

    conn.close()

    if student is None:
        return "Student not found", 404

    return render_template("edit.html", student=student)


# Edit company
@app.route("/edit_company/<int:id>", methods=["GET", "POST"])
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
            company_name,
            job_role,
            package,
            eligibility_cgpa,
            location,
            id
        ))

        conn.commit()
        conn.close()

        return redirect("/companies")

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


# Delete company
@app.route("/delete_company/<int:id>")
def delete_company(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM companies WHERE id = ?", (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/companies")

# Delete student
@app.route("/delete/<int:id>")
def delete_student(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM students WHERE id = ?", (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/students")


# Edit Placement Drive
@app.route("/edit_drive/<int:id>", methods=["GET", "POST"])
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
            job_title,
            job_description,
            package,
            eligibility_cgpa,
            drive_date,
            application_deadline,
            id
        ))

        conn.commit()
        conn.close()
        return redirect("/placement_drives")

    drive = conn.execute(
        "SELECT * FROM placement_drives WHERE id=?", (id,)
    ).fetchone()

    conn.close()

    if drive is None:
        return "Placement drive not found", 404

    return render_template("edit_drive.html", drive=drive)


# Delete Placement Drive
@app.route("/delete_drive/<int:id>")
def delete_drive(id):
    conn = get_db_connection()

    conn.execute(
        "DELETE FROM placement_drives WHERE id=?", (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/placement_drives")


# Placement Application Management
@app.route("/applications", methods=["GET", "POST"])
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
            message = "Sorry! You are not eligible for this placement drive."

        elif drive["application_deadline"] < date.today().isoformat():
            message = "Application deadline has expired!"

        else:
            existing = conn.execute("""
                SELECT * FROM applications
                WHERE student_id=? AND drive_id=?
            """, (student_id, drive_id)).fetchone()

            if existing:
                message = "You have already applied for this drive!"

            else:
                conn.execute("""
                    INSERT INTO applications
                    (student_id, drive_id, application_date, status)
                    VALUES (?, ?, ?, ?)
                """, (
                    student_id,
                    drive_id,
                    date.today().isoformat(),
                    "Applied"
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


# Update Application Status
@app.route("/update_application/<int:id>", methods=["POST"])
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

    return redirect("/applications")


# Placement Reports
@app.route("/reports")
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
        SELECT COUNT(*)
        FROM applications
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


# Create database tables when the application starts
create_table()

if __name__ == "__main__":
    app.run(debug=False)