#!/usr/bin/env python3
"""Genera un HTML autocontenido con las guías de entrevista en pestañas."""

from __future__ import annotations

import html
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUTPUT = DOCS / "guia-estudio-entrevista.html"

SOURCES = [
    ("gcp-aws", "GCP → AWS", "study-guide-gcp-to-aws.md"),
    ("data-analyst", "Data Analyst", "interview-guide-data-analyst.md"),
    ("star", "Historias STAR", "interview-guide-star.md"),
    ("aws-plan", "AWS: Plan", "aws-interview/00-indice-plan-intensivo.md"),
    ("aws-mapa", "AWS: Mapa y relato", "aws-interview/01-mapa-gcp-a-aws-y-relato.md"),
    ("aws-core", "AWS: S3 + Redshift", "aws-interview/02-s3-y-redshift-core.md"),
    ("aws-sql", "AWS: SQL Redshift", "aws-interview/03-sql-avanzado-redshift.md"),
    ("aws-seg", "AWS: Ingesta, IAM y costos", "aws-interview/04-ingesta-orquestacion-seguridad-costos.md"),
    ("aws-genai", "AWS: GenAI", "aws-interview/05-ia-generativa-en-aws.md"),
    ("aws-parque", "Parque Arauco", "aws-interview/06-parque-arauco-retail-parking.md"),
    ("aws-portafolio", "Portafolio en AWS", "aws-interview/07-portafolio-traducido-a-aws.md"),
    ("aws-cv", "CV y proyectos AWS", "aws-interview/10-cv-experiencia-proyectos-aws.md"),
    ("aws-preguntas", "Preguntas y respuestas", "aws-interview/08-banco-preguntas-respuestas.md"),
    ("aws-simulacros", "Simulacros y checklist", "aws-interview/09-simulacros-y-checklist.md"),
]

INLINE_CODE_RE = re.compile(r"`([^`]+)`")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return text or "seccion"


def inline(text: str) -> str:
    placeholders: list[str] = []

    def stash(value: str) -> str:
        placeholders.append(value)
        return f"\x00{len(placeholders) - 1}\x00"

    def code_repl(match: re.Match[str]) -> str:
        return stash(f"<code>{html.escape(match.group(1))}</code>")

    def link_repl(match: re.Match[str]) -> str:
        label, url = match.group(1), match.group(2)
        safe_url = html.escape(url, quote=True)
        return stash(
            f'<a href="{safe_url}" target="_blank" rel="noopener">{inline(label)}</a>'
        )

    text = INLINE_CODE_RE.sub(code_repl, text)
    text = LINK_RE.sub(link_repl, text)
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", escaped)
    for idx, value in enumerate(placeholders):
        escaped = escaped.replace(f"\x00{idx}\x00", value)
    return escaped


def split_table_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells: list[str] = []
    current: list[str] = []
    in_code = False
    escaped = False
    for char in line:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == "`":
            in_code = not in_code
            current.append(char)
        elif char == "|" and not in_code:
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    cells.append("".join(current).strip())
    return cells


def is_table_separator(line: str) -> bool:
    cells = split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def parse_blocks(markdown_text: str) -> list[dict]:
    lines = markdown_text.splitlines()
    blocks: list[dict] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            blocks.append({"type": "code", "lang": lang, "text": "\n".join(code_lines)})
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            blocks.append(
                {
                    "type": "heading",
                    "level": len(heading.group(1)),
                    "text": heading.group(2).strip(),
                }
            )
            i += 1
            continue

        if re.fullmatch(r"-{3,}|\*{3,}", stripped):
            blocks.append({"type": "hr"})
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and is_table_separator(lines[i + 1]):
            header = split_table_row(stripped)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_table_row(lines[i]))
                i += 1
            blocks.append({"type": "table", "header": header, "rows": rows})
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.append({"type": "quote", "lines": quote_lines})
            continue

        list_match = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if list_match:
            ordered = list_match.group(2) not in ("-", "*")
            items: list[str] = []
            while i < len(lines):
                current = lines[i]
                match = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", current)
                if match and (match.group(2) not in ("-", "*")) == ordered:
                    indent = len(match.group(1).replace("\t", "    "))
                    items.append((indent, match.group(3).strip()))
                    i += 1
                elif current.strip() and current.startswith(" ") and items and not current.lstrip().startswith(("-", "*")):
                    indent, text = items[-1]
                    items[-1] = (indent, f"{text} {current.strip()}")
                    i += 1
                else:
                    break
            blocks.append({"type": "list", "ordered": ordered, "items": items})
            continue

        paragraph: list[str] = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt:
                break
            if (
                nxt.startswith(("#", ">", "|", "```"))
                or re.match(r"^([-*]|\d+\.)\s+", nxt)
                or re.fullmatch(r"-{3,}|\*{3,}", nxt)
            ):
                break
            paragraph.append(nxt)
            i += 1
        blocks.append({"type": "paragraph", "lines": paragraph})

    return blocks


def render_list(items: list[tuple[int, str]], ordered: bool) -> str:
    base_indent = min(indent for indent, _ in items)
    tag = "ol" if ordered else "ul"
    out = [f"<{tag}>"]
    for indent, text in items:
        task = re.match(r"^\[([ xX])\]\s+(.*)$", text)
        css = ""
        body = inline(text)
        if task:
            css = ' class="task"'
            checked = " checked" if task.group(1).lower() == "x" else ""
            body = (
                f'<input type="checkbox" disabled{checked}> '
                f'{inline(task.group(2))}'
            )
        nested = indent > base_indent
        if nested:
            out.append(f'<li class="nested"{css}>{body}</li>')
        else:
            out.append(f"<li{css}>{body}</li>")
    out.append(f"</{tag}>")
    return "\n".join(out)


def render_blocks(blocks: list[dict], prefix: str, collect_toc: list[tuple[int, str, str]]) -> str:
    html_parts: list[str] = []
    for block in blocks:
        kind = block["type"]
        if kind == "heading":
            level = block["level"]
            text = block["text"]
            anchor = f"{prefix}--{slugify(text)}"
            if level in (2, 3):
                collect_toc.append((level, text, anchor))
            html_parts.append(
                f'<h{level} id="{anchor}">{inline(text)}</h{level}>'
            )
        elif kind == "paragraph":
            text = " ".join(block["lines"])
            html_parts.append(f"<p>{inline(text)}</p>")
        elif kind == "quote":
            paragraphs: list[list[str]] = [[]]
            for qline in block["lines"]:
                if qline.strip():
                    paragraphs[-1].append(qline.strip())
                elif paragraphs[-1]:
                    paragraphs.append([])
            body = "".join(
                f"<p>{inline(' '.join(par))}</p>" for par in paragraphs if par
            )
            html_parts.append(f"<blockquote>{body}</blockquote>")
        elif kind == "list":
            html_parts.append(render_list(block["items"], block["ordered"]))
        elif kind == "table":
            head = "".join(f"<th>{inline(cell)}</th>" for cell in block["header"])
            rows = []
            for row in block["rows"]:
                cells = row + [""] * (len(block["header"]) - len(row))
                rows.append(
                    "<tr>"
                    + "".join(f"<td>{inline(cell)}</td>" for cell in cells[: len(block["header"])])
                    + "</tr>"
                )
            html_parts.append(
                '<div class="table-wrap"><table>'
                f"<thead><tr>{head}</tr></thead>"
                f"<tbody>{''.join(rows)}</tbody>"
                "</table></div>"
            )
        elif kind == "code":
            lang_class = f' class="language-{html.escape(block["lang"])}"' if block["lang"] else ""
            html_parts.append(
                '<div class="code-wrap">'
                '<button class="copy-btn" type="button">Copiar</button>'
                f"<pre><code{lang_class}>{html.escape(block['text'])}</code></pre>"
                "</div>"
            )
        elif kind == "hr":
            html_parts.append("<hr>")
    return "\n".join(html_parts)


def extract_tables(markdown_text: str) -> list[list[list[str]]]:
    tables: list[list[list[str]]] = []
    for block in parse_blocks(markdown_text):
        if block["type"] == "table":
            tables.append([block["header"], *block["rows"]])
    return tables


def normalize_key(value: str) -> str:
    value = value.lower()
    value = re.sub(r"`", "", value)
    value = re.sub(r"\(.*?\)", "", value)
    value = re.split(r" / | ↔ ", value)[0]
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def build_compare_html(markdown_map: dict[str, str]) -> str:
    gcp_tables = extract_tables(markdown_map["gcp-aws"])
    da_tables = extract_tables(markdown_map["data-analyst"])

    gcp_equiv = next(table for table in gcp_tables if table[0][0] == "Necesidad")
    da_equiv = next(table for table in da_tables if table[0] == ["GCP", "AWS"])

    da_lookup: dict[str, str] = {}
    for gcp, aws in da_equiv[1:]:
        da_lookup[gcp] = aws

    # Correspondencia explícita entre las filas de ambas tablas para no asociar
    # servicios por coincidencia accidental de texto.
    matches_by_need: dict[str, list[str]] = {
        "Data warehouse serverless": ["BigQuery"],
        "Data lake / archivos": ["Cloud Storage (GCS)"],
        "Transformación SQL": ["dbt-bigquery"],
        "Autenticación local": ["OAuth / ADC local"],
        "Permisos": ["Cuenta de servicio / IAM GCP"],
        "Cómputo serverless": ["Lambda", "Cloud Run"],
        "Orquestación": ["Cloud Composer (Airflow)"],
        "Colas / eventos": ["Pub/Sub"],
        "Secrets": ["Secret Manager"],
        "Scheduler": ["Cloud Scheduler"],
        "Logs/monitoreo": ["Cloud Logging/Monitoring"],
        "Contenedores": ["GKE"],
    }
    # La fila de cómputo serverless agrupa dos servicios de la guía resumida.
    compute_lookup = {
        "Lambda": da_lookup.get("Cloud Functions", ""),
        "Cloud Run": da_lookup.get("Cloud Run", ""),
    }
    used_labels: set[str] = set()
    merged_rows = []
    for row in gcp_equiv[1:]:
        necesidad, gcp, aws_guide, comentario = (row + [""] * 4)[:4]
        labels = matches_by_need.get(necesidad, [])
        if necesidad == "Cómputo serverless":
            match = " / ".join(
                part for part in (compute_lookup["Lambda"], compute_lookup["Cloud Run"]) if part
            )
        else:
            match = "; ".join(da_lookup[label] for label in labels if label in da_lookup)
        used_labels.update(label for label in labels if label in da_lookup)
        # Las claves de Cómputo serverless se resuelven por compute_lookup.
        if necesidad == "Cómputo serverless":
            used_labels.update(["Cloud Functions", "Cloud Run"])
        merged_rows.append(
            "".join(
                [
                    "<tr>",
                    f"<td>{inline(necesidad)}</td>",
                    f"<td>{inline(gcp)}</td>",
                    f"<td>{inline(aws_guide)}</td>",
                    f"<td>{inline(match) if match else '—'}</td>",
                    f"<td>{inline(comentario)}</td>",
                    "</tr>",
                ]
            )
        )

    extra_needs = {
        "Vertex AI / Gemini": "IA generativa / LLM",
        "Cloud SQL / AlloyDB": "Base de datos relacional",
    }
    for original, value in da_lookup.items():
        if original in used_labels:
            continue
        merged_rows.append(
            "".join(
                [
                    "<tr>",
                    f"<td>{inline(extra_needs.get(original, '—'))}</td>",
                    f"<td>{inline(original)}</td>",
                    "<td>—</td>",
                    f"<td>{inline(value)}</td>",
                    "<td>Solo en la guía Data Analyst</td>",
                    "</tr>",
                ]
            )
        )

    coverage_rows = [
        ("SQL avanzado", "Sección 4 (dialectos SQL) y sección 6", "Checklist SQL y sección 3", "Sección 4 (preguntas técnicas)", "Módulos 02 y 03 (SQL en Redshift) + módulo 08"),
        ("Dashboards y KPIs", "Sección 1 (pitch del proyecto)", "Sección 1 y recorrido del dashboard", "STAR 2 (dashboard para decisión)", "Módulo 06 (dashboards y KPIs)"),
        ("Patrones y oportunidades", "Sección 1 y 6", "Sección 3 (decisiones y limitaciones)", "STAR 1 y sección 3", "Módulo 06 (preguntas de negocio)"),
        ("AWS y Redshift", "Secciones 2, 3 y 4", "Sección 2 (traducción GCP → AWS)", "STAR 4", "Módulos 01, 02 y 04"),
        ("Levantamiento de requerimientos", "Método de traducción (sección 5)", "Sección 1 y 3", "STAR 1 y framework de 6 preguntas", "Módulo 06 (framework de 6 preguntas)"),
        ("Calidad y confiabilidad", "Sección 3 y 4", "Checklist SQL y sección 3", "STAR 3", "Módulos 03, 04 y 06"),
        ("IA generativa (Gemini)", "Sección 3 y 6", "Sección 1 y 3", "STAR 5", "Módulo 05 (Bedrock, guardrails y text-to-SQL)"),
        ("Tableau", "Sección 3 (visualización)", "Sección 3 (recorrido del dashboard)", "STAR 2", "Módulo 06 (Tableau vs QuickSight)"),
        ("Agile, Jira y Confluence", "—", "Sección 1", "STAR 6", "Módulo 06 (Jira y Confluence)"),
        ("Plus parking / Ley 20.967", "Sección 1 y 6", "Sección 3", "STAR 1 y sección 5", "Módulos 06 y 07 (parking y portafolio)"),
        ("Experiencia y proyectos del CV", "—", "Sección 1", "—", "Módulo 10 (CV: CSA, BBosch, Codelium y proyectos)"),
    ]
    coverage_html = "".join(
        "<tr>"
        + "".join(f"<td>{inline(cell)}</td>" for cell in row)
        + "</tr>"
        for row in coverage_rows
    )

    return f"""
<section class="compare-intro">
  <h2 id="comparar--equivalencias">Equivalencias GCP → AWS lado a lado</h2>
  <p>Comparación de los dos mapeos de servicios incluidos en las guías. La columna «Guía GCP → AWS» usa la tabla ampliada de <code>study-guide-gcp-to-aws.md</code>; la columna «Guía Data Analyst» usa la tabla resumida de <code>interview-guide-data-analyst.md</code>.</p>
</section>
<div class="table-wrap compare-table">
<table>
  <thead>
    <tr><th>Necesidad</th><th>GCP</th><th>AWS (guía GCP → AWS)</th><th>AWS (guía Data Analyst)</th><th>Comentario para entrevista</th></tr>
  </thead>
  <tbody>{''.join(merged_rows)}</tbody>
</table>
</div>

<section class="compare-intro">
  <h2 id="comparar--cobertura">Cobertura de requisitos de la oferta</h2>
  <p>Mapa rápido de cada requisito del cargo contra las secciones donde se cubre en las tres guías.</p>
</section>
<div class="table-wrap compare-table">
<table>
  <thead>
    <tr><th>Requisito</th><th>Guía GCP → AWS</th><th>Guía Data Analyst</th><th>Guía Historias STAR</th><th>Guía AWS (módulos)</th></tr>
  </thead>
  <tbody>{coverage_html}</tbody>
</table>
</div>
"""


CSS = """
:root {
  --bg: #f6f7f9;
  --panel: #ffffff;
  --text: #1c2430;
  --muted: #5b6776;
  --border: #dde2e8;
  --accent: #0f5ea8;
  --accent-soft: #e8f1fb;
  --code-bg: #f1f4f8;
  --table-head: #eef2f6;
  --mark: #ffe58a;
  --shadow: 0 1px 2px rgba(16, 24, 40, 0.06);
}
[data-theme="dark"] {
  --bg: #12161c;
  --panel: #1a2029;
  --text: #e6eaf0;
  --muted: #9aa6b5;
  --border: #2c3542;
  --accent: #6db3f2;
  --accent-soft: #1f2c3b;
  --code-bg: #11161d;
  --table-head: #212a35;
  --mark: #7a5d00;
  --shadow: none;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  background: var(--bg);
  color: var(--text);
  line-height: 1.6;
}
.topbar {
  position: sticky;
  top: 0;
  z-index: 20;
  background: var(--panel);
  border-bottom: 1px solid var(--border);
  box-shadow: var(--shadow);
}
.topbar-inner {
  max-width: 1280px;
  margin: 0 auto;
  padding: 10px 20px 0;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}
.brand { font-weight: 700; font-size: 15px; margin-right: auto; }
.tools { display: flex; gap: 8px; align-items: center; }
.search-input {
  width: 220px;
  padding: 7px 10px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg);
  color: var(--text);
  font-size: 13px;
}
.search-count { font-size: 12px; color: var(--muted); min-width: 48px; }
.btn {
  padding: 7px 11px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--panel);
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
}
.btn:hover { background: var(--accent-soft); }
.tabs {
  max-width: 1280px;
  margin: 8px auto 0;
  padding: 0 20px;
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.tab-btn {
  border: none;
  background: transparent;
  color: var(--muted);
  padding: 10px 14px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  border-bottom: 3px solid transparent;
}
.tab-btn[aria-selected="true"] {
  color: var(--accent);
  border-bottom-color: var(--accent);
}
.layout {
  max-width: 1280px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr);
  gap: 24px;
  padding: 24px 20px 60px;
}
.sidebar {
  position: sticky;
  top: 118px;
  align-self: start;
  max-height: calc(100vh - 140px);
  overflow-y: auto;
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px;
  box-shadow: var(--shadow);
}
.sidebar h2 {
  margin: 0 0 8px;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muted);
}
.toc { list-style: none; padding: 0; margin: 0; }
.toc li { margin: 2px 0; }
.toc li.level-3 { padding-left: 12px; font-size: 13px; }
.toc a {
  color: var(--text);
  text-decoration: none;
  display: block;
  padding: 3px 6px;
  border-radius: 6px;
  font-size: 13.5px;
}
.toc a:hover { background: var(--accent-soft); color: var(--accent); }
.content {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 30px 38px 46px;
  box-shadow: var(--shadow);
  min-width: 0;
  overflow-wrap: break-word;
}
.tab-panel[hidden] { display: none; }
.tab-panel h1 { font-size: 28px; line-height: 1.25; margin: 0 0 16px; }
.tab-panel h2 { font-size: 21px; margin: 32px 0 12px; padding-top: 8px; border-top: 1px solid var(--border); }
.tab-panel h3 { font-size: 17px; margin: 22px 0 8px; }
.tab-panel p { margin: 10px 0; }
.tab-panel ul, .tab-panel ol { padding-left: 22px; }
.tab-panel li { margin: 6px 0; }
.tab-panel li.nested { margin-left: 18px; }
.tab-panel li.task { list-style: none; margin-left: -18px; }
a { color: var(--accent); }
blockquote {
  margin: 14px 0;
  padding: 12px 16px;
  border-left: 4px solid var(--accent);
  background: var(--accent-soft);
  border-radius: 0 8px 8px 0;
}
blockquote p { margin: 6px 0; }
code {
  background: var(--code-bg);
  padding: 1px 5px;
  border-radius: 5px;
  font-size: 0.9em;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
pre {
  background: var(--code-bg);
  padding: 14px 16px;
  border-radius: 8px;
  overflow-x: auto;
  border: 1px solid var(--border);
}
pre code { padding: 0; background: transparent; }
.code-wrap { position: relative; }
.copy-btn {
  position: absolute;
  top: 8px;
  right: 8px;
  padding: 4px 8px;
  font-size: 11px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--panel);
  color: var(--muted);
  cursor: pointer;
}
.table-wrap { overflow-x: auto; margin: 14px 0; border: 1px solid var(--border); border-radius: 10px; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th, td { text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
thead th { background: var(--table-head); font-weight: 600; }
tbody tr:last-child td { border-bottom: none; }
hr { border: none; border-top: 1px solid var(--border); margin: 24px 0; }
mark.search-hit { background: var(--mark); color: inherit; padding: 0 1px; border-radius: 2px; }
.compare-intro p { color: var(--muted); }
.compare-table td:first-child { font-weight: 600; }
@media (max-width: 940px) {
  .layout { grid-template-columns: 1fr; padding: 16px; }
  .sidebar { position: static; max-height: none; order: 2; }
  .content { padding: 20px; }
  .search-input { width: 150px; }
}
@media print {
  .topbar, .sidebar, .copy-btn, .search-count { display: none !important; }
  body { background: white; color: black; }
  .layout { display: block; max-width: none; padding: 0; }
  .content { border: none; box-shadow: none; padding: 0; }
  .tab-panel[hidden] { display: none; }
  .table-wrap { overflow: visible; }
  a { color: black; text-decoration: none; }
}
"""

JS = """
(function () {
  const tabButtons = Array.from(document.querySelectorAll('.tab-btn'));
  const panels = Array.from(document.querySelectorAll('.tab-panel'));
  const toc = document.getElementById('toc');
  const searchInput = document.getElementById('search');
  const searchCount = document.getElementById('search-count');
  const themeBtn = document.getElementById('theme-toggle');
  const printBtn = document.getElementById('print-btn');
  const hashes = { 'gcp-aws': 'gcp-aws', 'data-analyst': 'data-analyst', 'star': 'star', 'comparar': 'comparar' };
  let activeTab = 'gcp-aws';

  function buildToc(tab) {
    const panel = document.getElementById(tab);
    if (!panel) return;
    const items = panel.querySelectorAll('h2, h3');
    const ul = document.createElement('ul');
    ul.className = 'toc';
    items.forEach(function (heading) {
      const li = document.createElement('li');
      li.className = 'level-' + heading.tagName.substring(1);
      const a = document.createElement('a');
      a.href = '#' + heading.id;
      a.textContent = heading.textContent;
      a.addEventListener('click', function (event) {
        event.preventDefault();
        heading.scrollIntoView({ behavior: 'smooth', block: 'start' });
        history.replaceState(null, '', '#' + tab);
      });
      li.appendChild(a);
      ul.appendChild(li);
    });
    toc.innerHTML = '';
    toc.appendChild(ul);
  }

  function showTab(tab) {
    if (!document.getElementById(tab)) tab = 'gcp-aws';
    activeTab = tab;
    tabButtons.forEach(function (btn) {
      var selected = btn.dataset.tab === tab;
      btn.setAttribute('aria-selected', selected ? 'true' : 'false');
      btn.tabIndex = selected ? 0 : -1;
    });
    panels.forEach(function (panel) {
      panel.hidden = panel.id !== tab;
    });
    buildToc(tab);
    history.replaceState(null, '', '#' + tab);
    clearSearch();
    window.scrollTo({ top: 0 });
  }

  tabButtons.forEach(function (btn) {
    btn.addEventListener('click', function () { showTab(btn.dataset.tab); });
    btn.addEventListener('keydown', function (event) {
      var idx = tabButtons.indexOf(btn);
      if (event.key === 'ArrowRight') {
        event.preventDefault();
        tabButtons[(idx + 1) % tabButtons.length].focus();
      } else if (event.key === 'ArrowLeft') {
        event.preventDefault();
        tabButtons[(idx - 1 + tabButtons.length) % tabButtons.length].focus();
      }
    });
  });

  function clearSearch() {
    const panel = document.getElementById(activeTab);
    if (!panel) return;
    panel.querySelectorAll('mark.search-hit').forEach(function (mark) {
      const parent = mark.parentNode;
      parent.replaceChild(document.createTextNode(mark.textContent), mark);
      parent.normalize();
    });
    searchCount.textContent = '';
  }

  function highlightText(node, query, counter) {
    if (node.nodeType === Node.TEXT_NODE) {
      const text = node.nodeValue;
      const lower = text.toLowerCase();
      const q = query.toLowerCase();
      let idx = lower.indexOf(q);
      if (idx === -1) return;
      const frag = document.createDocumentFragment();
      let start = 0;
      while (idx !== -1) {
        frag.appendChild(document.createTextNode(text.slice(start, idx)));
        const mark = document.createElement('mark');
        mark.className = 'search-hit';
        mark.textContent = text.slice(idx, idx + q.length);
        frag.appendChild(mark);
        counter.count += 1;
        start = idx + q.length;
        idx = lower.indexOf(q, start);
      }
      frag.appendChild(document.createTextNode(text.slice(start)));
      node.parentNode.replaceChild(frag, node);
    } else if (node.nodeType === Node.ELEMENT_NODE) {
      if (node.tagName === 'SCRIPT' || node.tagName === 'STYLE') return;
      Array.from(node.childNodes).forEach(function (child) {
        highlightText(child, query, counter);
      });
    }
  }

  searchInput.addEventListener('input', function () {
    clearSearch();
    const query = searchInput.value.trim();
    if (!query) return;
    const panel = document.getElementById(activeTab);
    const counter = { count: 0 };
    highlightText(panel, query, counter);
    searchCount.textContent = counter.count + ' coincidencias';
    const first = panel.querySelector('mark.search-hit');
    if (first) first.scrollIntoView({ behavior: 'smooth', block: 'center' });
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === '/' && document.activeElement !== searchInput) {
      event.preventDefault();
      searchInput.focus();
    }
    if (event.key === 'Escape' && document.activeElement === searchInput) {
      searchInput.value = '';
      clearSearch();
      searchInput.blur();
    }
  });

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    themeBtn.textContent = theme === 'dark' ? 'Tema claro' : 'Tema oscuro';
    try { localStorage.setItem('guide-theme', theme); } catch (e) {}
  }
  themeBtn.addEventListener('click', function () {
    const current = document.documentElement.getAttribute('data-theme');
    applyTheme(current === 'dark' ? 'light' : 'dark');
  });
  try {
    const saved = localStorage.getItem('guide-theme');
    if (saved) applyTheme(saved);
  } catch (e) {}

  printBtn.addEventListener('click', function () { window.print(); });

  document.querySelectorAll('.copy-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const code = btn.parentNode.querySelector('code');
      if (!code) return;
      navigator.clipboard.writeText(code.textContent).then(function () {
        const original = btn.textContent;
        btn.textContent = 'Copiado';
        setTimeout(function () { btn.textContent = original; }, 1200);
      });
    });
  });

  window.addEventListener('hashchange', function () {
    const hash = window.location.hash.replace('#', '');
    if (hashes[hash]) showTab(hash);
  });

  const initial = window.location.hash.replace('#', '');
  showTab(hashes[initial] ? initial : 'gcp-aws');
})();
"""


def build() -> None:
    panels_html = []
    markdown_map: dict[str, str] = {}
    toc_data = []

    for tab_id, label, filename in SOURCES:
        source = (DOCS / filename).read_text(encoding="utf-8")
        markdown_map[tab_id] = source
        toc: list[tuple[int, str, str]] = []
        body = render_blocks(parse_blocks(source), tab_id, toc)
        toc_data.append({"id": tab_id, "label": label, "toc": toc})
        panels_html.append(
            f'<section class="tab-panel" id="{tab_id}" role="tabpanel" aria-label="{html.escape(label)}" hidden>\n{body}\n</section>'
        )

    compare_html = build_compare_html(markdown_map)
    panels_html.append(
        f'<section class="tab-panel" id="comparar" role="tabpanel" aria-label="Comparar" hidden>\n'
        f"<h1>Comparar guías</h1>\n{compare_html}\n</section>"
    )

    tab_labels = [*[(tab_id, label) for tab_id, label, _ in SOURCES], ("comparar", "Comparar")]
    tabs_html = "\n".join(
        f'<button class="tab-btn" role="tab" data-tab="{tab_id}" aria-controls="{tab_id}" '
        f'aria-selected="{"true" if tab_id == "gcp-aws" else "false"}">{html.escape(label)}</button>'
        for tab_id, label in tab_labels
    )

    document = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Guía de estudio — Entrevista técnica Data Analyst (GCP → AWS)</title>
<style>{CSS}</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-inner">
    <div class="brand">Guía de estudio — Entrevista Data Analyst</div>
    <div class="tools">
      <input id="search" class="search-input" type="search" placeholder="Buscar en la guía activa (/)" aria-label="Buscar en la guía activa">
      <span id="search-count" class="search-count" aria-live="polite"></span>
      <button id="theme-toggle" class="btn" type="button">Tema oscuro</button>
      <button id="print-btn" class="btn" type="button">Imprimir</button>
    </div>
  </div>
  <nav class="tabs" role="tablist" aria-label="Guías">
    {tabs_html}
  </nav>
</header>
<div class="layout">
  <aside class="sidebar" aria-label="Índice">
    <h2>Contenido</h2>
    <nav id="toc"></nav>
  </aside>
  <main class="content">
    {''.join(panels_html)}
  </main>
</div>
<script>{JS}</script>
</body>
</html>
"""

    OUTPUT.write_text(document, encoding="utf-8")
    print(f"Generado: {OUTPUT} ({OUTPUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build()
