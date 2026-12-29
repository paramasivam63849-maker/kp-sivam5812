"""Reusable Tkinter pages for data entry, notifications, and settings."""

from __future__ import annotations

import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from typing import Any

from database import (
    ANIMAL_CATEGORIES,
    EXPENSE_CATEGORIES,
    GENDERS,
    HEALTH_STATUSES,
    PREGNANCY_STATUSES,
    VACCINATION_STATUSES,
)


ENUMS = {
    "category": ANIMAL_CATEGORIES,
    "gender": GENDERS,
    "health_status": HEALTH_STATUSES,
    "vaccination_status": VACCINATION_STATUSES,
    "pregnancy_status": PREGNANCY_STATUSES,
    "expense_category": EXPENSE_CATEGORIES,
}

DATE_FIELDS = {
    "dob", "purchase_date", "feeding_date", "checkup_date", "vaccination_date",
    "next_vaccination_date", "breeding_date", "expected_delivery_date", "birth_date",
    "expense_date", "due_date",
}


def _enum_key(value: str) -> str:
    return value.lower().replace(" ", "_").replace("/", "_")


class CrudPage(ttk.Frame):
    """A table-backed search, edit, add, and delete page."""

    def __init__(
        self,
        app: object,
        spec: dict[str, Any],
        fixed_category: str = "",
    ) -> None:
        super().__init__(app.content, padding=20)
        self.app = app
        self.spec = spec
        self.fixed_category = fixed_category
        self.selected_id: str | None = None
        self.widgets: dict[str, tk.Widget] = {}
        self.animal_values: dict[str, str] = {}
        self.fields = list(spec["fields"])
        if spec["table"] == "Animals" and not fixed_category:
            self.fields.insert(0, ("category", "category", True))
        self.search_var = tk.StringVar()
        self.category_filter = tk.StringVar()
        self._build()
        self.refresh()

    def _build(self) -> None:
        category_heading = {
            "Goat": "goats", "Cattle": "cattle", "Horse": "horses",
            "Cat": "cats", "Dog": "dogs",
        }
        heading = category_heading.get(self.fixed_category, self.spec["key"])
        ttk.Label(self, text=self.app.t(heading), style="Title.TLabel").pack(anchor="w", pady=(0, 12))

        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 10))
        search = ttk.Entry(toolbar, textvariable=self.search_var, width=34)
        search.pack(side="left", fill="x", expand=True)
        search.bind("<Return>", lambda _event: self.refresh())
        ttk.Button(toolbar, text=self.app.t("search"), command=self.refresh).pack(side="left", padx=(7, 12))
        if self.fixed_category:
            ttk.Label(toolbar, text=self.app.t(self.fixed_category.lower()), style="Muted.TLabel").pack(side="left")
        elif "category" in self.spec["columns"]:
            ttk.Label(toolbar, text=self.app.t("category")).pack(side="left", padx=(0, 5))
            categories = [""] + list(ANIMAL_CATEGORIES)
            self.category_box = ttk.Combobox(
                toolbar, state="readonly", width=13, textvariable=self.category_filter,
                values=[""] + [self.app.t(item.lower()) for item in categories[1:]],
            )
            self.category_box.current(0)
            self.category_box.pack(side="left", padx=(0, 8))
            self.category_box.bind("<<ComboboxSelected>>", lambda _event: self.refresh())
        ttk.Button(toolbar, text=self.app.t("refresh"), command=self.refresh).pack(side="left")

        form = ttk.LabelFrame(self, text=self.app.t("add"), padding=12)
        self.form = form
        form.pack(fill="x", pady=(0, 10))
        fields = self.fields
        self.widgets.clear()
        for index, (field, kind, _required) in enumerate(fields):
            row, group = divmod(index, 4)
            label_col = group * 2
            widget_col = label_col + 1
            ttk.Label(form, text=self.app.t(field)).grid(
                row=row, column=label_col, sticky="w", padx=(0, 5), pady=4
            )
            widget = self._make_widget(form, field, kind)
            widget.grid(row=row, column=widget_col, sticky="ew", padx=(0, 12), pady=4)
            self.widgets[field] = widget
            form.columnconfigure(widget_col, weight=1)
            if kind == "photo":
                ttk.Button(
                    form, text=self.app.t("choose_file"),
                    command=lambda entry=widget: self._choose_photo(entry),
                ).grid(row=row, column=widget_col + 1, sticky="w", pady=4)

        buttons = ttk.Frame(form)
        buttons.grid(row=(len(fields) + 3) // 4, column=0, columnspan=8, sticky="e", pady=(7, 0))
        self.save_button = ttk.Button(
            buttons, text=self.app.t("add"), style="Accent.TButton", command=self.save
        )
        self.save_button.pack(side="left")
        ttk.Button(buttons, text=self.app.t("clear"), command=self.clear_form).pack(side="left", padx=(7, 0))
        ttk.Button(buttons, text=self.app.t("delete_selected"), command=self.delete).pack(side="left", padx=(7, 0))
        if self.spec["table"] == "Breeding":
            ttk.Button(
                buttons, text=self.app.t("register_newborns"),
                command=self.create_newborns,
            ).pack(side="left", padx=(7, 0))

        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)
        columns = self.spec["columns"]
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        for column in columns:
            self.tree.heading(column, text=self.app.t(column))
            self.tree.column(column, width=135, minwidth=80, anchor="w")
        yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self._select_record)
        self.tree.bind("<Double-1>", self._select_record)

    def _make_widget(self, parent: ttk.Frame, field: str, kind: str) -> tk.Widget:
        if kind in ENUMS:
            options = ENUMS[kind]
            return ttk.Combobox(
                parent, state="readonly", width=19,
                values=[self.app.t(_enum_key(value)) for value in options],
            )
        if kind in ("animal", "animal_optional"):
            choices = self.app.db.animal_choices()
            self.animal_values = {
                f"{animal_id} - {name} ({self.app.t(category.lower())})": animal_id
                for animal_id, name, category, _gender in choices
            }
            values = list(self.animal_values)
            if kind == "animal_optional":
                values.insert(0, "")
            return ttk.Combobox(parent, state="readonly", width=24, values=values)
        if kind == "photo":
            return ttk.Entry(parent, width=24)
        if kind == "time_optional":
            return ttk.Entry(parent, width=18)
        return ttk.Entry(parent, width=22)

    def _choose_photo(self, entry: ttk.Entry) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title=self.app.t("animal_photo"),
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.gif"), ("All files", "*.*")],
        )
        if path:
            entry.delete(0, "end")
            entry.insert(0, path)

    def _filter_values(self) -> dict[str, str]:
        if self.fixed_category:
            return {"category": self.fixed_category}
        if hasattr(self, "category_box") and self.category_filter.get():
            display = self.category_filter.get()
            category = next((value for value in ANIMAL_CATEGORIES if self.app.t(value.lower()) == display), "")
            if category:
                return {"category": category}
        return {}

    def refresh(self) -> None:
        rows = self.app.db.list_rows(
            self.spec["table"], self.spec["columns"], self.search_var.get().strip(),
            self.spec["search_columns"], self._filter_values(),
        )
        self.tree.delete(*self.tree.get_children())
        pk_index = self.spec["columns"].index(self.spec["primary_key"])
        for row in rows:
            display = [self.app.localize_value(value) for value in tuple(row)]
            self.tree.insert("", "end", iid=str(row[pk_index]), values=display)

    def _selected_record(self) -> sqlite3.Row | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning(self.app.t("app_title"), self.app.t("select_record"), parent=self)
            return None
        table, pk = self.spec["table"], self.spec["primary_key"]
        with self.app.db.connect() as connection:
            return connection.execute(
                f'SELECT * FROM "{table}" WHERE "{pk}"=?', (selection[0],)
            ).fetchone()

    def _select_record(self, _event: tk.Event | None = None) -> None:
        row = self._selected_record()
        if row is None:
            return
        self.selected_id = str(row[self.spec["primary_key"]])
        self.save_button.configure(text=self.app.t("update"))
        self.form.configure(text=self.app.t("update"))
        for field, kind, _required in self.fields:
            widget = self.widgets[field]
            value = row[field] if field in row.keys() else ""
            if isinstance(widget, ttk.Combobox):
                if kind in ENUMS:
                    widget.set(self.app.t(_enum_key(str(value))))
                elif kind in ("animal", "animal_optional"):
                    choice = next((key for key, animal_id in self.animal_values.items() if animal_id == str(value)), "")
                    widget.set(choice)
                else:
                    widget.set(str(value or ""))
            elif isinstance(widget, ttk.Entry):
                widget.delete(0, "end")
                widget.insert(0, str(value or ""))

    def _form_values(self) -> dict[str, Any] | None:
        values: dict[str, Any] = {}
        for field, kind, required in self.fields:
            widget = self.widgets[field]
            raw = widget.get().strip()
            if required and not raw:
                messagebox.showwarning(self.app.t("app_title"), self.app.t("required_fields"), parent=self)
                return None
            if kind in ENUMS:
                options = ENUMS[kind]
                translated = {self.app.t(_enum_key(value)): value for value in options}
                if raw not in translated:
                    if required:
                        messagebox.showwarning(self.app.t("app_title"), self.app.t("required_fields"), parent=self)
                        return None
                    values[field] = ""
                else:
                    values[field] = translated[raw]
            elif kind in ("animal", "animal_optional"):
                if raw and raw not in self.animal_values:
                    messagebox.showwarning(self.app.t("app_title"), self.app.t("select_animal"), parent=self)
                    return None
                values[field] = self.animal_values.get(raw, None if kind == "animal_optional" else "")
            elif field in DATE_FIELDS and raw:
                try:
                    datetime.strptime(raw, "%Y-%m-%d")
                except ValueError:
                    messagebox.showwarning(self.app.t("app_title"), self.app.t("invalid_date"), parent=self)
                    return None
                values[field] = raw
            elif kind == "time_optional" and raw:
                try:
                    datetime.strptime(raw, "%H:%M")
                except ValueError:
                    messagebox.showwarning(self.app.t("app_title"), self.app.t("invalid_value"), parent=self)
                    return None
                values[field] = raw
            elif kind in ("number", "number_positive", "integer"):
                if not raw:
                    if required:
                        messagebox.showwarning(self.app.t("app_title"), self.app.t("required_fields"), parent=self)
                        return None
                    values[field] = 0
                    continue
                try:
                    parsed = int(raw) if kind == "integer" else float(raw)
                    if parsed < 0 or (kind == "number_positive" and parsed <= 0):
                        raise ValueError
                except ValueError:
                    messagebox.showwarning(self.app.t("app_title"), self.app.t("invalid_number"), parent=self)
                    return None
                values[field] = parsed
            else:
                values[field] = raw

        if self.fixed_category:
            values["category"] = self.fixed_category
        elif self.spec["table"] in {"Feeding", "Health", "Vaccination", "Breeding"}:
            animal_id = values.get("animal_id")
            if animal_id:
                choices = {item[0]: item[2] for item in self.app.db.animal_choices()}
                values["category"] = choices[animal_id]
            if self.spec["table"] == "Breeding":
                choices = {item[0]: item[2] for item in self.app.db.animal_choices()}
                selected_categories = {
                    choices.get(values.get(field, ""), "")
                    for field in ("animal_id", "male_animal_id", "female_animal_id")
                }
                if len(selected_categories) != 1 or "" in selected_categories:
                    messagebox.showwarning(self.app.t("app_title"), self.app.t("invalid_value"), parent=self)
                    return None
                values["category"] = next(iter(selected_categories))
                animals = {item[0]: item for item in self.app.db.animal_choices()}
                if (
                    animals[values["male_animal_id"]][3] != "Male"
                    or animals[values["female_animal_id"]][3] != "Female"
                    or values["male_animal_id"] == values["female_animal_id"]
                ):
                    messagebox.showwarning(self.app.t("app_title"), self.app.t("invalid_value"), parent=self)
                    return None
        if self.spec["table"] == "FeedInventory":
            values["category"] = values.pop("food_category")
        return values

    def save(self) -> None:
        values = self._form_values()
        if values is None:
            return
        try:
            if self.selected_id is None:
                identifier = self.app.db.insert_row(self.spec["table"], values)
                action = "activity_added"
            else:
                identifier = self.selected_id
                self.app.db.update_row(
                    self.spec["table"], self.spec["primary_key"], identifier, values
                )
                action = "activity_updated"
        except sqlite3.IntegrityError as error:
            message = (
                self.app.t("related_records")
                if getattr(error, "sqlite_errorname", "") == "SQLITE_CONSTRAINT_FOREIGNKEY"
                else self.app.t("duplicate_record")
                if getattr(error, "sqlite_errorname", "") == "SQLITE_CONSTRAINT_UNIQUE"
                else self.app.t("database_constraint")
            )
            messagebox.showerror(self.app.t("app_title"), message, parent=self)
            return
        except sqlite3.Error as error:
            messagebox.showerror(
                self.app.t("app_title"), f"{self.app.t('database_error')}: {error}", parent=self
            )
            return
        self.app.log_activity(self.app.t(action), f"{self.app.t(self.spec['key'])}: {identifier}")
        self.clear_form()
        self.refresh()
        messagebox.showinfo(
            self.app.t("app_title"),
            self.app.t("success_added" if action == "activity_added" else "success_updated"),
            parent=self,
        )

    def delete(self) -> None:
        row = self._selected_record()
        if row is None:
            return
        if not messagebox.askyesno(
            self.app.t("app_title"), self.app.t("confirm_delete"), parent=self
        ):
            return
        identifier = row[self.spec["primary_key"]]
        try:
            self.app.db.delete_row(self.spec["table"], self.spec["primary_key"], identifier)
        except sqlite3.IntegrityError as error:
            message = (
                self.app.t("related_records")
                if getattr(error, "sqlite_errorname", "") == "SQLITE_CONSTRAINT_FOREIGNKEY"
                else self.app.t("database_constraint")
            )
            messagebox.showerror(self.app.t("app_title"), message, parent=self)
            return
        except sqlite3.Error as error:
            messagebox.showerror(
                self.app.t("app_title"), f"{self.app.t('database_error')}: {error}", parent=self
            )
            return
        self.app.log_activity(self.app.t("delete"), f"{self.app.t(self.spec['key'])}: {identifier}")
        self.clear_form()
        self.refresh()
        messagebox.showinfo(self.app.t("app_title"), self.app.t("success_deleted"), parent=self)

    def create_newborns(self) -> None:
        row = self._selected_record()
        if row is None:
            return
        status, animal_ids = self.app.db.create_breeding_newborns(row["breeding_id"])
        if status != "created":
            messagebox.showwarning(self.app.t("app_title"), self.app.t(status), parent=self)
            return
        self.app.log_activity(
            self.app.t("register_newborns"),
            ", ".join(animal_ids),
        )
        self.refresh()
        messagebox.showinfo(
            self.app.t("app_title"),
            f"{self.app.t('newborns_created')}: {', '.join(animal_ids)}",
            parent=self,
        )

    def clear_form(self) -> None:
        self.selected_id = None
        self.save_button.configure(text=self.app.t("add"))
        self.form.configure(text=self.app.t("add"))
        for field, _kind, _required in self.fields:
            widget = self.widgets[field]
            if isinstance(widget, ttk.Combobox):
                widget.set("")
            elif isinstance(widget, ttk.Entry):
                widget.delete(0, "end")
        self.tree.selection_remove(self.tree.selection())


class NotificationsPage(ttk.Frame):
    def __init__(self, app: object) -> None:
        super().__init__(app.content, padding=20)
        self.app = app
        ttk.Label(self, text=app.t("notifications"), style="Title.TLabel").pack(anchor="w", pady=(0, 12))
        ttk.Button(self, text=app.t("refresh"), command=self.refresh).pack(anchor="e", pady=(0, 8))
        self.tree = ttk.Treeview(
            self, columns=("title", "details", "due_date", "kind"), show="headings", height=18
        )
        for column in ("title", "details", "due_date", "kind"):
            self.tree.heading(column, text=app.t(column))
            self.tree.column(column, width=210, anchor="w")
        self.tree.column("details", width=390)
        self.tree.pack(fill="both", expand=True)
        self.refresh()

    def refresh(self) -> None:
        self.tree.delete(*self.tree.get_children())
        for index, row in enumerate(self.app.db.notification_rows()):
            self.tree.insert(
                "", "end", iid=str(index),
                values=tuple(self.app.localize_value(value) for value in row),
            )


class SettingsPage(ttk.Frame):
    def __init__(self, app: object) -> None:
        super().__init__(app.content, padding=22)
        self.app = app
        ttk.Label(self, text=app.t("settings"), style="Title.TLabel").pack(anchor="w", pady=(0, 14))
        card = ttk.LabelFrame(self, text=app.t("settings"), padding=18)
        card.pack(anchor="nw", fill="x")
        ttk.Label(card, text=app.t("currency")).grid(row=0, column=0, sticky="w", padx=(0, 15), pady=7)
        self.currency = ttk.Entry(card, width=15)
        self.currency.insert(0, app.db.get_setting("currency", "INR"))
        self.currency.grid(row=0, column=1, sticky="w", pady=7)
        ttk.Button(card, text=app.t("save_settings"), style="Accent.TButton", command=self.save).grid(
            row=0, column=2, padx=10, pady=7
        )
        ttk.Button(card, text=app.t("change_password"), command=self.change_password).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=7
        )
        ttk.Button(card, text=app.t("create_backup"), command=app.create_backup).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=7
        )

    def save(self) -> None:
        currency = self.currency.get().strip().upper()
        if not 3 <= len(currency) <= 5 or not currency.isalpha():
            messagebox.showwarning(self.app.t("app_title"), self.app.t("invalid_value"), parent=self)
            return
        self.app.db.set_setting("currency", currency)
        self.app.currency_code = currency
        self.app.currency_symbol = self.app._symbol(currency)
        messagebox.showinfo(self.app.t("app_title"), self.app.t("settings_saved"), parent=self)
        self.app.show_page("settings")

    def change_password(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title(self.app.t("change_password"))
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()
        panel = ttk.Frame(dialog, padding=20)
        panel.pack(fill="both", expand=True)
        variables = {key: tk.StringVar() for key in ("current_password", "new_password", "confirm_password")}
        for row, key in enumerate(variables):
            ttk.Label(panel, text=self.app.t(key)).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)
            ttk.Entry(panel, textvariable=variables[key], show="•", width=30).grid(
                row=row, column=1, sticky="ew", pady=6
            )

        def save() -> None:
            new_password = variables["new_password"].get()
            if len(new_password) < 8:
                messagebox.showwarning(self.app.t("app_title"), self.app.t("password_short"), parent=dialog)
            elif new_password != variables["confirm_password"].get():
                messagebox.showwarning(self.app.t("app_title"), self.app.t("password_mismatch"), parent=dialog)
            elif not self.app.db.change_password(
                self.app.username, variables["current_password"].get(), new_password
            ):
                messagebox.showerror(self.app.t("app_title"), self.app.t("current_password_wrong"), parent=dialog)
            else:
                messagebox.showinfo(self.app.t("app_title"), self.app.t("password_changed"), parent=dialog)
                dialog.destroy()

        ttk.Button(panel, text=self.app.t("save"), style="Accent.TButton", command=save).grid(
            row=3, column=1, sticky="e", pady=(12, 0)
        )
        panel.columnconfigure(1, weight=1)


__all__ = ["CrudPage", "NotificationsPage", "SettingsPage"]
