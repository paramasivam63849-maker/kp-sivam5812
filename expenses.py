"""Expense page definition."""

SPEC = {
    "key": "expense_management",
    "table": "Expenses",
    "primary_key": "expense_id",
    "columns": ("expense_id", "animal_id", "expense_category", "amount", "expense_date", "description"),
    "search_columns": ("animal_id", "expense_category", "description"),
    "fields": (
        ("animal_id", "animal_optional", False),
        ("expense_category", "expense_category", True),
        ("amount", "number", True),
        ("expense_date", "date", True),
        ("description", "text", False),
    ),
}

INVENTORY_SPEC = {
    "key": "inventory_management",
    "table": "FeedInventory",
    "primary_key": "id",
    "columns": ("id", "food_name", "category", "quantity", "unit", "low_stock_threshold", "updated_at"),
    "search_columns": ("food_name", "category", "unit"),
    "fields": (
        ("food_name", "text", True),
        ("food_category", "text", False),
        ("quantity", "number", True),
        ("unit", "text", True),
        ("low_stock_threshold", "number", True),
    ),
}
