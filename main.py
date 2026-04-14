"""
main.py — NL → SQL production-ready semantic query engine
"""

import ollama
import sqlite3
import difflib
import re

from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from pathlib import Path


# ─────────────────────────────────────────────────────────
# APP SETUP
# ─────────────────────────────────────────────────────────

app = FastAPI(title="store.query")

DB_PATH = Path("store.db")

templates = Jinja2Templates(directory="templates")


# ─────────────────────────────────────────────────────────
# DATABASE CONNECTION
# ─────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ─────────────────────────────────────────────────────────
# SCHEMA INTROSPECTION
# ─────────────────────────────────────────────────────────

def get_schema():

    conn = get_db()

    tables_cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table';"
    )

    tables = [row[0] for row in tables_cursor.fetchall()]

    schema = {}

    for table in tables:

        cols_cursor = conn.execute(
            f"PRAGMA table_info({table});"
        )

        schema[table] = [
            col[1] for col in cols_cursor.fetchall()
        ]

    conn.close()

    return schema


# ─────────────────────────────────────────────────────────
# FOREIGN KEYS AUTO-DETECTION
# ─────────────────────────────────────────────────────────

def get_foreign_keys():

    conn = get_db()

    schema = get_schema()

    fk_text = ""

    for table in schema:

        cursor = conn.execute(
            f"PRAGMA foreign_key_list({table});"
        )

        fks = cursor.fetchall()

        for fk in fks:

            fk_text += (
                f"{table}.{fk[3]} → {fk[2]}.{fk[4]}\n"
            )

    conn.close()

    return fk_text


# ─────────────────────────────────────────────────────────
# SAMPLE VALUES FOR CONTEXT
# ─────────────────────────────────────────────────────────

def get_sample_values(limit=3):

    conn = get_db()

    schema = get_schema()

    sample_text = ""

    for table in schema:

        try:

            cursor = conn.execute(
                f"SELECT * FROM {table} LIMIT {limit}"
            )

            rows = cursor.fetchall()

            if rows:

                sample_text += f"\nSample rows from {table}:\n"

                for row in rows:

                    sample_text += str(dict(row)) + "\n"

        except:
            pass

    conn.close()

    return sample_text


# ─────────────────────────────────────────────────────────
# LOAD PRODUCT NAMES FOR FUZZY MATCHING
# ─────────────────────────────────────────────────────────

def get_product_names():

    conn = get_db()

    try:

        cursor = conn.execute(
            "SELECT name FROM products"
        )

        names = [row[0] for row in cursor.fetchall()]

    except:

        names = []

    conn.close()

    return names


PRODUCT_NAMES = get_product_names()


# ─────────────────────────────────────────────────────────
# NORMALIZE PRODUCT NAMES
# ─────────────────────────────────────────────────────────

def normalize_product_names(question):

    words = question.split()

    matches = difflib.get_close_matches(
        question,
        PRODUCT_NAMES,
        n=3,
        cutoff=0.6
    )

    if matches:

        return matches

    return []


# ─────────────────────────────────────────────────────────
# SAFE SQL VALIDATION
# ─────────────────────────────────────────────────────────

def validate_sql(sql):

    sql_clean = sql.strip().lower()

    if not sql_clean.startswith("select"):
        raise Exception("Only SELECT queries allowed")

    forbidden = [
        "insert",
        "update",
        "delete",
        "drop",
        "alter",
        "truncate"
    ]

    for word in forbidden:

        if word in sql_clean:
            raise Exception("Dangerous SQL detected")


# ─────────────────────────────────────────────────────────
# FAST PATH KEYWORD SQL
# ─────────────────────────────────────────────────────────

NL_TO_SQL = {

    "show all products":
        "SELECT * FROM products",

    "list products":
        "SELECT * FROM products",

    "show all customers":
        "SELECT * FROM customers",

    "list customers":
        "SELECT * FROM customers",

    "cheap products":
        "SELECT * FROM products WHERE price <= 50 ORDER BY price",

    "expensive products":
        "SELECT * FROM products WHERE price > 50 ORDER BY price DESC",
}


EXAMPLE_QUESTIONS = list(NL_TO_SQL.keys())


# ─────────────────────────────────────────────────────────
# LLM TRANSLATOR
# ─────────────────────────────────────────────────────────

def llm_translate(question):

    schema = get_schema()
    fk_text = get_foreign_keys()
    samples = get_sample_values()

    detected_products = normalize_product_names(question)

    schema_text = "\n".join(
        f"{table}({', '.join(cols)})"
        for table, cols in schema.items()
    )

    product_hint = ""

    if detected_products:

        quoted = ", ".join(
            f"'{name}'"
            for name in detected_products
        )

        product_hint = (
            f"\nDetected product names: {quoted}\n"
        )

    prompt = f"""
Convert the following natural language question into SQL.

Database schema:
{schema_text}

Foreign keys:
{fk_text}

{samples}

{product_hint}

Semantic rules:

- If question refers to products use table products
- If question refers to customers use table customers
- If question refers to orders use table orders
- If question asks total sum of products use SUM(products.price)
- If product names appear filter with WHERE name IN (...)
- Use LIKE 'X%' for prefix filters
- Use LIMIT when question asks top N
- Never invent tables
- Never invent columns

Examples:

Question: total price of desk lamp and python book
SQL:
SELECT SUM(price)
FROM products
WHERE name IN ('Desk Lamp', 'Python Book');

Question: products starting with D
SQL:
SELECT *
FROM products
WHERE name LIKE 'D%';

Question: top 3 customers
SQL:
SELECT customers.name,
       SUM(orders.total_price) AS total_spent
FROM customers
JOIN orders ON orders.customer_id = customers.id
GROUP BY customers.name
ORDER BY total_spent DESC
LIMIT 3;

Rules:

- Return ONLY SQL
- SQL must start with SELECT
- No explanation
- No markdown
- Use only schema tables
- Use only schema columns
- Prefer simplest correct query

Question:
{question}
"""

    response = ollama.chat(
        model="mistral",
        messages=[{"role": "user", "content": prompt}],
    )

    sql = response["message"]["content"].strip()

    sql = sql.replace("```sql", "").replace("```", "").strip()

    return sql


# ─────────────────────────────────────────────────────────
# QUESTION TRANSLATOR
# ─────────────────────────────────────────────────────────

def translate_question(question):

    q = question.strip().lower()

    if q in NL_TO_SQL:
        return NL_TO_SQL[q]

    return llm_translate(question)


# ─────────────────────────────────────────────────────────
# REQUEST MODEL
# ─────────────────────────────────────────────────────────

class QuestionRequest(BaseModel):
    question: str


# ─────────────────────────────────────────────────────────
# MAIN UI ROUTE
# ─────────────────────────────────────────────────────────

@app.api_route("/", methods=["GET", "POST"], response_class=HTMLResponse)
def serve_ui(request: Request, question: str = Form(default="")):

    sql = None
    rows = None
    columns = None
    error = None

    if question:

        try:

            sql = translate_question(question)

            validate_sql(sql)

            conn = get_db()

            cursor = conn.execute(sql)

            rows = [dict(row) for row in cursor.fetchall()]

            columns = [
                desc[0]
                for desc in cursor.description
            ]

            conn.close()

        except Exception as e:

            error = str(e)

            sql = None
            rows = None
            columns = None

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "examples": EXAMPLE_QUESTIONS,
            "sql": sql,
            "rows": rows,
            "columns": columns,
            "error": error,
            "question": question,
        },
    )


# ─────────────────────────────────────────────────────────
# JSON API ENDPOINT
# ─────────────────────────────────────────────────────────

@app.post("/query")
def run_query(req: QuestionRequest):

    try:

        sql = translate_question(req.question)

        validate_sql(sql)

        conn = get_db()

        cursor = conn.execute(sql)

        rows = [dict(row) for row in cursor.fetchall()]

        columns = [
            desc[0]
            for desc in cursor.description
        ]

        conn.close()

    except sqlite3.Error as e:

        raise HTTPException(
            status_code=500,
            detail=f"Database error: {e}"
        )

    return {
        "question": req.question,
        "sql": sql,
        "columns": columns,
        "rows": rows,
        "count": len(rows),
    }


# ─────────────────────────────────────────────────────────
# HEALTH CHECK
# ─────────────────────────────────────────────────────────

@app.get("/health")
def health():

    return {
        "status": "ok",
        "db_exists": DB_PATH.exists()
    }