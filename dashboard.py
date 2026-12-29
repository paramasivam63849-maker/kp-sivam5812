"""Dashboard page with current statistics, quick actions, and a compact chart."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from database import ANIMAL_CATEGORIES


class DashboardPage(ttk.Frame):
    def __init__(self, app: object) -> None:
        super().__init__(app.content, padding=22)
        self.app = app
        self._build()

    def _build(self) -> None:
        stats = self.app.db.dashboard_stats()
        ttk.Label(self, text=self.app.t("dashboard"), style="Title.TLabel").pack(anchor="w", pady=(0, 16))
        cards = ttk.Frame(self)
        cards.pack(fill="x")
        values = [
            ("total_animals", stats["total"]),
            ("total_goats", stats["categories"].get("Goat", 0)),
            ("total_cattle", stats["categories"].get("Cattle", 0)),
            ("total_horses", stats["categories"].get("Horse", 0)),
            ("total_cats", stats["categories"].get("Cat", 0)),
            ("total_dogs", stats["categories"].get("Dog", 0)),
            ("healthy_animals", stats["healthy"]),
            ("sick_animals", stats["sick"]),
            ("total_expenses", f"{self.app.currency_symbol}{stats['expenses']:,.2f}"),
            ("upcoming_vaccinations", stats["vaccines"]),
        ]
        for index, (key, value) in enumerate(values):
            row, column = divmod(index, 5)
            card = ttk.Frame(cards, style="Card.TFrame", padding=(15, 13))
            card.grid(row=row, column=column, sticky="nsew", padx=(0, 9), pady=3)
            ttk.Label(card, text=self.app.t(key), style="Muted.TLabel", wraplength=130).pack(anchor="w")
            ttk.Label(card, text=str(value), style="CardValue.TLabel").pack(anchor="w", pady=(7, 0))
            cards.columnconfigure(column, weight=1)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, pady=(18, 12))
        chart_panel = ttk.Frame(body, style="Card.TFrame", padding=16)
        chart_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
        ttk.Label(chart_panel, text=self.app.t("category_statistics"), style="Subtitle.TLabel").pack(anchor="w")
        chart = tk.Canvas(chart_panel, height=270, background="#ffffff", highlightthickness=0)
        chart.pack(fill="both", expand=True, pady=(12, 0))
        chart.bind("<Configure>", lambda _event: self._draw_chart(chart, stats["categories"]))
        self._draw_chart(chart, stats["categories"])

        quick = ttk.Frame(body, style="Card.TFrame", padding=16)
        quick.pack(side="left", fill="y")
        ttk.Label(quick, text=self.app.t("quick_actions"), style="Subtitle.TLabel").pack(anchor="w", pady=(0, 10))
        ttk.Button(
            quick, text=self.app.t("add_animal"), style="Accent.TButton",
            command=lambda: self.app.show_page("goats"),
        ).pack(fill="x", pady=5)
        ttk.Button(
            quick, text=self.app.t("view_vaccinations"),
            command=lambda: self.app.show_page("vaccination_management"),
        ).pack(fill="x", pady=5)
        ttk.Button(
            quick, text=self.app.t("create_backup"),
            command=self.app.create_backup,
        ).pack(fill="x", pady=5)

        bottom = ttk.Frame(self, style="Card.TFrame", padding=16)
        bottom.pack(fill="x")
        ttk.Label(bottom, text=self.app.t("recent_activities"), style="Subtitle.TLabel").pack(anchor="w")
        with self.app.db.connect() as connection:
            activity_rows = connection.execute(
                "SELECT action,details,created_at FROM ActivityLog ORDER BY id DESC LIMIT 5"
            ).fetchall()
        if activity_rows:
            for row in activity_rows:
                ttk.Label(
                    bottom,
                    text=f"{row['created_at']}  ·  {row['action']}  ·  {row['details']}",
                    style="Muted.TLabel",
                ).pack(anchor="w", pady=(5, 0))
        else:
            ttk.Label(bottom, text=self.app.t("no_records"), style="Muted.TLabel").pack(anchor="w", pady=(5, 0))

    def _draw_chart(self, canvas: tk.Canvas, values: dict[str, int]) -> None:
        canvas.delete("all")
        width = max(canvas.winfo_width(), 360)
        maximum = max(values.values(), default=0) or 1
        colors = ("#2563eb", "#0f766e", "#d97706", "#7c3aed", "#db2777")
        for index, category in enumerate(ANIMAL_CATEGORIES):
            y = 28 + index * 46
            count = values.get(category, 0)
            label = self.app.t(category.lower())
            canvas.create_text(4, y + 9, text=label, anchor="w", fill="#344054", font=("Nirmala UI", 10))
            x1, x2 = 112, width - 48
            canvas.create_rectangle(x1, y, x2, y + 20, fill="#edf1f7", outline="")
            bar_end = x1 + ((x2 - x1) * count / maximum if count else 0)
            if count:
                canvas.create_rectangle(x1, y, bar_end, y + 20, fill=colors[index], outline="")
            canvas.create_text(width - 35, y + 10, text=str(count), anchor="e", fill="#182230")


__all__ = ["DashboardPage"]
