import json
from http.server import BaseHTTPRequestHandler, HTTPServer
import sqlite3
from datetime import datetime

# Database setup
conn = sqlite3.connect("memory.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    password TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT,
    date TEXT,
    mood TEXT,
    user_id INTEGER
)
''')

conn.commit()

class MyHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        length = int(self.headers['Content-Length'])
        body = self.rfile.read(length)
        data = json.loads(body)

        if self.path == "/signup":
            cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                           (data["username"], data["password"]))
            conn.commit()
            self.respond({"message": "User created"})

        elif self.path == "/login":
            cursor.execute("SELECT * FROM users WHERE username=? AND password=?",
                           (data["username"], data["password"]))
            user = cursor.fetchone()

            if user:
                self.respond({"user_id": user[0]})
            else:
                self.respond({"message": "Invalid login"}, 401)

        elif self.path == "/memory":
            today = datetime.now().strftime("%Y-%m-%d")

            cursor.execute("SELECT * FROM memories WHERE user_id=? AND date=?",
                           (data["user_id"], today))
            exists = cursor.fetchone()

            if exists:
                self.respond({"message": "Already added today"}, 400)
                return

            cursor.execute(
                "INSERT INTO memories (text, date, mood, user_id) VALUES (?, ?, ?, ?)",
                (data["text"], today, data["mood"], data["user_id"])
            )
            conn.commit()

            self.respond({"message": "Saved"})

    def do_GET(self):
        if self.path.startswith("/memories/"):
            user_id = int(self.path.split("/")[-1])

            cursor.execute("SELECT text, date, mood FROM memories WHERE user_id=?",
                           (user_id,))
            rows = cursor.fetchall()

            data = [{"text": r[0], "date": r[1], "mood": r[2]} for r in rows]
            self.respond(data)

    def respond(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Allow-Methods', '*')
        self.end_headers()


server = HTTPServer(('localhost', 5000), MyHandler)
print("Server running on http://localhost:5000")
server.serve_forever()