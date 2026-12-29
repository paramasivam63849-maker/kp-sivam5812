"""Notification view definition (derived from due vaccinations, health, breeding and stock)."""

SPEC = {
    "key": "notifications",
    "table": "Notifications",
    "primary_key": "id",
    "columns": ("id", "title", "details", "due_date", "kind", "is_read"),
    "search_columns": ("title", "details", "kind"),
    "fields": (
        ("title", "text", True),
        ("details", "text", False),
        ("due_date", "date_optional", False),
        ("kind", "text", False),
    ),
}
