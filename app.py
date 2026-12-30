
"""Flask routes for the Library Management System."""
import os
from datetime import date, timedelta

from flask import Flask, flash, redirect, render_template, request, url_for

import database

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")


def show_home(status_code=200, query="", category=""):
    if query:
        books = database.search_books(query, category or None)
    else:
        books = database.get_all_books(category or None)

    stats = database.get_stats()

    return render_template(
        "index.html",
        books=books,
        stats=stats,
        query=query,
        category=category,
        categories=database.CATEGORIES,
        today=date.today().isoformat(),
    ), status_code


@app.route("/")
def index():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    if category and category not in database.CATEGORIES:
        category = ""

    return show_home(query=query, category=category)


@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    category = request.form.get("category", "Other").strip()

    if not title or not author:
        flash("Title and author are both required.", "error")
        return show_home(400)

    if category not in database.CATEGORIES:
        flash("Please select a valid book category.", "error")
        return show_home(400)

    database.add_book(title, author, category)
    flash(f'Book "{title}" added.', "success")
    return redirect(url_for("index"))


@app.route("/delete/<int:book_id>", methods=["POST"])
def delete(book_id):
    if not database.delete_book(book_id):
        flash("Only available books can be deleted. Return the book first.", "error")
        return show_home(400)

    flash("Book deleted.", "success")
    return redirect(url_for("index"))


@app.route("/issue/<int:book_id>", methods=["POST"])
def issue(book_id):
    borrower = request.form.get("borrower", "").strip()
    due_date = request.form.get("due_date", "").strip()

    if not borrower:
        flash("Borrower name is required to issue a book.", "error")
        return show_home(400)

    # Keep compatibility with existing forms and automated tests.
    if not due_date:
        due_date = (date.today() + timedelta(days=14)).isoformat()

    try:
        parsed_due_date = date.fromisoformat(due_date)
    except ValueError:
        flash("Invalid due date.", "error")
        return show_home(400)

    if parsed_due_date < date.today():
        flash("Due date cannot be in the past.", "error")
        return show_home(400)

    if not database.issue_book(book_id, borrower, due_date):
        flash("This book is already issued.", "error")
        return show_home(400)

    flash(f"Book issued to {borrower}.", "success")
    return redirect(url_for("index"))


@app.route("/return/<int:book_id>", methods=["POST"])
def return_book(book_id):
    if not database.return_book(book_id):
        flash("This book is not issued.", "error")
        return show_home(400)

    flash("Book returned.", "success")
    return redirect(url_for("index"))


database.init_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
