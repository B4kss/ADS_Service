from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from data_io import TABLES_ORDER, export_all_tables

try:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
except ImportError as exc:  # pragma: no cover
    raise ImportError("Установите reportlab: python -m pip install reportlab") from exc

ALLOWED_ROLES = {"director", "manager"}

ROLE_TITLES = {
    "director": "Программный директор",
    "manager": "Менеджер",
}

TABLE_TITLES = {
    "users": "4.1. Пользователи",
    "companies": "4.2. Компании заказчиков",
    "programs": "4.3. Передачи (эфирная сетка)",
    "prices": "4.4. Цены на рекламу",
    "agent_rates": "4.5. Ставки агентов",
    "requests": "4.6. Заявки на рекламу",
    "invoices": "4.7. Счета",
}

COLUMN_LABELS: dict[str, dict[str, str]] = {
    "users": {
        "id": "ID",
        "username": "Логин",
        "password": "Пароль",
        "full_name": "ФИО",
        "role": "Роль",
        "phone": "Телефон",
        "contact_person": "Контактное лицо",
    },
    "companies": {
        "id": "ID",
        "user_id": "ID владельца",
        "company_name": "Компания",
        "bank_details": "Банковские реквизиты",
        "phone": "Телефон",
        "contact_person": "Контакт",
    },
    "programs": {
        "id": "ID",
        "title": "Название",
        "air_date": "Дата эфира",
        "air_time": "Время",
        "dur_minutes": "Длит. (мин)",
        "rating": "Рейтинг",
        "status": "Статус",
    },
    "prices": {
        "id": "ID",
        "prog_id": "ID передачи",
        "price_per_min": "Цена/мин (руб.)",
        "note": "Комментарий",
        "updated_at": "Обновлено",
    },
    "agent_rates": {
        "id": "ID",
        "agent_id": "ID агента",
        "comm_percent": "Комиссия (%)",
    },
    "requests": {
        "id": "ID",
        "company_id": "ID компании",
        "prog_id": "ID передачи",
        "ad_dur": "Ролик (сек)",
        "req_date": "Дата заявки",
        "air_date": "Дата эфира",
        "status": "Статус",
        "assigned_agent": "Агент",
        "ag_approved": "Агент ✓",
        "man_approved": "Менеджер ✓",
        "total_cost": "Стоимость",
        "notes": "Комментарий",
    },
    "invoices": {
        "id": "ID",
        "req_id": "ID заявки",
        "manager_id": "ID менеджера",
        "amount": "Сумма (руб.)",
        "created_at": "Создан",
        "due_date": "Срок оплаты",
        "paid": "Оплачен",
        "paid_at": "Дата оплаты",
    },
}

STATUS_LABELS = {
    "director": "директор",
    "manager": "менеджер",
    "agent": "агент",
    "client": "заказчик",
    "planned": "запланирована",
    "canceled": "отменена",
    "replaced": "заменена",
    "new": "новая",
    "ag_approved": "подтв. агентом",
    "man_approved": "подтв. менеджером",
    "invoiced": "выставлен счёт",
}


class PdfReportError(Exception):
    """Ошибка формирования PDF-отчёта."""
    pass


def _register_cyrillic_font() -> str:
    candidates = [
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf"),
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "segoeui.ttf"),
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "times.ttf"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            font_name = "AppCyrillic"
            if font_name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(font_name, path))
            return font_name
    raise PdfReportError(
        "Не найден системный шрифт с кириллицей (Arial/Segoe UI). "
        "Установите шрифт Windows или запустите приложение на Windows."
    )


def _ensure_role(role: str) -> None:
    if role not in ALLOWED_ROLES:
        raise PdfReportError("PDF-отчёт доступен только программному директору и менеджеру.")


def _fmt_cell(table: str, col: str, value: Any) -> str:
    if value is None:
        return "—"
    if table == "users" and col == "password":
        return "••••••••"
    if col in ("ag_approved", "man_approved", "paid"):
        return "да" if int(value) == 1 else "нет"
    if col == "role" and str(value) in STATUS_LABELS:
        return STATUS_LABELS[str(value)]
    if col == "status" and str(value) in STATUS_LABELS:
        return STATUS_LABELS[str(value)]
    if isinstance(value, float):
        if col in ("price_per_min", "total_cost", "amount", "rating", "comm_percent"):
            return f"{value:,.2f}".replace(",", " ")
        return str(value)
    text = str(value)
    if len(text) > 48 and col in ("bank_details", "notes", "note"):
        return text[:45] + "..."
    return text


def _build_table_data(table_name: str, rows: list[dict[str, Any]]) -> tuple[list[str], list[list[str]]]:
    if not rows:
        cols = list(COLUMN_LABELS[table_name].keys())
        headers = [COLUMN_LABELS[table_name][c] for c in cols]
        return headers, [["Нет записей"] + [""] * (len(headers) - 1)]

    cols = list(rows[0].keys())
    headers = [COLUMN_LABELS[table_name].get(c, c) for c in cols]
    body = []
    for row in rows:
        body.append([_fmt_cell(table_name, c, row.get(c)) for c in cols])
    return headers, body


def export_readable_pdf(
    db,
    path: str,
    *,
    role: str,
    full_name: str,
) -> dict[str, int]:
    """
    Сохраняет читабельный PDF со всеми таблицами БД.
    role — 'director' или 'manager'.
    """
    _ensure_role(role)
    font_name = _register_cyrillic_font()
    payload = export_all_tables(db)
    tables = payload["tables"]
    counts = {name: len(tables[name]) for name in TABLES_ORDER}

    page_size = landscape(A4) if any(len(tables[n]) > 0 and len(tables[n][0]) > 6 for n in TABLES_ORDER) else A4
    doc = SimpleDocTemplate(
        path,
        pagesize=page_size,
        leftMargin=1.2 * cm,
        rightMargin=1.2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="Отчёт по данным телекомпании",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=16,
        alignment=TA_CENTER,
        spaceAfter=12,
    )
    section_style = ParagraphStyle(
        "SectionTitle",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=12,
        spaceBefore=10,
        spaceAfter=6,
        textColor=colors.HexColor("#1d3b62"),
    )
    normal_style = ParagraphStyle(
        "ReportNormal",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=9,
        leading=12,
    )

    story = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    role_title = ROLE_TITLES.get(role, role)

    story.append(Paragraph("Учёт рекламы телекомпании", title_style))
    story.append(Paragraph("Сводный отчёт по данным системы", normal_style))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(f"Дата формирования: {now}", normal_style))
    story.append(Paragraph(f"Сформировал: {full_name} ({role_title})", normal_style))
    story.append(Spacer(1, 0.4 * cm))

    summary_parts = [f"{TABLE_TITLES[t].split('. ', 1)[1]}: {counts[t]}" for t in TABLES_ORDER]
    story.append(Paragraph("Краткая сводка: " + "; ".join(summary_parts) + ".", normal_style))
    story.append(PageBreak())

    for table_name in TABLES_ORDER:
        rows = tables[table_name]
        story.append(Paragraph(TABLE_TITLES[table_name], section_style))
        story.append(Paragraph(f"Записей в таблице: {len(rows)}", normal_style))
        story.append(Spacer(1, 0.2 * cm))

        headers, body = _build_table_data(table_name, rows)
        data = [headers] + body

        col_count = len(headers)
        avail_width = doc.width
        col_width = avail_width / max(col_count, 1)
        tbl = Table(data, colWidths=[col_width] * col_count, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("FONT", (0, 0), (-1, -1), font_name, 8),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1d3b62")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9bb0d3")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4fb")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(tbl)
        story.append(PageBreak())

    doc.build(story)
    return counts