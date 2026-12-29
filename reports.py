"""Searchable report preview and PDF / Excel export."""

from __future__ import annotations

import os
import sqlite3
import sys
import tkinter as tk
from datetime import datetime
from html import escape
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Any

from animal_management import ANIMAL_SPEC
from breed_management import SPEC as BREED_SPEC
from breeding import SPEC as BREEDING_SPEC
from expenses import INVENTORY_SPEC, SPEC as EXPENSE_SPEC
from feeding import SPEC as FEEDING_SPEC
from health import SPEC as HEALTH_SPEC
from vaccination import SPEC as VACCINATION_SPEC


REPORTS: dict[str, dict[str, Any]] = {
    "report_animals": {**ANIMAL_SPEC, "date_column": ""},
    "report_goats": {**ANIMAL_SPEC, "date_column": "", "category_filter": "Goat"},
    "report_cattle": {**ANIMAL_SPEC, "date_column": "", "category_filter": "Cattle"},
    "report_horses": {**ANIMAL_SPEC, "date_column": "", "category_filter": "Horse"},
    "report_cats": {**ANIMAL_SPEC, "date_column": "", "category_filter": "Cat"},
    "report_dogs": {**ANIMAL_SPEC, "date_column": "", "category_filter": "Dog"},
    "report_breeds": {**BREED_SPEC, "date_column": ""},
    "report_feeding": {**FEEDING_SPEC, "date_column": "feeding_date"},
    "report_health": {**HEALTH_SPEC, "date_column": "checkup_date"},
    "report_vaccination": {**VACCINATION_SPEC, "date_column": "vaccination_date"},
    "report_breeding": {**BREEDING_SPEC, "date_column": "breeding_date"},
    "report_expenses": {**EXPENSE_SPEC, "date_column": "expense_date"},
    "report_expense_summary": {
        "key": "report_expense_summary", "table": "Expenses",
        "primary_key": "expense_category",
        "columns": ("expense_category", "record_count", "total_amount"),
        "search_columns": ("expense_category",), "date_column": "expense_date",
        "aggregate": True,
    },
    "report_inventory": {**INVENTORY_SPEC, "date_column": ""},
}


class ReportsPage(ttk.Frame):
    def __init__(self, app: object) -> None:
        super().__init__(app.content, padding=20)
        self.app = app
        self.search_var = tk.StringVar()
        self.from_var = tk.StringVar()
        self.to_var = tk.StringVar()
        self.report_key = tk.StringVar()
        self.current_rows: list[tuple[Any, ...]] = []
        self._build()
        self.refresh()

    def _build(self) -> None:
        ttk.Label(self, text=self.app.t("reports"), style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        controls = ttk.Frame(self, style="Card.TFrame", padding=12)
        controls.pack(fill="x", pady=(0, 10))
        ttk.Label(controls, text=self.app.t("report_type")).grid(row=0, column=0, sticky="w", padx=(0, 5))
        keys = list(REPORTS)
        self.report_box = ttk.Combobox(
            controls, state="readonly", width=22, textvariable=self.report_key,
            values=[self.app.t(key) for key in keys],
        )
        self.report_box.current(0)
        self.report_box.grid(row=0, column=1, sticky="w", padx=(0, 12))
        self.report_box.bind("<<ComboboxSelected>>", lambda _event: self.refresh())
        self.search_entry = ttk.Entry(controls, textvariable=self.search_var, width=24)
        self.search_entry.grid(row=0, column=2, sticky="ew", padx=(0, 6))
        self.search_entry.bind("<Return>", lambda _event: self.refresh())
        ttk.Button(controls, text=self.app.t("search"), command=self.refresh).grid(row=0, column=3, padx=(0, 10))
        ttk.Label(controls, text=self.app.t("date_from")).grid(row=1, column=0, sticky="w", pady=(10, 0))
        ttk.Entry(controls, textvariable=self.from_var, width=18).grid(row=1, column=1, sticky="w", pady=(10, 0))
        ttk.Label(controls, text=self.app.t("date_to")).grid(row=1, column=2, sticky="w", pady=(10, 0))
        ttk.Entry(controls, textvariable=self.to_var, width=18).grid(row=1, column=3, sticky="w", pady=(10, 0))
        controls.columnconfigure(2, weight=1)

        buttons = ttk.Frame(self)
        buttons.pack(fill="x", pady=(0, 8))
        ttk.Button(buttons, text=self.app.t("filter"), command=self.refresh).pack(side="left")
        ttk.Button(buttons, text=self.app.t("export_pdf"), command=self.export_pdf).pack(side="right", padx=(7, 0))
        ttk.Button(buttons, text=self.app.t("export_excel"), command=self.export_excel).pack(side="right", padx=(7, 0))
        ttk.Button(buttons, text=self.app.t("print"), command=self.print_report).pack(side="right")

        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table_frame, show="headings")
        vertical = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

    def _selected_key(self) -> str:
        selected = self.report_box.current()
        return list(REPORTS)[selected if selected >= 0 else 0]

    @staticmethod
    def _validate_date(value: str) -> bool:
        if not value:
            return True
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            return False
        return True

    def refresh(self) -> None:
        report = REPORTS[self._selected_key()]
        date_from, date_to = self.from_var.get().strip(), self.to_var.get().strip()
        if not self._validate_date(date_from) or not self._validate_date(date_to):
            messagebox.showwarning(self.app.t("app_title"), self.app.t("invalid_date"), parent=self)
            return
        if date_from and date_to and date_from > date_to:
            messagebox.showwarning(self.app.t("app_title"), self.app.t("invalid_date"), parent=self)
            return
        filters = {}
        if report.get("category_filter"):
            filters["category"] = report["category_filter"]
        if report.get("aggregate"):
            clauses = []
            parameters: list[object] = []
            if self.search_var.get().strip():
                clauses.append("expense_category LIKE ?")
                parameters.append(f"%{self.search_var.get().strip()}%")
            if date_from:
                clauses.append("expense_date >= ?")
                parameters.append(date_from)
            if date_to:
                clauses.append("expense_date <= ?")
                parameters.append(date_to)
            where = " WHERE " + " AND ".join(clauses) if clauses else ""
            with self.app.db.connect() as connection:
                rows = connection.execute(
                    """SELECT expense_category,COUNT(*) AS record_count,
                              COALESCE(SUM(amount),0) AS total_amount
                       FROM Expenses""" + where + " GROUP BY expense_category ORDER BY expense_category",
                    parameters,
                ).fetchall()
        else:
            rows = self.app.db.list_rows(
                report["table"], report["columns"], self.search_var.get().strip(),
                report["search_columns"], filters,
                report["date_column"], date_from, date_to,
            )
        self.current_rows = [tuple(row) for row in rows]
        columns = report["columns"]
        self.tree.delete(*self.tree.get_children())
        self.tree.configure(columns=columns)
        for column in columns:
            self.tree.heading(column, text=self.app.t(column))
            self.tree.column(column, width=145, minwidth=80, anchor="w")
        for index, row in enumerate(self.current_rows):
            self.tree.insert("", "end", iid=str(index), values=[
                self.app.localize_value(value) for value in row
            ])

    def _export_directory(self) -> Path:
        directory = Path(__file__).resolve().parent / "reports"
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def export_excel(self) -> None:
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Alignment, Font, PatternFill
            from openpyxl.utils import get_column_letter
        except ImportError as error:
            messagebox.showerror(
                self.app.t("app_title"), f"{self.app.t('dependency_error')}\n{error}", parent=self
            )
            return
        report_key = self._selected_key()
        report = REPORTS[report_key]
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = self.app.t(report_key)[:31]
        worksheet.append([self.app.t(column) for column in report["columns"]])
        for cell in worksheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="2563EB")
            cell.alignment = Alignment(horizontal="center")
        for row in self.current_rows:
            worksheet.append([self.app.localize_value(value) for value in row])
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        for column_index, column in enumerate(report["columns"], start=1):
            samples = [
                len(str(self.app.localize_value(row[column_index - 1])))
                for row in self.current_rows[:300]
            ]
            width = max([len(str(self.app.t(column)))] + samples)
            worksheet.column_dimensions[get_column_letter(column_index)].width = min(width + 3, 42)
        path = self._export_directory() / f"{report_key}_{datetime.now():%Y%m%d_%H%M%S_%f}.xlsx"
        try:
            workbook.save(path)
        except OSError as error:
            messagebox.showerror(self.app.t("app_title"), str(error), parent=self)
            return
        self.app.log_activity(self.app.t("export_excel"), path.name)
        messagebox.showinfo(self.app.t("app_title"), f"{self.app.t('report_exported')}: {path}", parent=self)

    def _tamil_font(self) -> Path | None:
        candidates = [
            Path(__file__).resolve().parent / "fonts" / "NotoSansTamil-Regular.ttf",
            Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "Nirmala.ttf",
            Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "NirmalaUI.ttf",
        ]
        return next((candidate for candidate in candidates if candidate.is_file()), None)

    def export_pdf(self) -> None:
        self.last_export_path = None
        try:
            from reportlab.lib import colors
            from reportlab.lib.enums import TA_LEFT
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.platypus import (
                Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
            )
        except ImportError as error:
            messagebox.showerror(
                self.app.t("app_title"), f"{self.app.t('dependency_error')}\n{error}", parent=self
            )
            return

        report_key = self._selected_key()
        report = REPORTS[report_key]
        font_name = "Helvetica"
        if self.app.language == "ta":
            font_path = self._tamil_font()
            if font_path is None:
                messagebox.showerror(self.app.t("app_title"), self.app.t("no_pdf_font"), parent=self)
                return
            try:
                font_name = "LivestockTamil"
                if font_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
            except (OSError, ValueError) as error:
                messagebox.showerror(self.app.t("app_title"), str(error), parent=self)
                return
            if not pdfmetrics.getFont(font_name).shapable:
                messagebox.showerror(
                    self.app.t("app_title"), self.app.t("tamil_shaping_unavailable"), parent=self
                )
                return

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "FarmReportTitle", parent=styles["Title"], fontName=font_name,
            alignment=TA_LEFT, fontSize=15, leading=20,
            shaping=self.app.language == "ta",
        )
        cell_style = ParagraphStyle(
            "FarmReportCell", parent=styles["Normal"], fontName=font_name,
            fontSize=7, leading=9, wordWrap="CJK",
            shaping=self.app.language == "ta",
        )
        data: list[list[Any]] = [[
            Paragraph(escape(self.app.t(column)), cell_style) for column in report["columns"]
        ]]
        for row in self.current_rows:
            data.append([
                Paragraph(escape(str(self.app.localize_value(value))), cell_style)
                for value in row
            ])
        path = self._export_directory() / f"{report_key}_{datetime.now():%Y%m%d_%H%M%S_%f}.pdf"
        page_size = landscape(A4)
        page_width = page_size[0] - 48
        widths = [page_width / max(1, len(report["columns"]))] * len(report["columns"])
        table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d0d5dd")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f7fb")]),
            ("SHAPING", (0, 0), (-1, -1), self.app.language == "ta"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ]))
        document = SimpleDocTemplate(
            str(path), pagesize=page_size, leftMargin=24, rightMargin=24,
            topMargin=28, bottomMargin=28,
        )
        try:
            document.build([
                Paragraph(escape(self.app.t(report_key)), title_style),
                Paragraph(
                    escape(datetime.now().strftime("%Y-%m-%d %H:%M")),
                    ParagraphStyle("ReportDate", parent=cell_style),
                ),
                Spacer(1, 10), table,
            ])
        except (OSError, ValueError, sqlite3.Error) as error:
            messagebox.showerror(self.app.t("app_title"), str(error), parent=self)
            return
        self.last_export_path = path
        self.app.log_activity(self.app.t("export_pdf"), path.name)
        messagebox.showinfo(self.app.t("app_title"), f"{self.app.t('report_exported')}: {path}", parent=self)

    def print_report(self) -> None:
        self.export_pdf()
        path = getattr(self, "last_export_path", None)
        if path is None or not path.is_file():
            return
        if sys.platform == "win32":
            try:
                os.startfile(str(path), "print")
            except OSError as error:
                messagebox.showerror(self.app.t("app_title"), str(error), parent=self)
        else:
            messagebox.showinfo(self.app.t("app_title"), f"{self.app.t('print_help')}\n{path}", parent=self)


__all__ = ["ReportsPage", "REPORTS"]
