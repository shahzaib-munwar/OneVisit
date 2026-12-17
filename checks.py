import re
from datetime import date

def norm(name):
    return " ".join(re.sub(r"[^\w\s]", " ", name.lower()).split())

def mask(cnic):
    d = re.sub(r"\D", "", cnic)
    return f"*****-*******-{d[-1]}" if len(d) == 13 else ""

def find_issues(required, expiry_needed, records, today=None):
    today = today or date.today()
    issues = [f"Missing: {d}" for d in required if d not in records]
    for field, label in (("name", "Name"), ("dob", "Date of birth")):
        seen = {}
        for doc, r in records.items():
            if r.get(field):
                key = norm(r[field]) if field == "name" else r[field]
                seen.setdefault(key, []).append(doc)
        if len(seen) > 1:
            issues.append(f"{label} differs between: " + " / ".join(", ".join(v) for v in seen.values()))
    for doc, r in records.items():
        exp = r.get("expiry")
        # The document being renewed may be expired; only supporting ones must be valid.
        if doc in expiry_needed:
            if not exp:
                issues.append(f"Enter the expiry date for {doc}")
            elif exp < today:
                issues.append(f"Expired: {doc} ({exp})")
    return issues
