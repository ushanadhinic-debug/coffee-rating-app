"""Coffee Rating Application - Flask + SQLite voting app.

GET  /items            -> all coffees, sorted by votes (highest first)
POST /items/<id>/vote  -> adds one vote and returns the updated item (404 if unknown)
"""
import os
import sqlite3

from flask import Flask, g, jsonify, render_template, request

COFFEES = ["Espresso", "Cappuccino", "Latte", "Flat White", "Americano", "Mocha"]


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(DATABASE=os.path.join(app.root_path, "coffee.db"))
    if test_config:
        app.config.update(test_config)

    # ---------- database helpers ----------
    def connect():
        conn = sqlite3.connect(app.config["DATABASE"], timeout=15)
        conn.row_factory = sqlite3.Row
        return conn

    def get_db():
        if "db" not in g:
            g.db = connect()
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        """Create the table and add the coffees only if the table is empty."""
        conn = connect()
        try:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS items (
                        id    INTEGER PRIMARY KEY AUTOINCREMENT,
                        name  TEXT NOT NULL UNIQUE,
                        votes INTEGER NOT NULL DEFAULT 0
                    )
                    """
                )
                if conn.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 0:
                    conn.executemany(
                        "INSERT OR IGNORE INTO items (name) VALUES (?)",
                        [(name,) for name in COFFEES],
                    )
        finally:
            conn.close()

    init_db()

    # ---------- routes ----------
    @app.route("/")
    def home():
        return render_template("home.html")

    @app.route("/items", methods=["GET"])
    def list_items():
        rows = get_db().execute(
            "SELECT id, name, votes FROM items ORDER BY votes DESC, id ASC"
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    @app.route("/items/<int:item_id>/vote", methods=["POST"])
    def vote(item_id):
        db = get_db()
        with db:  # one transaction: the increment and the read-back
            # The increment happens inside SQL, so fast repeated clicks
            # (even from several users at once) are all counted.
            cur = db.execute(
                "UPDATE items SET votes = votes + 1 WHERE id = ?", (item_id,)
            )
            row = None
            if cur.rowcount:
                row = db.execute(
                    "SELECT id, name, votes FROM items WHERE id = ?", (item_id,)
                ).fetchone()
        if row is None:
            return jsonify({"error": "Item not found."}), 404
        return jsonify(dict(row)), 200

    # ---------- JSON errors for the API ----------
    @app.errorhandler(404)
    def not_found(err):
        if request.path.startswith("/items"):
            return jsonify({"error": "Item not found."}), 404
        return err

    @app.errorhandler(405)
    def method_not_allowed(err):
        if request.path.startswith("/items"):
            return jsonify({"error": "Method not allowed."}), 405
        return err

    @app.after_request
    def add_security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
