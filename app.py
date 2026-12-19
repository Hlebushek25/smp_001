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
  html, body { min-height: 100%; }
  body {
    font-family: Tahoma, Verdana, "Trebuchet MS", Arial, sans-serif;
    font-size: 13px;
    color: #000000;
    margin: 0;
    padding: 36px 16px 64px;
    background-color: #3a7bd5;
    background-image:
      repeating-linear-gradient(
        0deg,
        rgba(255, 255, 255, 0.035) 0px,
        rgba(255, 255, 255, 0.035) 1px,
        transparent 1px,
        transparent 3px
      ),
      url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1440 900' preserveAspectRatio='none'%3E%3Cdefs%3E%3ClinearGradient id='sky' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0%25' stop-color='%232365d1'/%3E%3Cstop offset='48%25' stop-color='%236eaef5'/%3E%3Cstop offset='74%25' stop-color='%23d4ebff'/%3E%3C/linearGradient%3E%3ClinearGradient id='h1' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0%25' stop-color='%2378c53b'/%3E%3Cstop offset='100%25' stop-color='%233d8717'/%3E%3C/linearGradient%3E%3ClinearGradient id='h2' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0%25' stop-color='%23a6e649'/%3E%3Cstop offset='100%25' stop-color='%234b9f1b'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='1440' height='900' fill='url(%23sky)'/%3E%3Cellipse cx='240' cy='165' rx='150' ry='36' fill='%23ffffff' fill-opacity='0.64'/%3E%3Cellipse cx='320' cy='144' rx='95' ry='34' fill='%23ffffff' fill-opacity='0.74'/%3E%3Cellipse cx='1080' cy='205' rx='190' ry='42' fill='%23ffffff' fill-opacity='0.58'/%3E%3Cellipse cx='1165' cy='183' rx='110' ry='34' fill='%23ffffff' fill-opacity='0.68'/%3E%3Cellipse cx='700' cy='120' rx='118' ry='24' fill='%23ffffff' fill-opacity='0.44'/%3E%3Cpath d='M0,560 C340,430 690,620 1440,470 L1440,900 L0,900 Z' fill='url(%23h1)'/%3E%3Cpath d='M0,655 C440,490 880,730 1440,565 L1440,900 L0,900 Z' fill='url(%23h2)'/%3E%3C/svg%3E");
    background-size: auto, cover;
    background-position: center, center bottom;
    background-attachment: fixed;
  }

  /* Иконки рабочего стола */
  .desktop-icons {
    position: fixed;
    top: 20px;
    left: 16px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    z-index: 2;
  }
  .desk-icon {
    width: 78px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    padding: 6px 4px;
    text-decoration: none;
    color: #ffffff;
    font-size: 11px;
    text-align: center;
    border: 1px solid transparent;
    border-radius: 3px;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.9), 0 0 4px rgba(0, 0, 0, 0.65);
  }
  .desk-icon:hover {
    background: rgba(49, 106, 197, 0.48);
    border: 1px dotted rgba(219, 234, 254, 0.9);
  }
  .desk-icon svg {
    width: 34px;
    height: 34px;
    filter: drop-shadow(0 2px 3px rgba(0, 0, 0, 0.45));
  }

  /* Окно в духе Windows XP Luna / Win 7 Aero */
  .window {
    position: relative;
    z-index: 5;
    max-width: 740px;
    margin: 0 auto;
    border-radius: 9px 9px 3px 3px;
    background: #ece9d8;
    border: 3px solid #0054e3;
    border-top-width: 0;
    box-shadow:
      0 0 0 1px rgba(10, 42, 114, 0.85),
      inset 0 0 0 1px rgba(255, 255, 255, 0.4),
      0 18px 40px rgba(0, 20, 60, 0.48);
    overflow: hidden;
  }
  .titlebar {
    height: 32px;
    padding: 0 6px 0 9px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    color: #ffffff;
    font-family: "Trebuchet MS", Tahoma, sans-serif;
    font-size: 13px;
    font-weight: 700;
    text-shadow: 1px 1px 1px rgba(0, 26, 92, 0.85);
    background: linear-gradient(
      180deg,
      #59a2ff 0%,
      #1f72f2 12%,
      #0054e3 48%,
      #0044c7 52%,
      #0056e8 86%,
      #2b83ff 100%
    );
    border-top: 1px solid #8ac2ff;
    border-bottom: 1px solid #003ca5;
    user-select: none;
  }
  .title-left {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
  }
  .title-left svg {
    width: 16px;
    height: 16px;
    flex-shrink: 0;
    filter: drop-shadow(0 1px 1px rgba(0, 0, 0, 0.35));
  }
  .win-controls { display: flex; gap: 3px; flex-shrink: 0; }
  .win-btn {
    width: 21px;
    height: 21px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    text-decoration: none;
    color: #ffffff;
    font-size: 12px;
    font-weight: 700;
    line-height: 1;
    border-radius: 3px;
    border: 1px solid rgba(255, 255, 255, 0.78);
    background: linear-gradient(180deg, #6db3ff 0%, #2478f2 48%, #0f56d4 52%, #1d6ee8 100%);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.5), 0 1px 1px rgba(0, 0, 0, 0.25);
  }
  .win-btn:hover { filter: brightness(1.12); }
  .win-btn-close {
    background: linear-gradient(180deg, #f39d89 0%, #e26245 48%, #c73219 52%, #df5c40 100%);
  }

  /* Классическая панель навигации и адресная строка */
  .browser-bar {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 5px 8px;
    background: linear-gradient(180deg, #f7f6ef 0%, #e7e4d3 100%);
    border-bottom: 1px solid #aca899;
    box-shadow: inset 0 1px 0 #ffffff;
  }
  .nav-btns { display: flex; gap: 3px; flex-shrink: 0; }
  .nav-btn {
    width: 24px;
    height: 22px;
    padding: 0;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-family: inherit;
    font-size: 12px;
    font-weight: 700;
    color: #0b3c7a;
    text-decoration: none;
    cursor: pointer;
    border-radius: 3px;
    border: 1px solid #aca899;
    background: linear-gradient(180deg, #ffffff 0%, #ece9d8 52%, #d8d4c3 100%);
    box-shadow: inset 0 1px 0 #ffffff;
  }
  .nav-btn:hover {
    border-color: #316ac5;
    background: linear-gradient(180deg, #fffdf0 0%, #fbe7b5 100%);
  }
  .nav-btn:active { transform: translateY(1px); }
  .address-box {
    flex: 1;
    min-width: 0;
    height: 22px;
    padding: 0 7px;
    display: flex;
    align-items: center;
    gap: 6px;
    background: #ffffff;
    border: 1px solid #7f9db9;
    box-shadow: inset 1px 1px 2px rgba(0, 0, 0, 0.12);
    font-family: "Courier New", Consolas, monospace;
    font-size: 12px;
    color: #111827;
    overflow: hidden;
    white-space: nowrap;
  }
  .addr-lock { width: 12px; height: 12px; flex-shrink: 0; }
  #addr-url { overflow: hidden; text-overflow: ellipsis; }

  /* Основная область окна */
  .win-body {
    padding: 16px;
    background: #ece9d8;
    border-top: 1px solid #ffffff;
  }
  .card {
    background-color: #ffffff;
    background-image:
      linear-gradient(rgba(191, 219, 254, 0.38) 1px, transparent 1px),
      linear-gradient(90deg, rgba(191, 219, 254, 0.38) 1px, transparent 1px);
    background-size: 16px 16px;
    border: 2px solid;
    border-color: #7f9db9 #ffffff #ffffff #7f9db9;
    box-shadow: inset 1px 1px 0 #d4d0c8;
    padding: 20px 22px;
  }

  /* Декоративный баннер-разделитель */
  .retro-stripe {
    height: 6px;
    margin: -20px -22px 16px;
    background: repeating-linear-gradient(
      90deg,
      #0054e3 0px,
      #0054e3 28px,
      #3ea636 28px,
      #3ea636 56px,
      #f59e0b 56px,
      #f59e0b 84px,
      #38bdf8 84px,
      #38bdf8 112px
    );
    border-bottom: 1px solid #7f9db9;
  }

  h1 {
    margin: 0 0 10px;
    padding: 8px 12px;
    font-family: "Trebuchet MS", Tahoma, sans-serif;
    font-size: 21px;
    font-weight: 700;
    color: #0b3c7a;
    background: linear-gradient(180deg, #eff6ff 0%, #dbeafe 52%, #bfdbfe 100%);
    border: 1px solid #7f9db9;
    border-left: 5px solid #0054e3;
    text-shadow: 0 1px 0 #ffffff;
  }
  p {
    line-height: 1.5;
    margin: 0 0 12px;
    color: #111827;
  }
  .muted {
    color: #475569;
    font-size: 12px;
  }

  /* Кнопки Windows XP */
  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 18px;
    padding-top: 14px;
    border-top: 1px solid #d4d0c8;
  }
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-height: 30px;
    padding: 6px 16px;
    font-family: Tahoma, Verdana, sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #000000;
    text-decoration: none;
    cursor: pointer;
    border-radius: 3px;
    border: 1px solid #003c74;
    background: linear-gradient(180deg, #ffffff 0%, #f1efe2 48%, #e2dfd0 52%, #d6d2c2 100%);
    box-shadow: inset 0 1px 0 #ffffff, 0 1px 0 rgba(255, 255, 255, 0.7);
  }
  .btn:hover {
    border-color: #ce7f16;
    background: linear-gradient(180deg, #fffdf2 0%, #fcedbd 50%, #f6d57a 100%);
    box-shadow: inset 0 -2px 0 #e59700, inset 0 1px 0 #ffffff;
  }
  .btn:active {
    transform: translateY(1px);
    background: linear-gradient(180deg, #d6d2c2 0%, #ece9d8 100%);
  }
  .btn-primary {
    color: #ffffff;
    text-shadow: 0 1px 1px #164e15;
    border-color: #1f601d;
    background: linear-gradient(180deg, #74d464 0%, #43ad35 46%, #2f8e23 52%, #3ca630 100%);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.65), 0 1px 2px rgba(0, 0, 0, 0.25);
  }
  .btn-primary:hover {
    border-color: #164a14;
    background: linear-gradient(180deg, #86df77 0%, #50be41 46%, #36a128 52%, #47b83a 100%);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8), 0 0 0 1px rgba(134, 223, 119, 0.7);
  }

  /* Поля ввода */
  label {
    display: block;
    margin-top: 12px;
    font-weight: 700;
    font-size: 12px;
    color: #0b3c7a;
  }
  input {
    width: 100%;
    padding: 7px 9px;
    margin-top: 4px;
    font-family: Tahoma, Arial, sans-serif;
    font-size: 13px;
    color: #000000;
    background: #ffffff;
    border: 1px solid #7f9db9;
    border-radius: 0;
    box-shadow: inset 1px 1px 2px rgba(0, 0, 0, 0.14);
  }
  input:focus {
    outline: 1px solid #0054e3;
    outline-offset: 0;
    border-color: #0054e3;
    background: #fffef5;
  }

  /* Уведомления-баллоны */
  .msg {
    margin: 12px 0;
    padding: 10px 12px 10px 38px;
    position: relative;
    font-size: 12px;
    font-weight: 700;
    border-radius: 4px;
    border: 1px solid #7f9db9;
    background: #ffffe1;
    color: #000000;
    box-shadow: 2px 2px 0 rgba(0, 0, 0, 0.18);
  }
  .msg::before {
    content: "";
    position: absolute;
    left: 10px;
    top: 50%;
    width: 18px;
    height: 18px;
    margin-top: -9px;
    background-size: contain;
    background-repeat: no-repeat;
  }
  .ok { border-color: #2f8e23; background: #f0fdf0; color: #14532d; }
  .ok::before {
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20'%3E%3Ccircle cx='10' cy='10' r='9' fill='%232e9d30' stroke='%23185e19' stroke-width='1.2'/%3E%3Cpath d='M5.5 10.3l3 3 6-6.2' fill='none' stroke='%23fff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
  }
  .err { border-color: #b91c1c; background: #fff2f2; color: #7f1d1d; }
  .err::before {
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20'%3E%3Ccircle cx='10' cy='10' r='9' fill='%23dc2626' stroke='%237f1d1d' stroke-width='1.2'/%3E%3Cpath d='M6.5 6.5l7 7M13.5 6.5l-7 7' fill='none' stroke='%23fff' stroke-width='2.2' stroke-linecap='round'/%3E%3C/svg%3E");
  }

  /* Таблица в стиле Проводника Windows */
  .table-wrap {
    overflow-x: auto;
    margin: 12px 0;
    border: 1px solid #7f9db9;
    background: #ffffff;
    box-shadow: inset 1px 1px 2px rgba(0, 0, 0, 0.1);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }
  th, td {
    text-align: left;
    padding: 7px 10px;
    border-bottom: 1px solid #d4d0c8;
    border-right: 1px solid #e5e2d5;
    word-break: break-word;
  }
  th:last-child, td:last-child { border-right: none; }
  th {
    background: linear-gradient(180deg, #f8f7f2 0%, #ebe8d8 65%, #dad6c5 100%);
    color: #0b3c7a;
    font-weight: 700;
    border-bottom: 2px solid #aca899;
    white-space: nowrap;
  }
  tbody tr:nth-child(even) { background: #f3f7ff; }
  tbody tr:hover {
    background: #316ac5;
    color: #ffffff;
  }
  tbody tr:hover td { border-color: #2758a8; }
  tbody tr:hover .muted { color: #dbeafe; }

  /* Полоска мини-бейджей 88x31 в стиле Neocities */
  .badges {
    margin-top: 12px;
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 6px;
  }
  .badge {
    width: 88px;
    height: 31px;
    display: inline-flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    font-family: "Courier New", Consolas, monospace;
    font-size: 10px;
    font-weight: 700;
    line-height: 1.05;
    letter-spacing: 0.04em;
    border: 2px outset #ffffff;
    box-shadow: 1px 1px 0 rgba(0, 0, 0, 0.35);
    user-select: none;
  }
  .b-py { background: linear-gradient(180deg, #2b5b84 0%, #1e415e 100%); color: #ffd43b; }
  .b-fl { background: linear-gradient(180deg, #262626 0%, #000000 100%); color: #7dd3fc; }
  .b-pg { background: linear-gradient(180deg, #336791 0%, #1f405c 100%); color: #ffffff; }
  .b-gn { background: linear-gradient(180deg, #2f8e23 0%, #1c5915 100%); color: #eaffea; }
  .b-rn { background: linear-gradient(180deg, #4338ca 0%, #1e1b4b 100%); color: #f5f3ff; }

  /* Нижняя строка состояния окна */
  .statusbar {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 3px 6px;
    background: #ece9d8;
    border-top: 1px solid #aca899;
    font-size: 11px;
    color: #333333;
  }
  .status-pane {
    padding: 2px 8px;
    border: 1px solid;
    border-color: #aca899 #ffffff #ffffff #aca899;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    white-space: nowrap;
  }
  .status-grow { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
  .led {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #22c55e;
    border: 1px solid #15803d;
    box-shadow: 0 0 4px #22c55e;
    animation: pulse-led 2s infinite;
  }
  @keyframes pulse-led {
    0% { opacity: 1; }
    50% { opacity: 0.45; }
    100% { opacity: 1; }
  }

  /* Панель задач Windows XP */
  .taskbar {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    height: 34px;
    z-index: 20;
    display: flex;
    align-items: stretch;
    background: linear-gradient(
      180deg,
      #428ef7 0%,
      #245edb 14%,
      #2157d1 52%,
      #1b4bb8 55%,
      #2663e0 100%
    );
    border-top: 1px solid #75b4ff;
    box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.28);
    user-select: none;
  }
  .start-btn {
    width: 56px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border-radius: 0 14px 14px 0;
    margin-right: 10px;
    border-right: 1px solid #134612;
    background: linear-gradient(
      180deg,
      #8de27e 0%,
      #4fb640 16%,
      #349827 50%,
      #277d1c 54%,
      #3ea831 100%
    );
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7), 2px 0 6px rgba(0, 0, 0, 0.28);
    text-decoration: none;
  }
  .start-btn:hover { filter: brightness(1.1); }
  .start-btn svg { width: 20px; height: 20px; filter: drop-shadow(0 1px 1px rgba(0, 0, 0, 0.45)); }
  .task-tabs {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    padding: 4px 0;
  }
  .task-tab {
    max-width: 260px;
    height: 100%;
    padding: 0 10px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: #ffffff;
    font-size: 12px;
    font-weight: 700;
    border-radius: 3px;
    border: 1px solid #10328a;
    background: linear-gradient(180deg, #1b4ab3 0%, #1942a0 100%);
    box-shadow: inset 1px 1px 2px rgba(0, 0, 0, 0.35);
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
  }
  .task-tab svg { width: 14px; height: 14px; flex-shrink: 0; }
  .tray {
    display: flex;
    align-items: center;
    gap: 7px;
    padding: 0 12px;
    color: #ffffff;
    font-size: 12px;
    border-left: 1px solid #0e2e7a;
    background: linear-gradient(180deg, #19a0f2 0%, #0f8ce0 48%, #0c7bc9 52%, #1393e6 100%);
    box-shadow: inset 1px 0 0 rgba(255, 255, 255, 0.25);
    text-shadow: 0 1px 1px rgba(0, 0, 0, 0.4);
    font-family: Tahoma, sans-serif;
  }
  .tray svg { width: 14px; height: 14px; opacity: 0.95; }

  @media (max-width: 980px) {
    .desktop-icons { display: none; }
  }
  @media (max-width: 600px) {
    body { padding: 14px 8px 52px; }
    .win-body { padding: 10px; }
    .card { padding: 16px 14px; }
    .retro-stripe { margin: -16px -14px 12px; }
    h1 { font-size: 18px; }
    .tray svg { display: none; }
  }
</style>
"""

ICON_GLOBE = """<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="12" r="9.5" fill="#2b83ff" stroke="#ffffff" stroke-width="1.4"/><ellipse cx="12" cy="12" rx="4.5" ry="9.5" stroke="#dbeafe" stroke-width="1.3"/><path d="M3 9h18M3 15h18" stroke="#dbeafe" stroke-width="1.3"/></svg>"""
ICON_USER = """<svg viewBox="0 0 24 24" fill="none"><circle cx="12" cy="8" r="4" fill="#fde047" stroke="#92400e" stroke-width="1.3"/><path d="M4.5 20c0-4 3.4-6.5 7.5-6.5s7.5 2.5 7.5 6.5" fill="#60a5fa" stroke="#1e3a8a" stroke-width="1.3"/></svg>"""
ICON_DB = """<svg viewBox="0 0 24 24" fill="none"><ellipse cx="12" cy="6" rx="7.5" ry="3.2" fill="#93c5fd" stroke="#1e3a8a" stroke-width="1.3"/><path d="M4.5 6v12c0 1.8 3.4 3.2 7.5 3.2s7.5-1.4 7.5-3.2V6" fill="#3b82f6" stroke="#1e3a8a" stroke-width="1.3"/><path d="M4.5 12c0 1.8 3.4 3.2 7.5 3.2s7.5-1.4 7.5-3.2" stroke="#dbeafe" stroke-width="1.3"/></svg>"""
ICON_WIN = """<svg viewBox="0 0 20 20"><path d="M2 4l7-1v6.2H2V4zm8-1.1L18 1.5v7.7h-8V2.9zM2 10.2h7v6.2l-7-1v-5.2zm8 0h8v7.7l-8-1.4v-6.3z" fill="#ffffff"/></svg>"""
ICON_LOCK = """<svg class="addr-lock" viewBox="0 0 16 16" fill="none"><rect x="3" y="7" width="10" height="7" rx="1" fill="#facc15" stroke="#854d0e" stroke-width="1.2"/><path d="M5 7V5a3 3 0 0 1 6 0v2" stroke="#854d0e" stroke-width="1.4"/></svg>"""
ICON_NET = """<svg viewBox="0 0 16 16" fill="none"><rect x="1.5" y="2.5" width="7" height="5" fill="#93c5fd" stroke="#ffffff" stroke-width="1.1"/><rect x="7.5" y="8.5" width="7" height="5" fill="#4ade80" stroke="#ffffff" stroke-width="1.1"/><path d="M5 7.5v3.5h2.5" stroke="#ffffff" stroke-width="1.1"/></svg>"""

DESKTOP_ICONS = (
    '<div class="desktop-icons">'
    f'<a class="desk-icon" href="/">{ICON_GLOBE}<span>/</span></a>'
    f'<a class="desk-icon" href="/add-user">{ICON_USER}<span>/add-user</span></a>'
    f'<a class="desk-icon" href="/check-db">{ICON_DB}<span>/check-db</span></a>'
    f'<a class="desk-icon" href="/admin">{ICON_DB}<span>/admin</span></a>'
    '</div>'
)

BADGES_HTML = """
<div class="badges">
  <span class="badge b-py"><span>PYTHON</span><span>3.x</span></span>
  <span class="badge b-fl"><span>POWERED</span><span>BY FLASK</span></span>
  <span class="badge b-pg"><span>POSTGRES</span><span>18 DB</span></span>
  <span class="badge b-gn"><span>GUNICORN</span><span>WSGI</span></span>
  <span class="badge b-rn"><span>HOSTED</span><span>RENDER</span></span>
</div>
"""

BASE_SCRIPT = """
<script>
  (function () {
    var addr = document.getElementById('addr-url');
    if (addr) {
      addr.textContent = window.location.href;
    }
    function tick() {
      var el = document.getElementById('tray-clock');
      if (!el) return;
      var d = new Date();
      var h = String(d.getHours()).padStart(2, '0');
      var m = String(d.getMinutes()).padStart(2, '0');
      el.textContent = h + ':' + m;
    }
    tick();
    setInterval(tick, 15000);
  })();
</script>
"""


def win_top(title: str, icon_svg: str, close_home: bool = False) -> str:
    close_btn = (
        '<a class="win-btn win-btn-close" href="/" aria-label="Close">&#215;</a>'
        if close_home
        else '<span class="win-btn win-btn-close">&#215;</span>'
    )
    return (
        f'{DESKTOP_ICONS}'
        '<div class="window">'
        f'<div class="titlebar"><div class="title-left">{icon_svg}<span>{title}</span></div>'
        '<div class="win-controls">'
        '<span class="win-btn">&#8722;</span>'
        '<span class="win-btn">&#9633;</span>'
        f'{close_btn}'
        '</div></div>'
        '<div class="browser-bar">'
        '<div class="nav-btns">'
        '<button type="button" class="nav-btn" onclick="history.back()">&#8592;</button>'
        '<button type="button" class="nav-btn" onclick="history.forward()">&#8594;</button>'
        '<button type="button" class="nav-btn" onclick="location.reload()">&#8635;</button>'
        '</div>'
        f'<div class="address-box">{ICON_LOCK}<span id="addr-url">https://smp-001.onrender.com/</span></div>'
        '</div>'
        '<div class="win-body"><div class="card"><div class="retro-stripe"></div>'
    )


def win_bottom(title: str, icon_svg: str) -> str:
    return (
        f'</div>{BADGES_HTML}</div>'
        '<div class="statusbar">'
        '<span class="status-pane status-grow"><span class="led"></span><span>PostgreSQL</span></span>'
        '<span class="status-pane">UTF-8</span>'
        '<span class="status-pane">Flask</span>'
        '</div></div>'
        '<div class="taskbar">'
        f'<a class="start-btn" href="/">{ICON_WIN}</a>'
        f'<div class="task-tabs"><span class="task-tab">{icon_svg}<span>{title}</span></span></div>'
        f'<div class="tray">{ICON_NET}<span id="tray-clock">--:--</span></div>'
        f'</div>{BASE_SCRIPT}'
    )


INDEX_HTML = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Учебное облачное приложение</title>{BASE_STYLE}</head>
<body>
{win_top("Учебное облачное приложение", ICON_GLOBE, close_home=False)}
  <h1>Какая-то база с пользователями :3</h1>
  <p>Сайтик для практической работы по дисциплине «Современные методы программирования»</p>
  <div class="actions">
    <a class="btn btn-primary" href="/add-user">Добавить пользователя</a>
    <a class="btn" href="/check-db">Проверка состояния БД</a>
    <a class="btn" href="/admin">Список пользователей</a>
  </div>
{win_bottom("Учебное облачное приложение", ICON_GLOBE)}
</body></html>"""

REGISTER_HTML = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Регистрация</title>{BASE_STYLE}</head>
<body>
{win_top("Регистрация", ICON_USER, close_home=True)}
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
{win_bottom("Регистрация", ICON_USER)}
</body></html>"""

ADMIN_HTML = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Пользователи</title>{BASE_STYLE}</head>
<body>
{win_top("Пользователи", ICON_DB, close_home=True)}
  <h1>Зарегистрированные пользователи</h1>
  <p class="muted">Данные загружены из облачной PostgreSQL (хеши паролей скрыты)</p>
  {{% if error %}}<div class="msg err">{{{{ error }}}}</div>{{% else %}}
  <div class="table-wrap">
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
  </div>
  <p class="muted">Всего пользователей: {{{{ users|length }}}}</p>
  {{% endif %}}
  <div class="actions"><a class="btn" href="/">На главную</a></div>
{win_bottom("Пользователи", ICON_DB)}
</body></html>"""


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