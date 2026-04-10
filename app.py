from flask import Flask, request, render_template, redirect, url_for
import mysql.connector
import re

app = Flask(__name__)

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'admin123',
    'database': 'project',
}

def get_db_connection():
    try:
        return mysql.connector.connect(**db_config)
    except mysql.connector.Error as err:
        print("DB Error:", err)
        return None

def is_valid_email(email):
    return re.fullmatch(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z]{3,}\.(com|org|in|co\.in)$', email)

# HOME
@app.route('/')
def home():
    conn = get_db_connection()
    total = deleted = roles = 0
    if conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT COUNT(*) as c FROM users"); total = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) as c FROM deleted_users"); deleted = cur.fetchone()['c']
        cur.execute("SELECT COUNT(DISTINCT role) as c FROM users"); roles = cur.fetchone()['c']
        conn.close()
    return render_template('home.html', total=total, deleted=deleted, roles=roles)

# VIEW USERS
@app.route('/users')
def users():
    conn = get_db_connection()
    data = []
    if conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users ORDER BY id")
        data = cur.fetchall()
        conn.close()
    return render_template('users.html', users=data)

# CREATE
@app.route('/create', methods=['GET', 'POST'])
def create():
    msg, kind = '', ''
    if request.method == 'POST':
        name  = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        role  = request.form.get('role', '').strip()
        if not name or not email or not role:
            msg, kind = 'Please fill in all fields.', 'error'
        elif not is_valid_email(email):
            msg, kind = 'Invalid email format.', 'error'
        else:
            conn = get_db_connection()
            if conn:
                cur = conn.cursor()
                cur.execute("SELECT id FROM users WHERE email=%s", (email,))
                if cur.fetchone():
                    msg, kind = 'Email already exists.', 'error'
                else:
                    cur.execute("INSERT INTO users (name,email,role) VALUES (%s,%s,%s)", (name, email, role))
                    conn.commit()
                    msg, kind = 'User created successfully!', 'success'
                conn.close()
    return render_template('create.html', msg=msg, kind=kind)

# UPDATE
@app.route('/update', methods=['GET', 'POST'])
def update():
    msg, kind = '', ''
    if request.method == 'POST':
        uid   = request.form.get('id', '').strip()
        name  = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        role  = request.form.get('role', '').strip()
        if not uid or not name or not email or not role:
            msg, kind = 'Please fill in all fields.', 'error'
        elif not is_valid_email(email):
            msg, kind = 'Invalid email format.', 'error'
        else:
            conn = get_db_connection()
            if conn:
                cur = conn.cursor()
                cur.execute("SELECT id FROM users WHERE id=%s", (uid,))
                if not cur.fetchone():
                    msg, kind = 'User ID not found.', 'error'
                else:
                    cur.execute("SELECT id FROM users WHERE email=%s AND id!=%s", (email, uid))
                    if cur.fetchone():
                        msg, kind = 'Email already in use.', 'error'
                    else:
                        cur.execute("UPDATE users SET name=%s,email=%s,role=%s WHERE id=%s", (name, email, role, uid))
                        conn.commit()
                        msg, kind = 'User updated successfully!', 'success'
                conn.close()
    return render_template('update.html', msg=msg, kind=kind)

# DELETE
@app.route('/delete', methods=['GET', 'POST'])
def delete():
    msg, kind = '', ''
    conn = get_db_connection()
    data = []
    if conn:
        cur = conn.cursor(dictionary=True)
        if request.method == 'POST':
            uid = request.form.get('id')
            cur.execute("SELECT * FROM users WHERE id=%s", (uid,))
            user = cur.fetchone()
            if user:
                cur.execute("INSERT INTO deleted_users (id,name,email,role) VALUES (%s,%s,%s,%s)",
                            (user['id'], user['name'], user['email'], user['role']))
                cur.execute("DELETE FROM users WHERE id=%s", (uid,))
                conn.commit()
                msg, kind = f"User '{user['name']}' deleted.", 'success'
            else:
                msg, kind = 'User ID not found.', 'error'
        cur.execute("SELECT * FROM users ORDER BY id")
        data = cur.fetchall()
        conn.close()
    return render_template('delete.html', users=data, msg=msg, kind=kind)

# HISTORY
@app.route('/history', methods=['GET', 'POST'])
def history():
    msg, kind = '', ''
    conn = get_db_connection()
    data = []
    if conn:
        cur = conn.cursor(dictionary=True)
        if request.method == 'POST':
            uid = request.form.get('id')
            cur.execute("SELECT * FROM deleted_users WHERE id=%s", (uid,))
            user = cur.fetchone()
            if user:
                cur.execute("SELECT id FROM users WHERE email=%s", (user['email'],))
                if cur.fetchone():
                    msg, kind = 'Email already exists — cannot restore.', 'error'
                else:
                    cur.execute("INSERT INTO users (id,name,email,role) VALUES (%s,%s,%s,%s)",
                                (user['id'], user['name'], user['email'], user['role']))
                    cur.execute("DELETE FROM deleted_users WHERE id=%s", (uid,))
                    conn.commit()
                    msg, kind = f"User '{user['name']}' restored!", 'success'
        cur.execute("SELECT * FROM deleted_users ORDER BY id")
        data = cur.fetchall()
        conn.close()
    return render_template('history.html', users=data, msg=msg, kind=kind)

    

if __name__ == "__main__":
    app.run(debug=True)
