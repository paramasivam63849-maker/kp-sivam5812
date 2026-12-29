"""Vaccination record page definition."""

SPEC = {
    "key": "vaccination_management",
    "table": "Vaccination",
    "primary_key": "vaccination_id",
    "columns": ("vaccination_id", "animal_id", "category", "vaccine_name", "vaccination_date", "next_vaccination_date", "doctor_name", "vaccination_status"),
    "search_columns": ("animal_id", "vaccine_name", "doctor_name"),
    "fields": (
        ("animal_id", "animal", True),
        ("vaccine_name", "text", True),
        ("vaccination_date", "date", True),
        ("next_vaccination_date", "date_optional", False),
        ("doctor_name", "text", False),
        ("vaccination_status", "vaccination_status", True),
    ),
}
