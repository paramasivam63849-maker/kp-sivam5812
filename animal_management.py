"""Animal category page definitions."""

ANIMAL_PAGES = (
    {"key": "goats", "category": "Goat"},
    {"key": "cattle", "category": "Cattle"},
    {"key": "horses", "category": "Horse"},
    {"key": "cats", "category": "Cat"},
    {"key": "dogs", "category": "Dog"},
)

ANIMAL_SPEC = {
    "key": "animal_management",
    "table": "Animals",
    "primary_key": "animal_id",
    "columns": ("animal_id", "name", "category", "breed", "gender", "age_years", "weight_kg", "health_status"),
    "search_columns": ("animal_id", "name", "breed"),
    "fields": (
        ("name", "text", True),
        ("breed", "text", False),
        ("gender", "gender", True),
        ("age_years", "number", False),
        ("dob", "date_optional", False),
        ("weight_kg", "number", False),
        ("purchase_date", "date_optional", False),
        ("purchase_price", "number", False),
        ("health_status", "health_status", True),
        ("description", "text", False),
        ("photo_path", "photo", False),
    ),
}
