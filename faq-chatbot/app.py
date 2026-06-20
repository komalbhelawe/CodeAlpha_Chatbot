import json
import os
import sqlite3
from datetime import datetime
from functools import lru_cache

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from models.similarity_model import SimilarityModel



BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(BASE_DIR, "database.db")
FAQ_JSON_PATH = os.path.join(DATA_DIR, "faqs.json")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS faqs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            user_text TEXT NOT NULL,
            bot_text TEXT NOT NULL,
            created_at TEXT NOT NULL,
            matched_faq_id INTEGER,
            similarity_score REAL,
            is_answered INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY(session_id) REFERENCES chat_sessions(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )

    conn.commit()
    conn.close()


def seed_faqs_if_empty():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) as c FROM faqs")
    row = cur.fetchone()
    if row and row["c"] > 0:
        conn.close()
        return

    with open(FAQ_JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    faqs = data.get("faqs", [])
    for item in faqs:
        q = (item.get("question") or "").strip()
        a = (item.get("answer") or "").strip()
        if q and a:
            cur.execute(
                "INSERT INTO faqs (question, answer) VALUES (?, ?)",
                (q, a),
            )

    conn.commit()
    conn.close()


init_db()
seed_faqs_if_empty()



@lru_cache(maxsize=1)
def get_model():
    return SimilarityModel(DB_PATH)


app = Flask(__name__, template_folder="templates", static_folder="static")


@app.route("/")
def home():
    
    from datetime import datetime
    return render_template("index.html", year=datetime.utcnow().year)


@app.route("/chatbot")
def chatbot_page():
    return render_template("chatbot.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.route("/api/contact", methods=["POST"])
def api_contact():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip()
    message = (payload.get("message") or "").strip()

    if not message:
        return jsonify({"error": "message is required"}), 400

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO contact_messages (name, email, message, created_at) VALUES (?, ?, ?, ?)",
        (name, email, message, datetime.utcnow().isoformat()),
    )
    conn.commit()
    conn.close()

    # Placeholder for email integration
    return jsonify({"ok": True})


@app.route("/api/ask", methods=["POST"])
def api_ask():
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()

    if not question:
        return jsonify({"error": "question is required"}), 400

    model = get_model()
    result = model.answer(question)

    # Store in chat history
    conn = get_db()
    cur = conn.cursor()

    cur.execute("INSERT INTO chat_sessions (created_at) VALUES (?)", (datetime.utcnow().isoformat(),))
    session_id = cur.lastrowid

    cur.execute(
        """
        INSERT INTO chat_messages
            (session_id, user_text, bot_text, created_at, matched_faq_id, similarity_score, is_answered)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            session_id,
            question,
            result["answer"],
            datetime.utcnow().isoformat(),
            result.get("faq_id"),
            result.get("score"),
            1 if result.get("is_answered") else 0,
        ),
    )

    conn.commit()
    conn.close()

    return jsonify(result)


@app.route("/admin")
def admin():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) as c FROM faqs")
    total_faqs = cur.fetchone()["c"]
    conn.close()
    return render_template("admin.html", total_faqs=total_faqs)


@app.route("/api/faqs", methods=["GET", "POST"])
def api_faqs_collection():
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        question = (payload.get("question") or "").strip()
        answer = (payload.get("answer") or "").strip()
        if not question or not answer:
            return jsonify({"error": "question and answer are required"}), 400

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO faqs (question, answer) VALUES (?, ?)",
            (question, answer),
        )
        faq_id = cur.lastrowid
        conn.commit()
        conn.close()

        # Rebuild similarity model
        get_model().rebuild()
        get_model.cache_clear()
        return jsonify({"ok": True, "id": faq_id})

    # GET
    q = (request.args.get("q") or "").strip()
    conn = get_db()
    cur = conn.cursor()
    if q:
        like = f"%{q}%"
        cur.execute("SELECT id, question, answer FROM faqs WHERE question LIKE ? OR answer LIKE ? LIMIT 200", (like, like))
    else:
        cur.execute("SELECT id, question, answer FROM faqs ORDER BY id DESC LIMIT 200")

    rows = cur.fetchall()
    conn.close()
    return jsonify({"faqs": [dict(r) for r in rows]})


@app.route("/api/faqs/<int:faq_id>", methods=["GET", "PUT", "DELETE"])
def api_faq_item(faq_id: int):

    conn = get_db()
    cur = conn.cursor()

    if request.method == "GET":
        cur.execute("SELECT id, question, answer FROM faqs WHERE id = ?", (faq_id,))
        row = cur.fetchone()
        conn.close()
        if not row:
            cur.execute("DELETE FROM faqs WHERE id = ?", (faq_id,))
        return jsonify({"id": row["id"], "question": row["question"], "answer": row["answer"]})

    if request.method == "DELETE":

        conn.commit()
        conn.close()
        get_model().rebuild()
        get_model.cache_clear()
        return jsonify({"ok": True})

    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()
    answer = (payload.get("answer") or "").strip()
    if not question or not answer:
        conn.close()
        return jsonify({"error": "question and answer are required"}), 400

    cur.execute(
        "UPDATE faqs SET question = ?, answer = ? WHERE id = ?",
        (question, answer, faq_id),
    )
    conn.commit()
    conn.close()

    get_model().rebuild()
    get_model.cache_clear()
    return jsonify({"ok": True})


@app.route("/api/analytics", methods=["GET"])
def api_analytics():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) as c FROM chat_messages")
    total_questions = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM chat_messages WHERE is_answered = 0")
    unanswered = cur.fetchone()["c"]

    answered = total_questions - unanswered
    accuracy = (answered / total_questions * 100.0) if total_questions else 0.0

    cur.execute(
        """
        SELECT user_text, COUNT(*) as cnt
        FROM chat_messages
        GROUP BY user_text
        ORDER BY cnt DESC
        LIMIT 7
        """
    )
    most_asked = cur.fetchall()

    conn.close()

    return jsonify(
        {
            "totalQuestions": total_questions,
            "unanswered": unanswered,
            "accuracy": round(accuracy, 2),
            "mostAsked": [{"question": r["user_text"], "count": r["cnt"]} for r in most_asked],
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)

