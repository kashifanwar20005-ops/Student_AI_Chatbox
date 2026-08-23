from flask import Flask, render_template, request, jsonify

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "").lower()

    if not user_message:
        return jsonify({
            "reply": "Please enter a question."
        })

    # Student FAQ knowledge base
    faq = {
        "java": "Java is a high-level, object-oriented programming language.",
        "python": "Python is a high-level, interpreted programming language.",
        "dbms": "DBMS stands for Database Management System. It is used to store, manage and retrieve data.",
        "dsa": "DSA stands for Data Structures and Algorithms. It helps in efficient problem solving.",
        "machine learning": "Machine Learning is a branch of AI that allows computers to learn patterns from data.",
        "placement": "For placement preparation, focus on aptitude, DSA, programming, communication and interview preparation.",
        "resume": "A good resume should include your education, technical skills, projects, certifications and achievements."
    }

    reply = "Sorry, I don't have an answer for that question yet."

    for keyword, answer in faq.items():
        if keyword in user_message:
            reply = answer
            break

    return jsonify({
        "reply": reply
    })


if __name__ == "__main__":
    app.run(debug=True)