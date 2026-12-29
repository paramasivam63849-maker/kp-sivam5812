"""Reset an administrator password from the local command line."""

from getpass import getpass

from database import Database


def main() -> None:
    db = Database()

    username = input("Enter your existing Admin Username: ").strip()
    if not username:
        print("Admin Username is required.")
        return

    new_password = getpass("Enter New Password: ")
    confirm = getpass("Confirm New Password: ")

    if len(new_password) < 8:
        print("Password must be at least 8 characters")
        return
    if new_password != confirm:
        print("Password does not match")
        return

    password_hash, salt = db._hash_password(new_password)
    with db.connect() as con:
        cursor = con.execute(
            "UPDATE Admin SET password_hash=?, salt=? WHERE username=?",
            (password_hash, salt, username),
        )
        updated = cursor.rowcount

    if updated:
        print("New Password Set Successfully!")
    else:
        print("Admin Username Not Found!")


if __name__ == "__main__":
    main()
