from decimal import Decimal


def money(value: Decimal | int | float, currency: str = "UZS") -> str:
    """25000 -> '25 000 UZS'"""
    n = Decimal(value)
    text = f"{n:,.0f}" if n == n.to_integral_value() else f"{n:,.2f}"
    return f"{text.replace(',', ' ')} {currency}"


def tx_text(tx_type: str, amount: Decimal, currency: str, account: str, category_name: str, note: str | None) -> str:
    sign, label = ("➕", "Kirim") if tx_type == "income" else ("➖", "Chiqim")
    lines = [
        f"{sign} <b>{label}</b>: {money(amount, currency)}",
        f"🏦 Hisob: {account}",
        f"🏷 Kategoriya: {category_name}",
    ]
    if note:
        lines.append(f"📝 {note}")
    return "\n".join(lines)


def summary_text(title: str, s: dict) -> str:
    cur = s["currency"]
    lines = [
        f"📊 <b>{title}</b>",
        f"➕ Kirim: {money(s['income'], cur)}",
        f"➖ Chiqim: {money(s['expense'], cur)}",
        f"💼 Farq: {money(s['net'], cur)}",
    ]
    if s["by_category"]:
        lines.append("")
        lines.append("<b>Chiqim kategoriyalari:</b>")
        for c in s["by_category"]:
            lines.append(f"{c.get('icon') or '•'} {c['name']}: {money(c['amount'], cur)} ({c['share']:.0%})")
    return "\n".join(lines)


def balance_text(bal: dict) -> str:
    lines = ["💳 <b>Balans</b>"]
    for a in bal["accounts"]:
        lines.append(f"{a['name']}: {money(a['balance'], a['currency'])}")
    for cur, total in bal["totals"].items():
        lines.append(f"<b>Jami:</b> {money(total, cur)}")
    return "\n".join(lines)
