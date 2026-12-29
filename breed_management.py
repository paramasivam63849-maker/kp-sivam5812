"""Breed management page definition."""

SPEC = {
    "key": "breed_management",
    "table": "Breeds",
    "primary_key": "id",
    "columns": ("id", "breed_name", "category", "description"),
    "search_columns": ("breed_name", "category", "description"),
    "fields": (
        ("breed_name", "text", True),
        ("category", "category", True),
        ("description", "text", False),
    ),
}
