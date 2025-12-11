import re

ROMAN_MAP = {
    "1": "I", "2": "II", "3": "III", "4": "IV", "5": "V",
    "6": "VI", "7": "VII", "8": "VIII", "9": "IX", "10": "X"
}

def normalize(text: str) -> str:
    """Normalize message content: remove symbols (except .), lowercase, trim spacing."""
    cleaned = re.sub(r"[^\w\s.]", " ", text)
    cleaned = cleaned.replace(".", "")
    return " ".join(cleaned.split()).lower()

def query_to_pattern(query: str):
    """Return a function that matches message text against the query."""
    stripped = query.strip()
    ends_with_star = stripped.endswith("*")
    base = stripped.rstrip("*").strip()

    # Exact match, case-sensitive, if no wildcard
    if not ends_with_star:
        return lambda text: base == text.strip()

    # Fuzzy regex match if ends with '*'
    tokens = normalize(base).split()
    pattern_parts = []

    for token in tokens:
        if token.isdigit() and token in ROMAN_MAP:
            roman = ROMAN_MAP[token]
            pattern = f"(?:{token}|{roman}|{roman.lower()})"
        else:
            pattern = re.escape(token)
        pattern_parts.append(pattern)

    joined = r"\s*".join(pattern_parts)
    joined += r".*"

    pattern = re.compile(joined, re.IGNORECASE)
    return lambda text: bool(pattern.search(normalize(text)))
