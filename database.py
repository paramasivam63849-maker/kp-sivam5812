"""SQLite persistence, first-run setup, and backup helpers."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
DATABASE_PATH = ROOT / "livestock.db"

ANIMAL_CATEGORIES = ("Goat", "Cattle", "Horse", "Cat", "Dog")
HEALTH_STATUSES = ("Healthy", "Sick", "Under Treatment", "Recovered")
GENDERS = ("Male", "Female", "Unknown")
VACCINATION_STATUSES = ("Scheduled", "Completed", "Overdue")
PREGNANCY_STATUSES = ("Not Pregnant", "Pregnant", "Unknown")
EXPENSE_CATEGORIES = (
    "Animal Purchase",
    "Food",
    "Medical",
    "Vaccination",
    "Maintenance",
    "Other",
)


class _ClosingConnection(sqlite3.Connection):
    def __exit__(self, exception_type: Any, exception: Any, traceback: Any) -> bool:
        try:
            return bool(super().__exit__(exception_type, exception, traceback))
        finally:
            self.close()


class Database:
    """Small, explicit SQLite data layer used by the desktop application."""

    def __init__(self, path: Path | str = DATABASE_PATH) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10, factory=_ClosingConnection)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    def initialize(self) -> None:
        schema = """
        CREATE TABLE IF NOT EXISTS Admin (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS Animals (
            animal_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('Goat','Cattle','Horse','Cat','Dog')),
            breed TEXT NOT NULL DEFAULT '',
            gender TEXT NOT NULL DEFAULT 'Unknown',
            age_years REAL NOT NULL DEFAULT 0 CHECK(age_years >= 0),
            dob TEXT NOT NULL DEFAULT '',
            weight_kg REAL NOT NULL DEFAULT 0 CHECK(weight_kg >= 0),
            purchase_date TEXT NOT NULL DEFAULT '',
            purchase_price REAL NOT NULL DEFAULT 0 CHECK(purchase_price >= 0),
            health_status TEXT NOT NULL DEFAULT 'Healthy',
            description TEXT NOT NULL DEFAULT '',
            photo_path TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS Breeds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            breed_name TEXT NOT NULL,
            category TEXT NOT NULL CHECK(category IN ('Goat','Cattle','Horse','Cat','Dog')),
            description TEXT NOT NULL DEFAULT '',
            UNIQUE(category, breed_name)
        );
        CREATE TABLE IF NOT EXISTS Feeding (
            feeding_id INTEGER PRIMARY KEY AUTOINCREMENT,
            animal_id TEXT NOT NULL REFERENCES Animals(animal_id) ON UPDATE CASCADE ON DELETE RESTRICT,
            category TEXT NOT NULL,
            food_name TEXT NOT NULL,
            quantity REAL NOT NULL CHECK(quantity > 0),
            feeding_date TEXT NOT NULL,
            feeding_time TEXT NOT NULL DEFAULT '',
            cost REAL NOT NULL DEFAULT 0 CHECK(cost >= 0),
            notes TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS Health (
            health_id INTEGER PRIMARY KEY AUTOINCREMENT,
            animal_id TEXT NOT NULL REFERENCES Animals(animal_id) ON UPDATE CASCADE ON DELETE RESTRICT,
            category TEXT NOT NULL,
            disease_name TEXT NOT NULL DEFAULT '',
            symptoms TEXT NOT NULL DEFAULT '',
            diagnosis TEXT NOT NULL DEFAULT '',
            treatment_details TEXT NOT NULL DEFAULT '',
            medicine_name TEXT NOT NULL DEFAULT '',
            doctor_name TEXT NOT NULL DEFAULT '',
            checkup_date TEXT NOT NULL,
            next_checkup_date TEXT NOT NULL DEFAULT '',
            medical_expenses REAL NOT NULL DEFAULT 0 CHECK(medical_expenses >= 0),
            health_status TEXT NOT NULL DEFAULT 'Healthy'
        );
        CREATE TABLE IF NOT EXISTS Vaccination (
            vaccination_id INTEGER PRIMARY KEY AUTOINCREMENT,
            animal_id TEXT NOT NULL REFERENCES Animals(animal_id) ON UPDATE CASCADE ON DELETE RESTRICT,
            category TEXT NOT NULL,
            vaccine_name TEXT NOT NULL,
            vaccination_date TEXT NOT NULL,
            next_vaccination_date TEXT NOT NULL DEFAULT '',
            doctor_name TEXT NOT NULL DEFAULT '',
            vaccination_status TEXT NOT NULL DEFAULT 'Scheduled'
        );
        CREATE TABLE IF NOT EXISTS Breeding (
            breeding_id INTEGER PRIMARY KEY AUTOINCREMENT,
            animal_id TEXT NOT NULL REFERENCES Animals(animal_id) ON UPDATE CASCADE ON DELETE RESTRICT,
            category TEXT NOT NULL,
            male_animal_id TEXT NOT NULL REFERENCES Animals(animal_id) ON UPDATE CASCADE ON DELETE RESTRICT,
            female_animal_id TEXT NOT NULL REFERENCES Animals(animal_id) ON UPDATE CASCADE ON DELETE RESTRICT,
            breeding_date TEXT NOT NULL,
            pregnancy_status TEXT NOT NULL DEFAULT 'Unknown',
            expected_delivery_date TEXT NOT NULL DEFAULT '',
            birth_date TEXT NOT NULL DEFAULT '',
            number_of_babies INTEGER NOT NULL DEFAULT 0 CHECK(number_of_babies >= 0),
            newborns_created INTEGER NOT NULL DEFAULT 0 CHECK(newborns_created IN (0,1)),
            notes TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS Expenses (
            expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
            animal_id TEXT REFERENCES Animals(animal_id) ON UPDATE CASCADE ON DELETE RESTRICT,
            expense_category TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            expense_date TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS Notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            due_date TEXT NOT NULL DEFAULT '',
            kind TEXT NOT NULL DEFAULT 'General',
            is_read INTEGER NOT NULL DEFAULT 0 CHECK(is_read IN (0,1)),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS Settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS FeedInventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            food_name TEXT NOT NULL UNIQUE COLLATE NOCASE,
            category TEXT NOT NULL DEFAULT 'Other',
            quantity REAL NOT NULL DEFAULT 0 CHECK(quantity >= 0),
            unit TEXT NOT NULL DEFAULT 'kg',
            low_stock_threshold REAL NOT NULL DEFAULT 0 CHECK(low_stock_threshold >= 0),
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS ActivityLog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TRIGGER IF NOT EXISTS update_feed_inventory_timestamp
        AFTER UPDATE ON FeedInventory
        BEGIN
            UPDATE FeedInventory SET updated_at=CURRENT_TIMESTAMP WHERE id=NEW.id;
        END;
        CREATE INDEX IF NOT EXISTS idx_animals_category ON Animals(category);
        CREATE INDEX IF NOT EXISTS idx_feeding_date ON Feeding(feeding_date);
        CREATE INDEX IF NOT EXISTS idx_health_date ON Health(checkup_date);
        CREATE INDEX IF NOT EXISTS idx_vaccination_next_date ON Vaccination(next_vaccination_date);
        CREATE INDEX IF NOT EXISTS idx_expenses_date ON Expenses(expense_date);
        """
        with self.connect() as connection:
            connection.executescript(schema)
            health_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(Health)")
            }
            if "next_checkup_date" not in health_columns:
                connection.execute(
                    "ALTER TABLE Health ADD COLUMN next_checkup_date TEXT NOT NULL DEFAULT ''"
                )
            breeding_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(Breeding)")
            }
            if "newborns_created" not in breeding_columns:
                connection.execute(
                    "ALTER TABLE Breeding ADD COLUMN newborns_created INTEGER NOT NULL DEFAULT 0"
                )
            self._seed(connection)

    @staticmethod
    def _seed(connection: sqlite3.Connection) -> None:
        breeds = (
            ("Boer", "Goat"), ("Jamunapari", "Goat"), ("Saanen", "Goat"),
            ("Jersey", "Cattle"), ("Holstein Friesian", "Cattle"), ("Kangayam", "Cattle"),
            ("Arabian", "Horse"), ("Thoroughbred", "Horse"),
            ("Persian", "Cat"), ("Siamese", "Cat"),
            ("Labrador Retriever", "Dog"), ("German Shepherd", "Dog"),
        )
        connection.executemany(
            "INSERT OR IGNORE INTO Breeds(breed_name, category) VALUES (?, ?)", breeds
        )
        existing = connection.execute("SELECT COUNT(*) FROM Animals").fetchone()[0]
        if existing == 0:
            examples = (
                ("GOT-0001", "Meera", "Goat", "Jamunapari", "Female", 2, "2024-06-01", 38, "Healthy"),
                ("CAT-0001", "Lakshmi", "Cattle", "Jersey", "Female", 4, "2022-01-15", 420, "Healthy"),
                ("HOR-0001", "Raja", "Horse", "Arabian", "Male", 5, "2021-08-20", 390, "Healthy"),
                ("PET-0001", "Muthu", "Cat", "Persian", "Male", 1, "2025-02-10", 4, "Healthy"),
                ("DOG-0001", "Chittu", "Dog", "Labrador Retriever", "Female", 3, "2023-04-04", 24, "Healthy"),
            )
            connection.executemany(
                """INSERT INTO Animals
                   (animal_id,name,category,breed,gender,age_years,dob,weight_kg,health_status)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                examples,
            )
        connection.execute(
            "INSERT OR IGNORE INTO Settings(key,value) VALUES ('language','en')"
        )
        connection.execute(
            "INSERT OR IGNORE INTO Settings(key,value) VALUES ('currency','INR')"
        )

    @staticmethod
    def _hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
        salt_bytes = salt or secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, 310_000)
        return digest.hex(), salt_bytes.hex()

    def setup_required(self) -> bool:
        with self.connect() as connection:
            return connection.execute("SELECT COUNT(*) FROM Admin").fetchone()[0] == 0

    def create_admin(self, username: str, password: str) -> None:
        password_hash, salt = self._hash_password(password)
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO Admin(username,password_hash,salt) VALUES (?,?,?)",
                (username.strip(), password_hash, salt),
            )

    def verify_admin(self, username: str, password: str) -> bool:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT password_hash,salt FROM Admin WHERE username = ?", (username.strip(),)
            ).fetchone()
        if row is None:
            return False
        candidate, _ = self._hash_password(password, bytes.fromhex(row["salt"]))
        return secrets.compare_digest(candidate, row["password_hash"])

    def change_password(self, username: str, current_password: str, new_password: str) -> bool:
        if not self.verify_admin(username, current_password):
            return False
        password_hash, salt = self._hash_password(new_password)
        with self.connect() as connection:
            connection.execute(
                "UPDATE Admin SET password_hash=?,salt=? WHERE username=?",
                (password_hash, salt, username),
            )
        return True

    def get_setting(self, key: str, default: str = "") -> str:
        with self.connect() as connection:
            row = connection.execute("SELECT value FROM Settings WHERE key=?", (key,)).fetchone()
        return str(row["value"]) if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO Settings(key,value) VALUES (?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    def list_rows(
        self,
        table: str,
        columns: tuple[str, ...],
        search: str = "",
        search_columns: tuple[str, ...] = (),
        filters: dict[str, Any] | None = None,
        date_column: str = "",
        date_from: str = "",
        date_to: str = "",
        limit: int = 2000,
    ) -> list[sqlite3.Row]:
        clauses: list[str] = []
        parameters: list[Any] = []
        if search and search_columns:
            clauses.append("(" + " OR ".join(f'"{c}" LIKE ?' for c in search_columns) + ")")
            parameters.extend([f"%{search}%"] * len(search_columns))
        for column, value in (filters or {}).items():
            if value not in (None, ""):
                clauses.append(f'"{column}" = ?')
                parameters.append(value)
        if date_column and date_from:
            clauses.append(f'"{date_column}" >= ?')
            parameters.append(date_from)
        if date_column and date_to:
            clauses.append(f'"{date_column}" <= ?')
            parameters.append(date_to)
        selected_columns = ", ".join('"' + column + '"' for column in columns)
        sql = f'SELECT {selected_columns} FROM "{table}"'
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += f' ORDER BY 1 DESC LIMIT {max(1, min(int(limit), 10000))}'
        with self.connect() as connection:
            return connection.execute(sql, parameters).fetchall()

    def insert_row(self, table: str, values: dict[str, Any]) -> str | int:
        if table == "Animals":
            with self.connect() as connection:
                animal_id = self._next_animal_id(connection, str(values["category"]))
                animal_columns = ",".join('"' + key + '"' for key in values)
                connection.execute(
                    f'INSERT INTO "{table}"(animal_id,{animal_columns}) '
                    f'VALUES (?,{",".join("?" for _ in values)})',
                    (animal_id, *values.values()),
                )
                return animal_id
        columns = ",".join(f'"{column}"' for column in values)
        placeholders = ",".join("?" for _ in values)
        with self.connect() as connection:
            cursor = connection.execute(
                f'INSERT INTO "{table}"({columns}) VALUES ({placeholders})',
                tuple(values.values()),
            )
            if table == "Health":
                self._sync_health_status(connection, str(values["animal_id"]))
            return cursor.lastrowid

    def update_row(self, table: str, primary_key: str, key_value: Any, values: dict[str, Any]) -> None:
        assignments = ",".join(f'"{column}"=?' for column in values)
        with self.connect() as connection:
            previous_animal_id = ""
            if table == "Health":
                previous = connection.execute(
                    "SELECT animal_id FROM Health WHERE health_id=?", (key_value,)
                ).fetchone()
                previous_animal_id = previous["animal_id"] if previous else ""
            connection.execute(
                f'UPDATE "{table}" SET {assignments} WHERE "{primary_key}"=?',
                (*values.values(), key_value),
            )
            if table == "Health":
                if previous_animal_id and previous_animal_id != values.get("animal_id"):
                    self._sync_health_status(connection, previous_animal_id)
                self._sync_health_status(connection, str(values["animal_id"]))

    def delete_row(self, table: str, primary_key: str, key_value: Any) -> None:
        with self.connect() as connection:
            animal_id = ""
            if table == "Health":
                row = connection.execute(
                    "SELECT animal_id FROM Health WHERE health_id=?", (key_value,)
                ).fetchone()
                animal_id = row["animal_id"] if row else ""
            connection.execute(
                f'DELETE FROM "{table}" WHERE "{primary_key}"=?', (key_value,)
            )
            if table == "Health" and animal_id:
                self._sync_health_status(connection, animal_id)

    @staticmethod
    def _next_animal_id(connection: sqlite3.Connection, category: str) -> str:
        prefix_by_category = {
            "Goat": "GOT", "Cattle": "CAT", "Horse": "HOR", "Cat": "PET", "Dog": "DOG"
        }
        prefix = prefix_by_category[category]
        number = connection.execute(
            "SELECT COUNT(*) FROM Animals WHERE animal_id LIKE ?", (prefix + "-%",)
        ).fetchone()[0] + 1
        animal_id = f"{prefix}-{number:04d}"
        while connection.execute(
            "SELECT 1 FROM Animals WHERE animal_id=?", (animal_id,)
        ).fetchone():
            number += 1
            animal_id = f"{prefix}-{number:04d}"
        return animal_id

    def create_breeding_newborns(self, breeding_id: int) -> tuple[str, list[str]]:
        with self.connect() as connection:
            breeding = connection.execute(
                """SELECT category,female_animal_id,birth_date,number_of_babies,newborns_created
                   FROM Breeding WHERE breeding_id=?""",
                (breeding_id,),
            ).fetchone()
            if breeding is None:
                return "missing_record", []
            if breeding["newborns_created"]:
                return "already_created", []
            if not breeding["birth_date"] or breeding["number_of_babies"] <= 0:
                return "missing_birth_data", []
            mother = connection.execute(
                "SELECT name FROM Animals WHERE animal_id=?", (breeding["female_animal_id"],)
            ).fetchone()
            animal_ids = []
            for index in range(1, breeding["number_of_babies"] + 1):
                animal_id = self._next_animal_id(connection, breeding["category"])
                connection.execute(
                    """INSERT INTO Animals
                       (animal_id,name,category,gender,age_years,dob,health_status,description)
                       VALUES (?,?,?,'Unknown',0,?,'Healthy',?)""",
                    (
                        animal_id,
                        f"{mother['name']} - Newborn {index}",
                        breeding["category"],
                        breeding["birth_date"],
                        f"Newborn from breeding record {breeding_id}",
                    ),
                )
                animal_ids.append(animal_id)
            connection.execute(
                "UPDATE Breeding SET newborns_created=1 WHERE breeding_id=?", (breeding_id,)
            )
            return "created", animal_ids

    @staticmethod
    def _sync_health_status(connection: sqlite3.Connection, animal_id: str) -> None:
        latest = connection.execute(
            """SELECT health_status FROM Health WHERE animal_id=?
               ORDER BY checkup_date DESC,health_id DESC LIMIT 1""",
            (animal_id,),
        ).fetchone()
        status = latest["health_status"] if latest else "Healthy"
        connection.execute(
            "UPDATE Animals SET health_status=? WHERE animal_id=?", (status, animal_id)
        )

    def animal_choices(self) -> list[tuple[str, str, str, str]]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT animal_id,name,category,gender FROM Animals ORDER BY category,name"
            ).fetchall()
        return [(row["animal_id"], row["name"], row["category"], row["gender"]) for row in rows]

    def dashboard_stats(self) -> dict[str, Any]:
        today = date.today().isoformat()
        with self.connect() as connection:
            total = connection.execute("SELECT COUNT(*) FROM Animals").fetchone()[0]
            categories = {
                row["category"]: row["count"]
                for row in connection.execute(
                    "SELECT category,COUNT(*) AS count FROM Animals GROUP BY category"
                )
            }
            health = {
                row["health_status"]: row["count"]
                for row in connection.execute(
                    "SELECT health_status,COUNT(*) AS count FROM Animals GROUP BY health_status"
                )
            }
            expenses = connection.execute("SELECT COALESCE(SUM(amount),0) FROM Expenses").fetchone()[0]
            vaccines = connection.execute(
                "SELECT COUNT(*) FROM Vaccination WHERE next_vaccination_date BETWEEN ? AND date(?, '+30 days')",
                (today, today),
            ).fetchone()[0]
        return {
            "total": total,
            "categories": categories,
            "healthy": health.get("Healthy", 0),
            "sick": health.get("Sick", 0) + health.get("Under Treatment", 0),
            "expenses": expenses,
            "vaccines": vaccines,
        }

    def notification_rows(self) -> list[sqlite3.Row]:
        today = date.today().isoformat()
        with self.connect() as connection:
            return connection.execute(
                """SELECT title,details,due_date,kind FROM (
                     SELECT 'Upcoming Vaccination' AS title,
                            vaccine_name || ' - ' || animal_id AS details,
                            next_vaccination_date AS due_date,'Vaccination' AS kind
                     FROM Vaccination
                     WHERE next_vaccination_date >= date('now','localtime')
                       AND next_vaccination_date <= date('now','localtime','+30 days')
                     UNION ALL
                     SELECT 'Upcoming Medical Checkup',animal_id,next_checkup_date,'Health'
                     FROM Health
                     WHERE next_checkup_date >= date('now','localtime')
                       AND next_checkup_date <= date('now','localtime','+30 days')
                     UNION ALL
                     SELECT 'Feeding Reminder',name || ' (' || animal_id || ')',date('now','localtime'),'Feeding'
                     FROM Animals AS animal
                     WHERE NOT EXISTS (
                       SELECT 1 FROM Feeding
                       WHERE Feeding.animal_id=animal.animal_id
                         AND Feeding.feeding_date=date('now','localtime')
                     )
                     UNION ALL
                     SELECT 'Sick Animal',name || ' (' || animal_id || ')','', 'Health'
                     FROM Animals WHERE health_status IN ('Sick','Under Treatment')
                     UNION ALL
                     SELECT 'Expected Delivery',animal_id,expected_delivery_date,'Breeding'
                     FROM Breeding
                     WHERE expected_delivery_date >= date('now','localtime')
                       AND expected_delivery_date <= date('now','localtime','+30 days')
                     UNION ALL
                     SELECT 'Low Food Stock',food_name || ': ' || quantity || ' ' || unit,'','Stock'
                     FROM FeedInventory
                     WHERE low_stock_threshold > 0 AND quantity <= low_stock_threshold
                   ) ORDER BY due_date,kind"""
            ).fetchall()

    def backup(self) -> Path:
        backup_dir = ROOT / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        target = backup_dir / f"livestock_backup_{datetime.now():%Y%m%d_%H%M%S_%f}.db"
        with self.connect() as source, sqlite3.connect(target, factory=_ClosingConnection) as destination:
            source.backup(destination)
        return target


__all__ = [
    "ANIMAL_CATEGORIES", "HEALTH_STATUSES", "GENDERS", "VACCINATION_STATUSES",
    "PREGNANCY_STATUSES", "EXPENSE_CATEGORIES", "Database",
]
