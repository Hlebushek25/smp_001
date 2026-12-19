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
  body { font-family: system-ui, -apple-system, sans-serif; background: #f4f6f8; color: #1f2937; margin: 0; padding: 40px 16px; }
  .card { max-width: 680px; margin: 0 auto; background: #fff; border-radius: 12px; padding: 28px; box-shadow: 0 2px 12px rgba(0,0,0,0.06); }
  h1 { margin-top: 0; font-size: 24px; }
  .actions { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; }
  .btn { display: inline-block; padding: 10px 16px; border-radius: 8px; text-decoration: none; border: 1px solid #d1d5db; color: #111827; background: #fff; cursor: pointer; font-size: 14px; }
  .btn-primary { background: #111827; color: #fff; border-color: #111827; }
  label { display: block; margin-top: 14px; font-weight: 500; font-size: 14px; }
  input { width: 100%; box-sizing: border-box; padding: 10px; margin-top: 6px; border: 1px solid #d1d5db; border-radius: 8px; font-size: 14px; }
  .msg { margin-top: 16px; padding: 12px; border-radius: 8px; font-size: 14px; }
  .ok { background: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; }
  .err { background: #fef2f2; color: #991b1b; border: 1px solid #fecaca; }
  table { width: 100%; border-collapse: collapse; margin-top: 16px; font-size: 14px; }
  th, td { text-align: left; padding: 10px 8px; border-bottom: 1px solid #e5e7eb; }
  th { background: #f9fafb; }
  .muted { color: #6b7280; font-size: 13px; }
</style>
"""

INDEX_HTML = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Учебное облачное приложение</title>{BASE_STYLE}</head>
<body><div class="card">
  <h1>Облачное веб-приложение (Flask + PostgreSQL)</h1>
  <p>Учебный сервис для практической работы по дисциплине «Современные методы программирования».</p>
  <div class="actions">
    <a class="btn btn-primary" href="/register">Регистрация</a>
    <a class="btn" href="/health">Проверить БД</a>
    <a class="btn" href="/admin">Список пользователей</a>
  </div>
</div></body></html>"""

REGISTER_HTML = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Регистрация</title>{BASE_STYLE}</head>
<body><div class="card">
  <h1>Регистрация пользователя</h1>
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
  <p class="muted">Данные загружены из облачной PostgreSQL (хеши паролей скрыты).</p>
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
      <tr><td colspan="4" class="muted">Записей пока нет.</td></tr>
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


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template_string(REGISTER_HTML, message=None, error=None)

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not name or not email or len(password) < 6:
        return render_template_string(
            REGISTER_HTML,
            message=None,
            error="Заполните все поля (пароль — минимум 6 символов).",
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


@app.route("/health")
def health():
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