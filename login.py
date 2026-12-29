"""Administrator first-run setup and sign-in screen."""

from __future__ import annotations

import tkinter as tk
import sqlite3
from tkinter import messagebox, ttk

from language import LANGUAGES


class LoginPage(ttk.Frame):
    def __init__(self, app: object) -> None:
        super().__init__(app)
        self.app = app
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.confirm_var = tk.StringVar()
        self.visible = tk.BooleanVar(value=False)
        self.setup_mode = app.db.setup_required()
        self._build()

    def _build(self) -> None:
        self.pack(fill="both", expand=True)
        panel = ttk.Frame(self, padding=(42, 34), style="Card.TFrame")
        panel.place(relx=0.5, rely=0.48, anchor="center")
        ttk.Label(panel, text=self.app.t("app_title"), style="Title.TLabel").grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 5)
        )
        heading = "setup_title" if self.setup_mode else "login_title"
        ttk.Label(panel, text=self.app.t(heading), style="Subtitle.TLabel").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(0, 14)
        )
        language_box = ttk.Combobox(
            panel, state="readonly", width=18,
            values=[self.app.t("english"), self.app.t("tamil")],
        )
        language_box.current(0 if self.app.language == "en" else 1)
        language_box.grid(row=2, column=1, sticky="ew", pady=(0, 12))
        ttk.Label(panel, text=self.app.t("language")).grid(row=2, column=0, sticky="w", pady=(0, 12))
        language_box.bind("<<ComboboxSelected>>", self._language_changed)

        if self.setup_mode:
            ttk.Label(
                panel, text=self.app.t("setup_help"), wraplength=410,
                style="Muted.TLabel",
            ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(0, 12))
            first_row = 4
        else:
            first_row = 3

        ttk.Label(panel, text=self.app.t("username")).grid(row=first_row, column=0, sticky="w", pady=6)
        username = ttk.Entry(panel, textvariable=self.username_var, width=34)
        username.grid(row=first_row, column=1, columnspan=2, sticky="ew", pady=6)
        ttk.Label(panel, text=self.app.t("password")).grid(row=first_row + 1, column=0, sticky="w", pady=6)
        password = ttk.Entry(
            panel, textvariable=self.password_var, show="" if self.visible.get() else "•", width=34
        )
        password.grid(row=first_row + 1, column=1, sticky="ew", pady=6)
        show = ttk.Checkbutton(
            panel, text=self.app.t("show_password"), variable=self.visible,
            command=lambda: password.configure(show="" if self.visible.get() else "•"),
        )
        show.grid(row=first_row + 1, column=2, sticky="w", padx=(8, 0))

        button_row = first_row + 2
        if self.setup_mode:
            ttk.Label(panel, text=self.app.t("confirm_password")).grid(
                row=button_row, column=0, sticky="w", pady=6
            )
            ttk.Entry(panel, textvariable=self.confirm_var, show="•", width=34).grid(
                row=button_row, column=1, columnspan=2, sticky="ew", pady=6
            )
            button_row += 1
        ttk.Button(
            panel, text=self.app.t("login" if not self.setup_mode else "save"),
            style="Accent.TButton", command=self._submit,
        ).grid(row=button_row, column=1, sticky="ew", pady=(14, 4))
        ttk.Button(panel, text=self.app.t("reset"), command=self._reset).grid(
            row=button_row, column=2, sticky="ew", padx=(8, 0), pady=(14, 4)
        )
        if not self.setup_mode:
            ttk.Button(
                panel, text=self.app.t("change_password"), command=self._change_password
            ).grid(row=button_row + 1, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        panel.columnconfigure(1, weight=1)
        username.focus_set()
        password.bind("<Return>", lambda _event: self._submit())

    def _language_changed(self, event: tk.Event) -> None:
        selected = event.widget.get()
        self.app.set_language("en" if selected == self.app.t("english") else "ta")

    def _reset(self) -> None:
        self.username_var.set("")
        self.password_var.set("")
        self.confirm_var.set("")

    def _submit(self) -> None:
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if not username or not password:
            messagebox.showwarning(self.app.t("app_title"), self.app.t("required_fields"), parent=self)
            return
        if self.setup_mode:
            if len(password) < 8:
                messagebox.showwarning(self.app.t("app_title"), self.app.t("password_short"), parent=self)
                return
            if password != self.confirm_var.get():
                messagebox.showwarning(self.app.t("app_title"), self.app.t("password_mismatch"), parent=self)
                return
            try:
                self.app.db.create_admin(username, password)
            except sqlite3.IntegrityError:
                messagebox.showerror(self.app.t("app_title"), self.app.t("duplicate_record"), parent=self)
                return
            except sqlite3.Error:
                messagebox.showerror(self.app.t("app_title"), self.app.t("setup_failed"), parent=self)
                return
            messagebox.showinfo(self.app.t("app_title"), self.app.t("setup_complete"), parent=self)
            self.app.show_login()
            return
        if self.app.db.verify_admin(username, password):
            self.app.login(username)
        else:
            messagebox.showerror(self.app.t("app_title"), self.app.t("login_failed"), parent=self)

    def _change_password(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title(self.app.t("change_password"))
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        body = ttk.Frame(dialog, padding=20)
        body.pack(fill="both", expand=True)
        entries: dict[str, ttk.Entry] = {}
        for row, key in enumerate(("username", "current_password", "new_password", "confirm_password")):
            ttk.Label(body, text=self.app.t(key)).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
            entry = ttk.Entry(body, width=28, show="•" if key != "username" else "")
            entry.grid(row=row, column=1, sticky="ew", pady=6)
            entries[key] = entry

        def save() -> None:
            current = entries["current_password"].get()
            new = entries["new_password"].get()
            if len(new) < 8:
                messagebox.showwarning(self.app.t("app_title"), self.app.t("password_short"), parent=dialog)
            elif new != entries["confirm_password"].get():
                messagebox.showwarning(self.app.t("app_title"), self.app.t("password_mismatch"), parent=dialog)
            elif not self.app.db.change_password(
                entries["username"].get().strip(), current, new
            ):
                messagebox.showerror(self.app.t("app_title"), self.app.t("current_password_wrong"), parent=dialog)
            else:
                messagebox.showinfo(self.app.t("app_title"), self.app.t("password_changed"), parent=dialog)
                dialog.destroy()

        ttk.Button(body, text=self.app.t("save"), style="Accent.TButton", command=save).grid(
            row=4, column=1, sticky="e", pady=(12, 0)
        )
        body.columnconfigure(1, weight=1)


__all__ = ["LoginPage", "LANGUAGES"]
