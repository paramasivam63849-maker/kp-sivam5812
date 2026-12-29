"""Breeding record page definition."""

SPEC = {
    "key": "breeding_management",
    "table": "Breeding",
    "primary_key": "breeding_id",
    "columns": ("breeding_id", "animal_id", "category", "male_animal_id", "female_animal_id", "breeding_date", "pregnancy_status", "expected_delivery_date", "number_of_babies"),
    "search_columns": ("animal_id", "male_animal_id", "female_animal_id", "notes"),
    "fields": (
        ("animal_id", "animal", True),
        ("male_animal_id", "animal", True),
        ("female_animal_id", "animal", True),
        ("breeding_date", "date", True),
        ("pregnancy_status", "pregnancy_status", True),
        ("expected_delivery_date", "date_optional", False),
        ("birth_date", "date_optional", False),
        ("number_of_babies", "integer", False),
        ("notes", "text", False),
    ),
}
