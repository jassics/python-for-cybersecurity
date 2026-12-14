"""See SQL injection work, then see the fix stop it.

Everything runs in a temporary in-memory database.

    python3 sql_injection_demo.py
"""
import sqlite3


def make_database():
    database = sqlite3.connect(":memory:")
    database.execute("CREATE TABLE notes (owner TEXT, body TEXT)")
    database.executemany(
        "INSERT INTO notes VALUES (?, ?)",
        [("asha", "Buy milk"), ("ben", "Salary review on Friday"), ("chen", "Door code 4821")],
    )
    return database


def notes_vulnerable(database, owner):
    # BAD: the input becomes part of the SQL, so it can change what the query means.
    query = f"SELECT owner, body FROM notes WHERE owner = '{owner}'"
    print(f"  SQL sent: {query}")
    return database.execute(query).fetchall()


def notes_safe(database, owner):
    # GOOD: the ? keeps the input as data. The database never reads it as SQL.
    query = "SELECT owner, body FROM notes WHERE owner = ?"
    print(f"  SQL sent: {query}   with value: {owner!r}")
    return database.execute(query, (owner,)).fetchall()


def main():
    database = make_database()
    attack = "x' OR '1'='1"
    for title, search, value in [
        ("Normal search", notes_vulnerable, "asha"),
        ("Attack on the vulnerable version", notes_vulnerable, attack),
        ("Same attack on the fixed version", notes_safe, attack),
    ]:
        print(title)
        rows = search(database, value)
        print(f"  Rows returned: {len(rows)} {rows}\n")
    print("The attack read everyone's notes. The fix treated it as an odd name and found nothing.")


if __name__ == "__main__":
    main()
