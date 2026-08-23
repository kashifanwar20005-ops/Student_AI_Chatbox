from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime
import os
from dotenv import load_dotenv
from openai import OpenAI
from google import genai

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

api_key = os.getenv("OPENAI_API_KEY")

client = OpenAI(api_key=api_key) if api_key else None
gemini_api_key = os.getenv("GEMINI_API_KEY")

gemini_client = genai.Client(
    api_key=gemini_api_key
) if gemini_api_key else None

DATABASE = os.path.join(BASE_DIR, "chatbot.db")

def init_db():
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS faqs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            category TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_message TEXT NOT NULL,
            bot_response TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    try:
        conn.execute(
            "ALTER TABLE chat_history ADD COLUMN student_id INTEGER"
        )
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        try:
            conn = sqlite3.connect(DATABASE)

            conn.execute(
                """
                INSERT INTO students (name, email, password)
                VALUES (?, ?, ?)
                """,
                (name, email, hashed_password)
            )

            conn.commit()
            conn.close()

            return "Registration successful! You can now login."

        except sqlite3.IntegrityError:
            return "Email already registered."

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE)

        student = conn.execute(
            """
            SELECT * FROM students
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

        conn.close()

        if student and check_password_hash(student[3], password):
            session["student_id"] = student[0]
            session["student_name"] = student[1]
            session["student_email"] = student[2]

            return redirect(url_for("dashboard"))

        return "Invalid email or password."

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if "student_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        name=session["student_name"]
    )


@app.route("/profile")
def profile():
    if "student_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)

    student = conn.execute(
        """
        SELECT name, email
        FROM students
        WHERE id = ?
        """,
        (session["student_id"],)
    ).fetchone()

    conn.close()

    return render_template(
        "profile.html",
        name=student[0],
        email=student[1]
    )


@app.route("/admin", methods=["GET", "POST"])
def admin_dashboard():

    if "admin_logged_in" not in session:

        if request.method == "POST":

            username = request.form["username"]
            password = request.form["password"]

            if username == "admin" and password == "admin123":
                session["admin_logged_in"] = True
                return redirect(url_for("admin_dashboard"))

            return "Invalid admin username or password."

        return render_template("admin_login.html")

    conn = sqlite3.connect(DATABASE)

    student_count = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    chat_count = conn.execute(
        "SELECT COUNT(*) FROM chat_history"
    ).fetchone()[0]

    faq_count = conn.execute(
        "SELECT COUNT(*) FROM faqs"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "admin_dashboard.html",
        student_count=student_count,
        chat_count=chat_count,
        faq_count=faq_count
    )
    if "admin_logged_in" not in session:

        if request.method == "POST":
            username = request.form["username"]
            password = request.form["password"]

            if username == "admin" and password == "admin123":
                session["admin_logged_in"] = True
                return redirect(url_for("admin_dashboard"))

            return "Invalid admin username or password."

        return render_template("admin_login.html")

    return render_template("admin_dashboard.html")
@app.route("/admin/logout")
def admin_logout():

    session.pop("admin_logged_in", None)

    return redirect(url_for("admin_dashboard"))
@app.route("/admin/overview")
def admin_overview():

    if "admin_logged_in" not in session:
        return redirect(url_for("admin_dashboard"))

    conn = sqlite3.connect(DATABASE)

    student_count = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    chat_count = conn.execute(
        "SELECT COUNT(*) FROM chat_history"
    ).fetchone()[0]

    faq_count = conn.execute(
        "SELECT COUNT(*) FROM faqs"
    ).fetchone()[0]

    conn.close()

    return render_template(
        "admin_overview.html",
        student_count=student_count,
        chat_count=chat_count,
        faq_count=faq_count
    )


@app.route("/admin/students")
def admin_students():
    if "admin_logged_in" not in session:
        return redirect(url_for("admin_dashboard"))

    conn = sqlite3.connect(DATABASE)

    students = conn.execute(
        """
        SELECT id, name, email
        FROM students
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "admin_students.html",
        students=students
    )


@app.route("/admin/chats")
def admin_chats():
    if "admin_logged_in" not in session:
        return redirect(url_for("admin_dashboard"))

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    chats = conn.execute(
        """
        SELECT
            chat_history.user_message,
            chat_history.bot_response,
            chat_history.created_at,
            students.name AS student_name
        FROM chat_history
        LEFT JOIN students
        ON chat_history.student_id = students.id
        ORDER BY chat_history.id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "admin_chats.html",
        chats=chats
    )


@app.route("/admin/faqs", methods=["GET", "POST"])
def admin_faqs():
    if "admin_logged_in" not in session:
        return redirect(url_for("admin_dashboard"))

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    if request.method == "POST":
        question = request.form["question"]
        answer = request.form["answer"]
        category = request.form["category"]

        conn.execute(
            """
            INSERT INTO faqs (question, answer, category)
            VALUES (?, ?, ?)
            """,
            (question, answer, category)
        )

        conn.commit()

    faqs = conn.execute(
        """
        SELECT * FROM faqs
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "admin_faqs.html",
        faqs=faqs
    )
@app.route("/admin/faqs/delete/<int:faq_id>")
def delete_faq(faq_id):

    if "admin_logged_in" not in session:
        return redirect(url_for("admin_dashboard"))

    conn = sqlite3.connect(DATABASE)

    conn.execute(
        "DELETE FROM faqs WHERE id = ?",
        (faq_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("admin_faqs"))
@app.route("/admin/faqs/edit/<int:faq_id>", methods=["GET", "POST"])
def edit_faq(faq_id):

    if "admin_logged_in" not in session:
        return redirect(url_for("admin_dashboard"))

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    if request.method == "POST":

        question = request.form["question"]
        answer = request.form["answer"]
        category = request.form["category"]

        conn.execute(
            """
            UPDATE faqs
            SET question = ?, answer = ?, category = ?
            WHERE id = ?
            """,
            (question, answer, category, faq_id)
        )

        conn.commit()
        conn.close()

        return redirect(url_for("admin_faqs"))

    faq = conn.execute(
        """
        SELECT * FROM faqs
        WHERE id = ?
        """,
        (faq_id,)
    ).fetchone()

    conn.close()

    if faq is None:
        return "FAQ not found."

    return render_template(
        "edit_faq.html",
        faq=faq
    )
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("student_auth"))
@app.route("/student")
def student_auth():

    if "student_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("student_auth.html")



@app.route("/")
def home():

    if "student_id" not in session:
        return redirect(url_for("student_auth"))

    return redirect(url_for("chatbot"))
@app.route("/chatbot")
def chatbot():

    if "student_id" not in session:
        return redirect(url_for("student_auth"))

    category = request.args.get("category", "")

    category_messages = {
        "academic": "📚 Academic Support selected. You can ask me about Java, Python, DBMS, DSA, OS or Machine Learning.",
        "exam": "📝 Exam & Study Support selected. You can ask me about exam preparation, important questions and study guidance.",
        "placement": "💼 Placement Support selected. You can ask me about aptitude, coding, interviews and resume preparation.",
        "services": "🎓 Student Services selected. You can ask me about attendance, assignments and general student queries."
    }

    welcome_message = category_messages.get(
        category,
        "Hello! 👋 How can I help you today?"
    )

    return render_template(
        "index.html",
        welcome_message=welcome_message
    )


@app.route("/history")
def history():
    if "student_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    chats = conn.execute(
        """
        SELECT * FROM chat_history
        WHERE student_id = ?
        ORDER BY id DESC
        """,
        (session["student_id"],)
    ).fetchall()

    conn.close()

    return render_template("history.html", chats=chats)


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}

    if "student_id" not in session:
        return jsonify({
            "reply": "Please login first."
        }), 401

    student_id = session.get("student_id")

    user_message = data.get("message", "").strip()
    message_lower = user_message.lower()

    if not user_message:
        return jsonify({
            "reply": "Please enter a question."
        })

    faq = {
        "java": "Java is a high-level, object-oriented programming language. It is widely used for application and web development.",
        "python": "Python is a high-level, interpreted programming language known for its simple syntax and wide use in AI, ML and web development.",
        "dbms": "DBMS stands for Database Management System. It is used to store, organize, manage and retrieve data efficiently.",
        "dsa": "DSA stands for Data Structures and Algorithms. It helps programmers solve problems efficiently.",
        "machine learning": "Machine Learning is a branch of Artificial Intelligence that enables computers to learn patterns from data.",
        "operating system": "An Operating System manages computer hardware and software resources. Examples include Windows, Linux and macOS.",
        "exam": "For exam preparation, create a study schedule, revise important topics, practice previous questions and take regular mock tests.",
        "aptitude": "For placement aptitude preparation, focus on percentage, profit and loss, ratio, averages, time and work, and logical reasoning.",
        "coding": "For coding preparation, start with programming basics and practice arrays, strings, linked lists, stacks, queues and sorting algorithms.",
        "interview": "For technical interviews, prepare programming fundamentals, OOP, DBMS, OS, computer networks, projects and common HR questions.",
        "resume": "A good resume should contain your education, technical skills, projects, certifications and achievements. Keep it clear and concise.",
        "attendance": "Attendance-related queries should be checked according to your college or university attendance rules.",
        "assignment": "For assignments, understand the topic first, organize your answer using headings and examples, and review your work before submission.",
        "placement": "For placements, focus on aptitude, coding, communication skills, technical subjects, resume preparation and mock interviews."
    }

    reply = None

    # Search FAQ database once.
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    faqs = conn.execute(
        """
        SELECT question, answer
        FROM faqs
        """
    ).fetchall()

    conn.close()

    # Check database FAQs.
    # Ignore common question words such as "what", "is", "the", etc.
    stop_words = {
        "what", "which", "where", "when", "who", "how",
        "does", "the", "this", "that", "with", "from",
        "about", "tell", "your", "please", "give", "explain",
        "is", "are", "a", "an", "to", "of", "in", "for"
    }

    def normalize_words(text):
        return {
            word.strip("?.!,;:()[]{}").lower()
            for word in text.split()
            if word.strip("?.!,;:()[]{}").lower()
        }

    message_words = normalize_words(user_message)

    for item in faqs:
        faq_words = normalize_words(item["question"])

        meaningful_words = {
            word for word in faq_words
            if word not in stop_words and len(word) > 2
        }

        # Require the meaningful FAQ words to appear in the student's question.
        # This prevents "What is Java?" from matching "What is Python?".
        if meaningful_words and meaningful_words.issubset(message_words):
            reply = item["answer"]
            break

        # If no database FAQ matches, use built-in FAQ.
    if reply is None:

        for keyword, answer in faq.items():

            if keyword in message_lower:
                reply = answer
                break

    # If FAQ/built-in answer is not found, use AI.
       # If FAQ/built-in answer is not found, use Gemini AI.
    if reply is None:

        if gemini_client is not None:

            try:
                response = gemini_client.models.generate_content(
                    model="gemini-3.6-flash",
                    contents=(
                        "You are an AI Student Support Assistant. "
                        "Give clear, simple and helpful answers to students. "
                        "Focus on academic, exam, placement and student-support topics.\n\n"
                        f"Student question: {user_message}"
                    )
                )

                reply = response.text

            except Exception as e:
                print("Gemini AI Error:", e)
                reply = "Sorry, I couldn't generate an AI answer right now."

        else:
            reply = "Sorry, I don't have an answer for that question yet."
        

        
            
          

    # Save chat history.
    conn = sqlite3.connect(DATABASE)

    conn.execute(
        """
        INSERT INTO chat_history
        (user_message, bot_response, created_at, student_id)
        VALUES (?, ?, ?, ?)
        """,
        (
            user_message,
            reply,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            student_id
        )
    )

    conn.commit()
    conn.close()

    # Send response to browser.
    return jsonify({
        "reply": reply
    })

@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404
@app.errorhandler(500)
def internal_server_error(error):
    return render_template("500.html"), 500
init_db()


if __name__ == "__main__":
    app.run(debug=True)