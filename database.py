
"""All SQLite code for the Library Management System lives here."""
import os
import sqlite3
from datetime import date, timedelta


CATEGORIES = [
    "Fiction",
    "Science",
    "History",
    "Technology",
    "Education",
    "Biography",
    "Other",
]


def get_db_path():
    return os.environ.get("DB_PATH", "library.db")


def get_connection():
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Available',
            borrower TEXT,
            category TEXT NOT NULL DEFAULT 'Other',
            issue_date TEXT,
            due_date TEXT
        )
    """)

    columns = [
        row["name"]
        for row in conn.execute("PRAGMA table_info(books)")
    ]

    migrations = {
        "borrower": "ALTER TABLE books ADD COLUMN borrower TEXT",
        "category": "ALTER TABLE books ADD COLUMN category TEXT NOT NULL DEFAULT 'Other'",
        "issue_date": "ALTER TABLE books ADD COLUMN issue_date TEXT",
        "due_date": "ALTER TABLE books ADD COLUMN due_date TEXT",
    }

    for column, sql in migrations.items():
        if column not in columns:
            conn.execute(sql)

    conn.commit()
    conn.close()


def get_all_books(category=None):
    conn = get_connection()

    if category:
        books = conn.execute(
            "SELECT * FROM books WHERE category = ? ORDER BY id",
            (category,),
        ).fetchall()
    else:
        books = conn.execute(
            "SELECT * FROM books ORDER BY id"
        ).fetchall()

    conn.close()
    return books


def search_books(query, category=None):
    pattern = "%" + query.lower() + "%"
    conn = get_connection()

    if category:
        books = conn.execute("""
            SELECT * FROM books
            WHERE (LOWER(title) LIKE ? OR LOWER(author) LIKE ?)
            AND category = ?
            ORDER BY id
        """, (pattern, pattern, category)).fetchall()
    else:
        books = conn.execute("""
            SELECT * FROM books
            WHERE LOWER(title) LIKE ? OR LOWER(author) LIKE ?
            ORDER BY id
        """, (pattern, pattern)).fetchall()

    conn.close()
    return books


def get_stats():
    conn = get_connection()

    total = conn.execute(
        "SELECT COUNT(*) FROM books"
    ).fetchone()[0]

    available = conn.execute(
        "SELECT COUNT(*) FROM books WHERE status = ?",
        ("Available",),
    ).fetchone()[0]

    conn.close()

    return {
        "total": total,
        "available": available,
        "issued": total - available,
    }


def add_book(title, author, category="Other"):
    conn = get_connection()

    conn.execute(
        "INSERT INTO books (title, author, category) VALUES (?, ?, ?)",
        (title, author, category),
    )

    conn.commit()
    conn.close()


def delete_book(book_id):
    conn = get_connection()

    cursor = conn.execute(
        "DELETE FROM books WHERE id = ? AND status = ?",
        (book_id, "Available"),
    )

    conn.commit()
    conn.close()

    return cursor.rowcount == 1


def issue_book(book_id, borrower, due_date=None):
    if due_date is None:
        due_date = (date.today() + timedelta(days=14)).isoformat()

    conn = get_connection()

    cursor = conn.execute("""
        UPDATE books
        SET status = ?, borrower = ?, issue_date = ?, due_date = ?
        WHERE id = ? AND status = ?
    """, (
        "Issued",
        borrower,
        date.today().isoformat(),
        due_date,
        book_id,
        "Available",
    ))

    conn.commit()
    conn.close()

    return cursor.rowcount == 1


def return_book(book_id):
    conn = get_connection()

    cursor = conn.execute("""
        UPDATE books
        SET status = ?, borrower = NULL,
            issue_date = NULL, due_date = NULL
        WHERE id = ? AND status = ?
    """, ("Available", book_id, "Issued"))

    conn.commit()
    conn.close()

    return cursor.rowcount == 1
