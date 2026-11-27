"""Operating expenses and net income (milestone 8, N6). Admin tutor only.

An expense: day, category, what for, amount, paid from (one of the Capycourse accounts; an NTD account means the
amount is in NTD) and a note. Net income = what CapyCourse kept (RECORDS Q: billed - teachers' pay) - expenses.
In the one updated Excel copy: the typed sheet CAPY EXPENSES (excel_expenses) and part 8 of CAPY BILLED MONEY."""

# The starting categories (owner can change them: Settings → Expense categories)
START_CATEGORIES = ("Rent", "Internet & phone", "Teaching materials", "Marketing", "Transport", "Bank fees", "Other")


def ensure_categories(db):
    """The starting list, once (a list the owner emptied stays empty)."""
    if db.setting("expense_categories_made"):
        return
    if not db.value("SELECT COUNT(*) FROM expense_categories"):
        for name in START_CATEGORIES:
            db.insert("expense_categories", {"name": name, "removed": 0})
    db.set_setting("expense_categories_made", "1")
    db.commit()


def categories(db, with_removed: bool = False) -> list[dict]:
    ensure_categories(db)
    where = "" if with_removed else "WHERE COALESCE(removed, 0) = 0"
    return db.all(f"SELECT * FROM expense_categories {where} ORDER BY id")


def account_currency(db) -> dict:
    """{account name (casefold): 'IDR' / 'NTD'}"""
    return {a["name"].casefold(): a["currency"] or "IDR" for a in db.all("SELECT name, currency FROM payment_accounts")}


def currency_of(e: dict, currencies: dict) -> str:
    return currencies.get((e.get("paid_from") or "").casefold(), "IDR")


def idr(e: dict, currencies: dict, rate: float) -> int:
    """The expense in rupiah (an NTD account: x the rate, like the Excel's Setup AC16)."""
    amount = e["amount"] or 0
    return round(amount * rate) if currency_of(e, currencies) == "NTD" else amount


def rows(db, prefix: str, rate: float, real_only: bool = False) -> list[dict]:
    """The expenses of a month ('2026-11') or a year ('2026'), oldest first, each with its currency and rupiah.
    real_only: without the practice (made-up) expenses, as in the Excel copy."""
    cur = account_currency(db)
    real = " AND COALESCE(is_practice, 0) = 0" if real_only else ""
    out = db.all(f"SELECT * FROM expenses WHERE COALESCE(removed, 0) = 0 AND day LIKE ?{real} ORDER BY day, id",
                 prefix + "%")
    for e in out:
        e["currency"] = currency_of(e, cur)
        e["idr"] = idr(e, cur, rate)
    return out


def per_category(items: list[dict]) -> list[tuple[str, int]]:
    """[(category, rupiah)] biggest first."""
    out: dict[str, int] = {}
    for e in items:
        out[e["category"]] = out.get(e["category"], 0) + e["idr"]
    return sorted(out.items(), key=lambda x: (-x[1], x[0].casefold()))


def month_view(db, month: str, rate: float, kept: int) -> dict:
    items = rows(db, month, rate)
    total = sum(e["idr"] for e in items)
    practice = sum(e["idr"] for e in items if e.get("is_practice"))
    return {"items": items, "by_category": per_category(items), "total": total, "net": kept - total,
            "practice": practice}


def year_view(db, year: str, rate: float, kept_per_month: dict, real_only: bool = False) -> dict:
    """Per month: expenses and net income (kept - expenses); per category per month."""
    items = rows(db, year, rate, real_only)
    months = [f"{year}-{m:02d}" for m in range(1, 13)]
    spent = {mm: sum(e["idr"] for e in items if e["day"].startswith(mm)) for mm in months}
    cats: dict[str, dict] = {}
    for e in items:
        c = cats.setdefault(e["category"], {mm: 0 for mm in months} | {"total": 0})
        c[e["day"][:7]] += e["idr"]
        c["total"] += e["idr"]
    net = {mm: kept_per_month.get(mm, 0) - spent[mm] for mm in months}
    return {"months": months, "spent": spent, "net": net, "total": sum(spent.values()),
            "net_total": sum(net.values()), "categories": sorted(cats.items(), key=lambda x: -x[1]["total"])}
