"""Read-only SQL guardrails and optional Gemini text-to-SQL."""

from __future__ import annotations

import os
import re
from typing import Any

MAX_LIMIT = 1000
FORBIDDEN_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "CREATE",
    "TRUNCATE",
    "GRANT",
    "REVOKE",
    "COPY",
    "UNLOAD",
    "CALL",
    "MERGE",
    "VACUUM",
    "REINDEX",
    "LOCK",
    "EXECUTE",
    "PREPARE",
    "DECLARE",
    "SET",
    "RESET",
    "INTO",
}
DEFAULT_MODEL = "gemini-3.8-flash"


def _sanitize(sql: str) -> str:
    """Remove string literal contents and reject SQL comments."""
    out: list[str] = []
    index = 0
    length = len(sql)
    while index < length:
        char = sql[index]
        if char == "'":
            cursor = index + 1
            while cursor < length:
                if sql[cursor] == "'":
                    if cursor + 1 < length and sql[cursor + 1] == "'":
                        cursor += 2
                        continue
                    break
                cursor += 1
            if cursor >= length:
                raise ValueError("unterminated string literal")
            out.append("''")
            index = cursor + 1
            continue
        if char == "-" and index + 1 < length and sql[index + 1] == "-":
            raise ValueError("SQL comments are not allowed")
        if char == "/" and index + 1 < length and sql[index + 1] == "*":
            raise ValueError("SQL comments are not allowed")
        out.append(char)
        index += 1
    return "".join(out)


def _top_level_limit(sanitized: str) -> tuple[int, int] | None:
    """Return (value, end_index) of a top-level LIMIT clause, if present."""
    depth = 0
    index = 0
    length = len(sanitized)
    while index < length:
        char = sanitized[index]
        if char == "(":
            depth += 1
            index += 1
            continue
        if char == ")":
            depth = max(0, depth - 1)
            index += 1
            continue
        if depth == 0 and (char.isalpha() or char == "_"):
            match = re.match(r"[A-Za-z_]+", sanitized[index:])
            assert match is not None
            word = match.group(0)
            if word.upper() == "LIMIT":
                rest = sanitized[index + len(word) :]
                number_match = re.match(r"\s+(\d+)", rest)
                if number_match is None:
                    raise ValueError("LIMIT must be followed by an integer")
                end_index = index + len(word) + number_match.end()
                return int(number_match.group(1)), end_index
            index += len(word)
            continue
        index += 1
    return None


def validate_read_only_sql(sql: str, max_limit: int = MAX_LIMIT) -> str:
    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("SQL must be a non-empty string")
    sanitized = _sanitize(sql)
    statement = sql.strip()
    sanitized_statement = sanitized.strip()
    if sanitized_statement.endswith(";"):
        sanitized_statement = sanitized_statement[:-1].rstrip()
        if statement.endswith(";"):
            statement = statement[:-1].rstrip()
    if ";" in sanitized_statement:
        raise ValueError("multiple SQL statements are not allowed")

    tokens = re.findall(r"[A-Za-z_]+", sanitized_statement.upper())
    if not tokens or tokens[0] not in {"SELECT", "WITH"}:
        raise ValueError("only SELECT or WITH ... SELECT queries are allowed")
    if "SELECT" not in tokens:
        raise ValueError("query must contain a SELECT")
    forbidden = sorted(set(tokens) & FORBIDDEN_KEYWORDS)
    if forbidden:
        raise ValueError(f"forbidden SQL keywords: {', '.join(forbidden)}")

    limit = _top_level_limit(sanitized_statement)
    if limit is None:
        return f"{statement}\nLIMIT {max_limit}"
    limit_value = limit[0]
    if limit_value > max_limit:
        raise ValueError(f"LIMIT {limit_value} exceeds maximum of {max_limit}")
    return statement


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def build_prompt(question: str, schema: str) -> str:
    return (
        "Eres un analista de datos. Genera una unica consulta SQL de solo lectura "
        "(SELECT o WITH ... SELECT) en BigQuery Standard SQL que responda la "
        "pregunta usando solo las tablas y columnas del esquema. Respeta los "
        "valores categóricos indicados en el esquema y la sintaxis de funciones "
        "de BigQuery. No uses comentarios, no generes varias sentencias y no "
        "escribas DML ni DDL. Devuelve solo el SQL.\n\n"
        f"Esquema:\n{schema}\n\n"
        f"Pregunta: {question}"
    )


def generate_sql(
    question: str,
    schema: str,
    client: Any = None,
    model: str | None = None,
) -> str:
    if client is None:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        from google import genai

        client = genai.Client(api_key=api_key)
    prompt = build_prompt(question, schema)
    response = client.models.generate_content(
        model=model or os.environ.get("GEMINI_MODEL", DEFAULT_MODEL),
        contents=prompt,
    )
    text = getattr(response, "text", "") or ""
    return validate_read_only_sql(_strip_code_fences(text))
