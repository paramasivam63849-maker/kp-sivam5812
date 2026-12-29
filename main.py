"""Launch the Livestock Management System desktop application."""

from __future__ import annotations

import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from animal_management import ANIMAL_PAGES, ANIMAL_SPEC
from app_ui import CrudPage, NotificationsPage, SettingsPage, _enum_key
from breed_management import SPEC as BREED_SPEC
from breeding import SPEC as BREEDING_SPEC
from dashboard import DashboardPage
from database import Database
from expenses import INVENTORY_SPEC, SPEC as EXPENSE_SPEC
from feeding import SPEC as FEEDING_SPEC
from health import SPEC as HEALTH_SPEC
from language import LANGUAGES, translate
from login import LoginPage
from reports import ReportsPage
from vaccination import SPEC as VACCINATION_SPEC


ROOT = Path(__file__).resolve().parent


class LivestockApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.db = Database(ROOT / "livestock.db")
        saved_language = self.db.get_setting("language", "en")
        self.language = saved_language if saved_language in LANGUAGES else "en"
        self.username = ""
        self.current_page = "dashboard"
        self.current_frame: ttk.Frame | None = None
        self.currency_code = self.db.get_setting("currency", "INR").upper()
        self.currency_symbol = self._symbol(self.currency_code)
        self.title(self.t("app_title"))
        self.geometry("1440x900")
        self.minsize(1120, 720)
        self._configure_theme()
        self.show_login()

    def _configure_theme(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        family = "Nirmala UI"
        self.option_add("*Font", (family, 10))
        style.configure(".", font=(family, 10))
        style.configure("TFrame", background="#f3f6fb")
        style.configure("Card.TFrame", background="#ffffff", relief="solid", borderwidth=1)
        style.configure("TLabel", background="#f3f6fb", foreground="#172b4d")
        style.configure("Card.TLabel", background="#ffffff", foreground="#172b4d")
        style.configure("Title.TLabel", font=(family, 19, "bold"), foreground="#102a43")
        style.configure("Subtitle.TLabel", font=(family, 12, "bold"), foreground="#243b53")
        style.configure("Muted.TLabel", foreground="#627d98")
        style.configure("CardValue.TLabel", background="#ffffff", foreground="#155eef", font=(family, 20, "bold"))
        style.configure("Accent.TButton", background="#155eef", foreground="#ffffff", padding=(12, 8))
        style.map("Accent.TButton", background=[("active", "#004eeb")])
        style.configure("Nav.TButton", anchor="w", padding=(13, 8), relief="flat")
        style.map("Nav.TButton", background=[("active", "#e7efff")])
        style.configure("Treeview", rowheight=27, background="#ffffff", fieldbackground="#ffffff")
        style.configure("Treeview.Heading", font=(family, 10, "bold"), padding=6)

    @staticmethod
    def _symbol(currency: str) -> str:
        symbols = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£", "LKR": "Rs.", "AUD": "A$"}
        return symbols.get(currency, currency) + " "

    def t(self, key: str) -> str:
        return translate(self.language, key)

    def localize_value(self, value: object) -> str:
        if value is None:
            return ""
        text = str(value)
        key = _enum_key(text)
        translated = translate(self.language, key)
        return translated if translated != key.replace("_", " ").title() or key in {
            "goat", "cattle", "horse", "cat", "dog", "male", "female", "unknown",
            "healthy", "sick", "under_treatment", "recovered", "scheduled",
            "completed", "overdue", "pregnant", "not_pregnant", "animal_purchase",
            "food", "medical", "vaccination", "maintenance", "other",
            "upcoming_vaccination", "upcoming_medical_checkup", "feeding_reminder",
            "sick_animal", "expected_delivery", "low_food_stock",
        } else text

    def show_login(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        self.title(self.t("app_title"))
        LoginPage(self)

    def set_language(self, language: str) -> None:
        if language not in LANGUAGES:
            return
        self.language = language
        self.db.set_setting("language", language)
        self.title(self.t("app_title"))
        if self.username:
            self._build_shell()
            self.show_page(self.current_page)
        else:
            self.show_login()

    def login(self, username: str) -> None:
        self.username = username
        self.currency_code = self.db.get_setting("currency", "INR").upper()
        self.currency_symbol = self._symbol(self.currency_code)
        self.current_page = "dashboard"
        self._build_shell()
        self.show_page("dashboard")

    def logout(self) -> None:
        self.username = ""
        self.current_frame = None
        self.show_login()

    def _build_shell(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        shell = ttk.Frame(self)
        shell.pack(fill="both", expand=True)
        sidebar = ttk.Frame(shell, width=242, padding=(12, 14), style="Card.TFrame")
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        ttk.Label(sidebar, text=self.t("livestock_brand"), style="Subtitle.TLabel").pack(
            anchor="w", padx=8, pady=(4, 14)
        )
        routes = [
            ("dashboard", "dashboard"),
            ("animal_management", "all_animals"),
            ("goats", "goats"), ("cattle", "cattle"), ("horses", "horses"),
            ("cats", "cats"), ("dogs", "dogs"),
            ("breed_management", "breed_management"),
            ("feeding_management", "feeding_management"),
            ("health_management", "health_management"),
            ("vaccination_management", "vaccination_management"),
            ("breeding_management", "breeding_management"),
            ("expense_management", "expense_management"),
            ("inventory_management", "inventory_management"),
            ("notifications", "notifications"),
            ("reports", "reports"),
            ("settings", "settings"),
        ]
        for label_key, route in routes:
            ttk.Button(
                sidebar, text=self.t(label_key), style="Nav.TButton",
                command=lambda selected=route: self.show_page(selected),
            ).pack(fill="x", pady=1)
        ttk.Button(sidebar, text=self.t("logout"), command=self.logout).pack(
            side="bottom", fill="x", pady=(10, 0)
        )

        main_area = ttk.Frame(shell)
        main_area.pack(side="left", fill="both", expand=True)
        topbar = ttk.Frame(main_area, padding=(18, 9))
        topbar.pack(fill="x")
        ttk.Label(topbar, text=self.t("login_user") + f": {self.username}", style="Muted.TLabel").pack(side="left")
        ttk.Label(topbar, text=self.t("language")).pack(side="right", padx=(10, 5))
        self.language_box = ttk.Combobox(
            topbar, width=12, state="readonly",
            values=[self.t("english"), self.t("tamil")],
        )
        self.language_box.current(0 if self.language == "en" else 1)
        self.language_box.pack(side="right")
        self.language_box.bind("<<ComboboxSelected>>", self._language_changed)
        self.content = ttk.Frame(main_area)
        self.content.pack(fill="both", expand=True)

    def _language_changed(self, event: tk.Event) -> None:
        selected = event.widget.get()
        self.set_language("en" if selected == self.t("english") else "ta")

    def show_page(self, route: str) -> None:
        self.current_page = route
        if self.current_frame is not None:
            self.current_frame.destroy()
        if route == "dashboard":
            frame = DashboardPage(self)
        elif route in {page["key"] for page in ANIMAL_PAGES}:
            page = next(page for page in ANIMAL_PAGES if page["key"] == route)
            frame = CrudPage(self, ANIMAL_SPEC, fixed_category=page["category"])
        elif route == "all_animals":
            frame = CrudPage(self, ANIMAL_SPEC)
        elif route == "breed_management":
            frame = CrudPage(self, BREED_SPEC)
        elif route == "feeding_management":
            frame = CrudPage(self, FEEDING_SPEC)
        elif route == "health_management":
            frame = CrudPage(self, HEALTH_SPEC)
        elif route == "vaccination_management":
            frame = CrudPage(self, VACCINATION_SPEC)
        elif route == "breeding_management":
            frame = CrudPage(self, BREEDING_SPEC)
        elif route == "expense_management":
            frame = CrudPage(self, EXPENSE_SPEC)
        elif route == "inventory_management":
            frame = CrudPage(self, INVENTORY_SPEC)
        elif route == "notifications":
            frame = NotificationsPage(self)
        elif route == "reports":
            frame = ReportsPage(self)
        elif route == "settings":
            frame = SettingsPage(self)
        else:
            frame = DashboardPage(self)
        self.current_frame = frame
        frame.pack(fill="both", expand=True)

    def log_activity(self, action: str, details: str) -> None:
        with self.db.connect() as connection:
            connection.execute(
                "INSERT INTO ActivityLog(action,details) VALUES (?,?)", (action, details)
            )

    def create_backup(self) -> None:
        try:
            path = self.db.backup()
        except (OSError, sqlite3.Error) as error:
            messagebox.showerror(self.t("app_title"), str(error), parent=self)
            return
        messagebox.showinfo(self.t("app_title"), f"{self.t('backup_done')}: {path}", parent=self)


def main() -> None:
    app = LivestockApp()
    app.mainloop()


if __name__ == "__main__":
    main()
