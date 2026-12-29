"""Health record page definition."""

SPEC = {
    "key": "health_management",
    "table": "Health",
    "primary_key": "health_id",
    "columns": ("health_id", "animal_id", "category", "disease_name", "checkup_date", "next_checkup_date", "doctor_name", "medical_expenses", "health_status"),
    "search_columns": ("animal_id", "disease_name", "symptoms", "doctor_name"),
    "fields": (
        ("animal_id", "animal", True),
        ("disease_name", "text", False),
        ("symptoms", "text", False),
        ("diagnosis", "text", False),
        ("treatment_details", "text", False),
        ("medicine_name", "text", False),
        ("doctor_name", "text", False),
        ("checkup_date", "date", True),
        ("next_checkup_date", "date_optional", False),
        ("medical_expenses", "number", False),
        ("health_status", "health_status", True),
    ),
}
