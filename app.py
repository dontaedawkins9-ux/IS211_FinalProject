from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(32))

def get_db():
    conn = sqlite3.connect("blog.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            content TEXT NOT NULL,
            published_date DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect("/login")
        return func(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    conn = get_db()
    posts = conn.execute(
        "SELECT * FROM posts ORDER BY published_date DESC, id DESC"
    ).fetchall()
    conn.close()
    return render_template("index.html", posts=posts)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if (request.form["username"] == "admin"
                and request.form["password"] == os.environ.get("BLOG_PASSWORD", "blog123")):
            session["logged_in"] = True
            return redirect("/dashboard")
        error = "Invalid username or password"
    return render_template("login.html", error=error)

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    posts = conn.execute(
        "SELECT * FROM posts ORDER BY published_date DESC, id DESC"
    ).fetchall()
    conn.close()
    return render_template("dashboard.html", posts=posts)

@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            "INSERT INTO posts (title, author, content) VALUES (?, ?, ?)",
            (request.form["title"], request.form["author"],
             request.form["content"])
        )
        conn.commit()
        conn.close()
        return redirect("/dashboard")
    return render_template("add.html")

@app.route("/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit(id):
    conn = get_db()
    if request.method == "POST":
        conn.execute(
            "UPDATE posts SET title=?, author=?, content=? WHERE id=?",
            (request.form["title"], request.form["author"],
             request.form["content"], id)
        )
        conn.commit()
        conn.close()
        return redirect("/dashboard")
    post = conn.execute(
        "SELECT * FROM posts WHERE id=?", (id,)
    ).fetchone()
    conn.close()
    if post is None:
        return "Post not found", 404
    return render_template("edit.html", post=post)

@app.route("/delete/<int:id>", methods=["POST"])
@login_required
def delete(id):
    conn = get_db()
    conn.execute("DELETE FROM posts WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/dashboard")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

init_db()

if __name__ == "__main__":
    app.run()
