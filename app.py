"""簡易待辦事項 API - Flask 版本"""
from flask import Flask, request, jsonify
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "todos.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            priority TEXT DEFAULT 'medium',
            due_date TEXT,
            done BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS todo_tags (
            todo_id INTEGER,
            tag_id INTEGER,
            PRIMARY KEY (todo_id, tag_id),
            FOREIGN KEY (todo_id) REFERENCES todos(id),
            FOREIGN KEY (tag_id) REFERENCES tags(id)
        )
    """)
    conn.commit()
    conn.close()


@app.route("/todos", methods=["GET"])
def list_todos():
    conn = get_db()
    status = request.args.get("status")
    priority = request.args.get("priority")
    query = "SELECT * FROM todos WHERE 1=1"
    params = []
    if status == "done":
        query += " AND done = 1"
    elif status == "pending":
        query += " AND done = 0"
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    query += " ORDER BY created_at DESC"
    todos = conn.execute(query, params).fetchall()
    result = []
    for t in todos:
        todo_dict = dict(t)
        tags = conn.execute("""
            SELECT tags.name FROM tags
            JOIN todo_tags ON tags.id = todo_tags.tag_id
            WHERE todo_tags.todo_id = ?
        """, (t["id"],)).fetchall()
        todo_dict["tags"] = [tag["name"] for tag in tags]
        result.append(todo_dict)
    conn.close()
    return jsonify(result)


@app.route("/todos", methods=["POST"])
def create_todo():
    data = request.get_json()
    title = data.get("title")
    if not title:
        return jsonify({"error": "title is required"}), 400
    description = data.get("description", "")
    priority = data.get("priority", "medium")
    due_date = data.get("due_date")
    tags = data.get("tags", [])
    if priority not in ("low", "medium", "high"):
        return jsonify({"error": "priority must be low, medium, or high"}), 400
    if due_date:
        try:
            datetime.strptime(due_date, "%Y-%m-%d")
        except ValueError:
            return jsonify({"error": "due_date must be YYYY-MM-DD format"}), 400
    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO todos (title, description, priority, due_date) VALUES (?, ?, ?, ?)",
        (title, description, priority, due_date)
    )
    todo_id = cursor.lastrowid
    for tag_name in tags:
        conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag_name,))
        tag = conn.execute("SELECT id FROM tags WHERE name = ?", (tag_name,)).fetchone()
        conn.execute("INSERT INTO todo_tags (todo_id, tag_id) VALUES (?, ?)", (todo_id, tag["id"]))
    conn.commit()
    todo = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    conn.close()
    return jsonify(dict(todo)), 201


@app.route("/todos/<int:todo_id>", methods=["PUT"])
def update_todo(todo_id):
    data = request.get_json()
    conn = get_db()
    todo = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    if not todo:
        return jsonify({"error": "not found"}), 404
    title = data.get("title", todo["title"])
    done = data.get("done", todo["done"])
    description = data.get("description", todo["description"])
    priority = data.get("priority", todo["priority"])
    due_date = data.get("due_date", todo["due_date"])
    conn.execute(
        "UPDATE todos SET title=?, done=?, description=?, priority=?, due_date=?, updated_at=? WHERE id=?",
        (title, done, description, priority, due_date, datetime.now().isoformat(), todo_id)
    )
    conn.commit()
    updated = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    conn.close()
    return jsonify(dict(updated))


@app.route("/todos/<int:todo_id>", methods=["DELETE"])
def delete_todo(todo_id):
    conn = get_db()
    todo = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    if not todo:
        return jsonify({"error": "not found"}), 404
    conn.execute("DELETE FROM todo_tags WHERE todo_id = ?", (todo_id,))
    conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return "", 204


@app.route("/todos/search", methods=["GET"])
def search_todos():
    keyword = request.args.get("q", "")
    conn = get_db()
    todos = conn.execute(
        "SELECT * FROM todos WHERE title LIKE ? OR description LIKE ?",
        (f"%{keyword}%", f"%{keyword}%")
    ).fetchall()
    conn.close()
    return jsonify([dict(t) for t in todos])


@app.route("/todos/stats", methods=["GET"])
def todo_stats():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) as c FROM todos").fetchone()["c"]
    done = conn.execute("SELECT COUNT(*) as c FROM todos WHERE done = 1").fetchone()["c"]
    by_priority = conn.execute(
        "SELECT priority, COUNT(*) as c FROM todos GROUP BY priority"
    ).fetchall()
    conn.close()
    return jsonify({
        "total": total,
        "done": done,
        "pending": total - done,
        "by_priority": {r["priority"]: r["c"] for r in by_priority}
    })


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
