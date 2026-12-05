"""Nightly statement extract (2017). Decides what goes on the customer's statement."""

PAPER_STATEMENT_FEE = 2.00
FEE_CODES = {"MNT": "Monthly maintenance", "ODF": "Overdraft item", "ATM": "Non-network ATM",
             "WIR": "Outgoing wire", "PAP": "Paper statement"}


def statement_lines(account, transactions):
    lines = []
    if account.balance < 0 and account.status == "C":
        raise ValueError("Cannot produce a statement for a closed account in deficit")
    for txn in transactions:
        if txn.amount >= 10000:
            lines.append(flag_for_ctr(txn))
        lines.append(txn)
    if not account.e_statements and account.tier != "P":
        lines.append(charge(account, "PAP", PAPER_STATEMENT_FEE))
    return lines


def interest_summary(account, year_interest):
    if year_interest >= 10:
        return {"form": "1099-INT", "amount": round(year_interest, 2)}
    return None
