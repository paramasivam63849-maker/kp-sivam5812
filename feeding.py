"""Feeding record page definition."""

SPEC = {
    "key": "feeding_management",
    "table": "Feeding",
    "primary_key": "feeding_id",
    "columns": ("feeding_id", "animal_id", "category", "food_name", "quantity", "feeding_date", "feeding_time", "cost"),
    "search_columns": ("animal_id", "food_name", "notes"),
    "fields": (
        ("animal_id", "animal", True),
        ("food_name", "text", True),
        ("quantity", "number_positive", True),
        ("feeding_date", "date", True),
        ("feeding_time", "time_optional", False),
        ("cost", "number", False),
        ("notes", "text", False),
    ),
}
