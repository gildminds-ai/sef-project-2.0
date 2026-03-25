import os

if not os.path.exists('static/uploads'):
    os.makedirs('static/uploads')

from flask import Flask, render_template, request, redirect, session
import sqlite3, os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect('users.db')
    cur = conn.cursor()

    cur.execute("CREATE TABLE IF NOT EXISTS users (username TEXT, password TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS requests (name TEXT, problem TEXT, amount TEXT, priority TEXT)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            amount TEXT,
            screenshot TEXT,
            status TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------- HOME ----------------
@app.route('/')
def home():
    if 'user' in session:
        return render_template('dashboard.html')
    return render_template('welcome.html')

# ---------------- SIGNUP ----------------
@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        conn = sqlite3.connect('users.db')
        conn.execute("INSERT INTO users VALUES (?,?)",(u,p))
        conn.commit()
        conn.close()

        return redirect('/login_user')
    return render_template('signup.html')

# ---------------- USER LOGIN ----------------
@app.route('/login_user', methods=['GET','POST'])
def login_user():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        conn = sqlite3.connect('users.db')
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=? AND password=?",(u,p))
        user = cur.fetchone()
        conn.close()

        if user:
            session['user'] = u
            return redirect('/')
        return "Invalid Login"

    return render_template('login_user.html')

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ---------------- REQUEST FORM ----------------
@app.route('/request')
def request_page():
    return render_template('index.html')

@app.route('/submit', methods=['POST'])
def submit():
    name = request.form['name']
    problem = request.form['problem']
    amount = request.form['amount']

    priority = "HIGH" if "emergency" in problem.lower() else "NORMAL"

    conn = sqlite3.connect('users.db')
    conn.execute("INSERT INTO requests VALUES (?,?,?,?)",(name,problem,amount,priority))
    conn.commit()
    conn.close()

    return redirect('/')

# ---------------- VIEW REQUESTS (ADMIN) ----------------
@app.route('/requests')
def view_requests():
    conn = sqlite3.connect('users.db')
    data = conn.execute("SELECT * FROM requests").fetchall()
    conn.close()

    return render_template('requests.html', data=data)

# ---------------- PAYMENT ----------------
@app.route('/payment')
def payment():
    return render_template('payment_confirm.html', user=session['user'])

@app.route('/payment_details', methods=['POST'])
def payment_details():
    session['amount'] = request.form['amount']
    return render_template('payment_details.html', amount=session['amount'])

@app.route('/payment_submit', methods=['POST'])
def payment_submit():
    file = request.files['screenshot']
    filename = secure_filename(file.filename)

    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(path)

    conn = sqlite3.connect('users.db')
    conn.execute(
        "INSERT INTO payments (username,amount,screenshot,status) VALUES (?,?,?,?)",
        (session['user'], session['amount'], filename, "Pending")
    )
    conn.commit()
    conn.close()

    return render_template('payment_success.html', user=session['user'], amount=session['amount'])

# ---------------- USER PAYMENT STATUS ----------------
@app.route('/my_payments')
def my_payments():
    conn = sqlite3.connect('users.db')
    cur = conn.cursor()
    cur.execute("SELECT amount, status FROM payments WHERE username=?", (session['user'],))
    data = cur.fetchall()
    conn.close()

    return render_template('my_payments.html', data=data)

# ---------------- ADMIN LOGIN ----------------
@app.route('/login', methods=['GET','POST'])
def admin():
    if request.method == 'POST':
        if request.form['username']=="nithin" and request.form['password']=="nithin123":
            return redirect('/admin_dashboard')
        return "Invalid Admin"
    return render_template('login.html')

# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin_dashboard')
def admin_dashboard():
    return '''
    <h2>Admin Panel</h2>
    <a href="/requests">View Requests</a><br><br>
    <a href="/admin_payments">View Payments</a>
    '''

# ---------------- ADMIN VIEW PAYMENTS ----------------
@app.route('/admin_payments')
def admin_payments():
    conn = sqlite3.connect('users.db')
    data = conn.execute("SELECT * FROM payments").fetchall()
    conn.close()

    return render_template('admin_payments.html', data=data)

# ---------------- APPROVE ----------------
@app.route('/approve/<int:id>')
def approve(id):
    conn = sqlite3.connect('users.db')
    conn.execute("UPDATE payments SET status='Approved' WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/admin_payments')

# ---------------- REJECT ----------------
@app.route('/reject/<int:id>')
def reject(id):
    conn = sqlite3.connect('users.db')
    conn.execute("UPDATE payments SET status='Rejected' WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/admin_payments')

# ---------------- RUN ----------------
if __name__ == '__main__':
    app.run(debug=True)