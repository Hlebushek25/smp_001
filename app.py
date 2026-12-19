import os
import psycopg2
from psycopg2 import errors
from flask import Flask, jsonify, render_template_string, request
from werkzeug.security import generate_password_hash

app = Flask(__name__)


def get_db_url() -> str:
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        raise RuntimeError("Переменная окружения DATABASE_URL не задана")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def get_conn():
    return psycopg2.connect(get_db_url())


def init_db() -> None:
    conn = get_conn()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL,
                        email VARCHAR(255) UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    );
                    """
                )
    finally:
        conn.close()


BASE_STYLE = """
<style>
  * { box-sizing: border-box; }
  body {
    font-family: "Segoe UI", system-ui, -apple-system, Roboto, sans-serif;
    background: radial-gradient(circle at top left, #dbeafe 0%, #f1f5f9 45%, #e2e8f0 100%);
    color: #0f172a;
    min-height: 100vh;
    margin: 0;
    padding: 48px 16px;
  }
  .card {
    max-width: 720px;
    margin: 0 auto;
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-top: 5px solid #1d4ed8;
    border-radius: 16px;
    padding: 32px;
    box-shadow: 0 12px 32px rgba(15, 23, 42, 0.08);
  }
  h1 {
    margin: 0 0 12px;
    padding-bottom: 14px;
    border-bottom: 1px solid #e2e8f0;
    font-size: 25px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #0f172a;
  }
  p { line-height: 1.55; margin: 0 0 12px; color: #334155; }
  .actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 24px; }
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 10px 18px;
    border-radius: 10px;
    text-decoration: none;
    border: 1px solid #cbd5e1;
    color: #1e293b;
    background: #f8fafc;
    cursor: pointer;
    font-family: inherit;
    font-size: 14px;
    font-weight: 600;
    transition: background 0.15s ease, border-color 0.15s ease, transform 0.1s ease, box-shadow 0.15s ease;
  }
  .btn:hover { background: #e2e8f0; border-color: #94a3b8; transform: translateY(-1px); }
  .btn-primary {
    background: #1d4ed8;
    color: #ffffff;
    border-color: #1d4ed8;
    box-shadow: 0 4px 12px rgba(29, 78, 216, 0.24);
  }
  .btn-primary:hover {
    background: #1e40af;
    border-color: #1e40af;
    box-shadow: 0 6px 16px rgba(29, 78, 216, 0.32);
  }
  label { display: block; margin-top: 16px; font-weight: 600; font-size: 13px; color: #334155; }
  input {
    width: 100%;
    padding: 11px 13px;
    margin-top: 6px;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    background: #f8fafc;
    color: #0f172a;
    font-family: inherit;
    font-size: 14px;
    transition: border-color 0.15s ease, box-shadow 0.15s ease, background 0.15s ease;
  }
  input:focus {
    outline: none;
    background: #ffffff;
    border-color: #1d4ed8;
    box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.14);
  }
  .msg {
    margin: 16px 0;
    padding: 12px 14px;
    border-radius: 10px;
    border: 1px solid transparent;
    border-left-width: 4px;
    font-size: 14px;
    font-weight: 500;
  }
  .ok { background: #ecfdf5; color: #065f46; border-color: #a7f3d0; border-left-color: #059669; }
  .err { background: #fef2f2; color: #991b1b; border-color: #fecaca; border-left-color: #dc2626; }
  table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    margin: 18px 0 12px;
    font-size: 14px;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    overflow: hidden;
  }
  th, td {
    text-align: left;
    padding: 11px 12px;
    border-bottom: 1px solid #e2e8f0;
    word-break: break-word;
  }
  th {
    background: #eff6ff;
    color: #1e3a8a;
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  tbody tr:nth-child(even) { background: #f8fafc; }
  tbody tr:hover { background: #eff6ff; }
  tbody tr:last-child td { border-bottom: none; }
  .muted { color: #64748b; font-size: 13px; }
</style>
"""

INDEX_HTML = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Учебное облачное приложение</title>{BASE_STYLE}</head>
<body><div class="card">
  <h1>Какая-то база с пользователями :3</h1>
  <p>Сайтик для практической работы по дисциплине «Современные методы программирования»</p>
  <div class="actions">
    <a class="btn btn-primary" href="/add-user">Добавить пользователя</a>
    <a class="btn" href="/check-db">Проверка состояния БД</a>
    <a class="btn" href="/admin">Список пользователей</a>
  </div>
</div></body></html>"""

REGISTER_HTML = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Регистрация</title>{BASE_STYLE}</head>
<body><div class="card">
  <h1>Новый пользователь</h1>
  <p class="muted">Используйте только тестовые данные.</p>
  {{% if message %}}<div class="msg ok">{{{{ message }}}}</div>{{% endif %}}
  {{% if error %}}<div class="msg err">{{{{ error }}}}</div>{{% endif %}}
  <form method="post">
    <label>Имя <input type="text" name="name" required maxlength="100"></label>
    <label>Email <input type="email" name="email" required maxlength="255"></label>
    <label>Пароль <input type="password" name="password" required minlength="6"></label>
    <div class="actions">
      <button class="btn btn-primary" type="submit">Сохранить</button>
      <a class="btn" href="/">На главную</a>
    </div>
  </form>
</div></body></html>"""

ADMIN_HTML = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Пользователи</title>{BASE_STYLE}</head>
<body><div class="card">
  <h1>Зарегистрированные пользователи</h1>
  <p class="muted">Данные загружены из облачной PostgreSQL (хеши паролей скрыты)</p>
  {{% if error %}}<div class="msg err">{{{{ error }}}}</div>{{% else %}}
  <table>
    <thead><tr><th>ID</th><th>Имя</th><th>Email</th><th>Дата (UTC)</th></tr></thead>
    <tbody>
      {{% for row in users %}}
      <tr>
        <td>{{{{ row[0] }}}}</td>
        <td>{{{{ row[1] }}}}</td>
        <td>{{{{ row[2] }}}}</td>
        <td>{{{{ row[3].strftime('%Y-%m-%d %H:%M:%S') }}}}</td>
      </tr>
      {{% else %}}
      <tr><td colspan="4" class="muted">Записей пока нет...</td></tr>
      {{% endfor %}}
    </tbody>
  </table>
  <p class="muted">Всего пользователей: {{{{ users|length }}}}</p>
  {{% endif %}}
  <div class="actions"><a class="btn" href="/">На главную</a></div>
</div></body></html>"""


@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


@app.route("/add-user", methods=["GET", "POST"])
def add_user():
    if request.method == "GET":
        return render_template_string(REGISTER_HTML, message=None, error=None)

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not name or not email or len(password) < 6:
        return render_template_string(
            REGISTER_HTML,
            message=None,
            error="Заполните все поля (пароль минимум 6 символов).",
        ), 400

    pw_hash = generate_password_hash(password, method="pbkdf2:sha256")
    conn = None
    try:
        conn = get_conn()
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                    (name, email, pw_hash),
                )
        return render_template_string(
            REGISTER_HTML,
            message=f"Пользователь {name} успешно сохранён в PostgreSQL.",
            error=None,
        ), 201
    except errors.UniqueViolation:
        return render_template_string(
            REGISTER_HTML,
            message=None,
            error="Пользователь с таким email уже существует.",
        ), 409
    except Exception as exc:
        return render_template_string(
            REGISTER_HTML,
            message=None,
            error=f"Ошибка базы данных: {exc}",
        ), 500
    finally:
        if conn is not None:
            conn.close()


@app.route("/check-db")
def check_db():
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM users;")
            count = cur.fetchone()[0]
        return jsonify({"status": "ok", "database": "connected", "users_count": count})
    except Exception as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 500
    finally:
        if conn is not None:
            conn.close()


@app.route("/admin")
def admin():
    conn = None
    try:
        conn = get_conn()
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, name, email, created_at FROM users ORDER BY id DESC;"
            )
            users = cur.fetchall()
        return render_template_string(ADMIN_HTML, users=users, error=None)
    except Exception as exc:
        return render_template_string(ADMIN_HTML, users=[], error=str(exc)), 500
    finally:
        if conn is not None:
            conn.close()


if os.environ.get("DATABASE_URL"):
    init_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)