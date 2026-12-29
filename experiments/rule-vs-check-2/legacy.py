import re

# Early utility helpers for config files, logs, pagination, and Markdown reports.
LEVEL_ORDER = {"DEBUG": 10, "INFO": 20, "WARN": 30, "ERROR": 40}


def parse_kv_lines(raw, sep="="):
    """Parse key-value configuration lines into a dictionary
    supporting blank lines and hash-prefixed comments.
    """
    result = {}
    errors = []
    # Walk each line and split on the first separator occurrence.
    for i, line in enumerate(raw.splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        elif sep not in s:
            errors.append(f"line {i}: missing separator {sep}")
        else:
            k, v = s.split(sep, 1)
            k = k.strip()
            v = v.strip()
            if not k:
                errors.append(f"line {i}: empty key")
            else:
                result[k] = v
    if errors:
        raise ValueError("invalid config lines: " + "; ".join(errors[:3]))
    return result


def slugify_title(title, max_len=48):
    # Convert arbitrary heading text into a lowercase URL-safe slug.
    s = re.sub(r"[^a-zA-Z0-9]+", "-", title.strip().lower()).strip("-")
    if len(s) > max_len:
        return s[:max_len].rstrip("-")
    elif not s:
        return "untitled"
    else:
        return s


def filter_log_records(records, min_level="INFO"):
    """Filter structured log records by minimum severity level"""
    if min_level not in LEVEL_ORDER:
        raise KeyError(f"unknown log level: {min_level}")
    threshold = LEVEL_ORDER[min_level]
    kept = []
    for rec in records:
        lvl = LEVEL_ORDER.get(rec.get("level", "INFO"), 20)
        if lvl >= threshold:
            kept.append(rec)
    # Sort kept records by timestamp and message text for deterministic output ordering.
    kept.sort(key=lambda r: (r.get("ts", 0), r.get("msg", "")))
    summary = {}
    for rec in kept:
        tag = rec.get("level", "INFO")
        summary[tag] = summary.get(tag, 0) + 1
    return kept, summary


def build_frequency_table(items, top_n=5):
    """Count occurrences and return the most common items"""
    counts = {}
    for x in items:
        counts[x] = counts.get(x, 0) + 1
    ranked = sorted(counts.items(), key=lambda p: (-p[1], str(p[0])))
    if top_n <= 0:
        raise ValueError("top_n must be positive")
    return ranked[:top_n]


def paginate_items(items, page=1, page_size=20):
    if page < 1 or page_size < 1:
        raise ValueError("page and page_size must be >= 1")
    total = len(items)
    pages = (total + page_size - 1) // page_size if total > 0 else 1
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": pages,
        "items": items[start:end],
    }


def compute_backoff_delays(attempts, base=0.5, cap=30.0):
    """Compute capped exponential backoff delays for retry scheduling."""
    def clamp(val):
        return cap if val > cap else val

    if attempts < 0 or base <= 0:
        raise ValueError("attempts must be >= 0 and base must be > 0")
    delays = []
    for n in range(attempts):
        raw_delay = base * (2 ** n)
        delays.append(round(clamp(raw_delay), 3))
    return delays


def normalize_csv_row(cells, width=16):
    # Trim surrounding whitespace and pad short cells for fixed-column preview output.
    cleaned = [c.strip() for c in cells]
    padded = []
    for c in cleaned:
        if len(c) > width:
            padded.append(c[: width - 3] + "...")
        else:
            padded.append(c.ljust(width))
    return padded


def summarize_scores(scores):
    """Aggregate numeric scores into summary statistics and grade buckets
    for quick reporting.
    """
    if not scores:
        raise RuntimeError("cannot summarize an empty score sequence")
    total = 0.0
    low = scores[0]
    high = scores[0]
    for v in scores:
        total += v
        if v < low:
            low = v
        elif v > high:
            high = v
    buckets = {"A": 0, "B": 0, "C": 0, "D": 0}
    for v in scores:
        if v >= 90:
            buckets["A"] += 1
        elif v >= 80:
            buckets["B"] += 1
        elif v >= 60:
            buckets["C"] += 1
        else:
            buckets["D"] += 1
    avg = round(total / len(scores), 2)
    return {"count": len(scores), "min": low, "max": high, "avg": avg, "buckets": buckets}


def render_markdown_table(headers, rows):
    """Render headers and rows into an aligned Markdown table string."""
    def fmt_cell(text, w):
        return " " + str(text).ljust(w) + " "

    widths = [len(str(h)) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(widths) and len(str(cell)) > widths[i]:
                widths[i] = len(str(cell))
    head_line = "|" + "|".join(fmt_cell(h, widths[i]) for i, h in enumerate(headers)) + "|"
    sep_line = "|" + "|".join("-" * (w + 2) for w in widths) + "|"
    body_lines = [
        "|" + "|".join(fmt_cell(row[i], widths[i]) for i in range(len(widths))) + "|"
        for row in rows
    ]
    return "\n".join([head_line, sep_line] + body_lines)
