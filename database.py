import sqlite3
from datetime import datetime

def init_db():
    # Подключаемся к файлу budget.db (он создастся сам)
    conn = sqlite3.connect("budget.db")
    cur = conn.cursor()
    
    # Таблица для бюджетов (месяц и общая сумма)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT UNIQUE NOT NULL,
            amount REAL NOT NULL
        )
    """)
    
    # Таблица для категорий внутри бюджета
    cur.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            budget_month TEXT NOT NULL,
            name TEXT NOT NULL,
            limit_amount REAL NOT NULL,
            FOREIGN KEY (budget_month) REFERENCES budgets(month)
        )
    """)
    
    # Таблица для транзакций (трат)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            budget_month TEXT NOT NULL,
            category_name TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

# Функция для сохранения бюджета
def save_budget(month, amount):
    conn = sqlite3.connect("budget.db")
    cur = conn.cursor()
    try:
        # Если бюджет на этот месяц уже есть, обновляем сумму
        cur.execute("""
            INSERT INTO budgets (month, amount) VALUES (?, ?)
            ON CONFLICT(month) DO UPDATE SET amount = excluded.amount
        """, (month, amount))
        conn.commit()
        return True
    except Exception as e:
        print(f"Ошибка: {e}")
        return False
    finally:
        conn.close()

# Функция для получения бюджета
def get_budget(month):
    conn = sqlite3.connect("budget.db")
    cur = conn.cursor()
    cur.execute("SELECT amount FROM budgets WHERE month = ?", (month,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# Сохранить категорию
def save_category(budget_month, name, limit_amount):
    conn = sqlite3.connect("budget.db")
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO categories (budget_month, name, limit_amount) VALUES (?, ?, ?)",
        (budget_month, name, limit_amount)
    )
    conn.commit()
    conn.close()

# Получить категории для бюджета
def get_categories(budget_month):
    conn = sqlite3.connect("budget.db")
    cur = conn.cursor()
    cur.execute("SELECT name, limit_amount FROM categories WHERE budget_month = ?", (budget_month,))
    rows = cur.fetchall()
    conn.close()
    return rows