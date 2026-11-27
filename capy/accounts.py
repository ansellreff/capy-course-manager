"""The Capy Course payment accounts: a list (add, edit, remove = archive, restore), each with its account name (as in
the Excel's BANK ACCOUNT / Setup AF list), bank, account number, account holder and currency. Students see the
accounts marked "show to students" on the Pay page; the admin tutor chooses one as "paid into" when accepting a
payment. The same list goes into the updated Excel copy (Setup AV:AZ)."""


def accounts(db, active_only: bool = True) -> list[dict]:
    where = "WHERE active = 1" if active_only else ""
    return db.all(f"SELECT * FROM payment_accounts {where} ORDER BY active DESC, id")


def names(db) -> list[str]:
    return [a["name"] for a in accounts(db)]


def for_students(db) -> list[dict]:
    return [a for a in accounts(db) if a["show_students"]]


def upsert_from_excel(db, name: str, details: dict | None = None):
    """An account from the Excel: added when new; bank / number / holder / currency filled from the Excel's own
    columns when it has them (Setup AV:AZ), never emptied by an import."""
    row = db.one("SELECT * FROM payment_accounts WHERE lower(name) = ?", name.lower())
    details = {k: v for k, v in (details or {}).items() if v not in (None, "")}
    if row is None:
        db.insert("payment_accounts", {"name": name, **details})
    elif details:
        db.update("payment_accounts", row["id"], details)
