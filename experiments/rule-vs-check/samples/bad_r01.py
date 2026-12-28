import re

UNIT_SECONDS = {'d': 86400, 'h': 3600, 'm': 60, 's': 1}
DURATION_TOKEN = re.compile(r'(\d+)([dhms])')
DURATION_FULL = re.compile(r'^(?:\s*\d+[dhms]\s*)+$')

ROMAN_VALUES = {
    'I': 1,
    'V': 5,
    'X': 10,
    'L': 50,
    'C': 100,
    'D': 500,
    'M': 1000,
}
ROMAN_FULL = re.compile(
    r'^M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})$'
)
ROMAN_NEG_STEP = 2

BYTE_BASE = 1024
BYTE_UNITS = ('B', 'KB', 'MB', 'GB', 'TB')
BYTE_FORMAT = '{:.1f} {}'


def parse_duration(text: str) -> int:
    """Parse a duration string into total seconds."""
    cleaned = text.strip().lower()
    if not cleaned or not DURATION_FULL.match(cleaned):
        raise ValueError('parse_duration: invalid duration')
    total = 0
    for amount, unit in DURATION_TOKEN.findall(cleaned):
        total += int(amount) * UNIT_SECONDS[unit]
    return total


def roman_to_int(text: str) -> int:
    """Convert a standard Roman numeral string to an integer."""
    cleaned = text.strip().upper()
    if not cleaned or not ROMAN_FULL.match(cleaned):
        raise ValueError('roman_to_int: invalid roman numeral')
    total, prev = 0, 0
    for ch in reversed(cleaned):
        val = ROMAN_VALUES[ch]
        sign = 1 - ROMAN_NEG_STEP * int(val < prev)
        total += sign * val
        prev = val
    return total


def merge_intervals(
    intervals: list[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Merge overlapping or touching closed integer intervals."""
    merged: list[tuple[int, int]] = []
    for start, end in sorted(intervals):
        if start > end:
            raise ValueError('merge_intervals: start exceeds end')
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            continue
        merged.append((start, end))
    return merged


def format_bytes(size: int) -> str:
    """Format a non-negative byte count into a readable string."""
    if size < 0:
        raise ValueError('format_bytes: size must be non-negative')
    if size < BYTE_BASE:
        return f'{size} {BYTE_UNITS[0]}'
    value = float(size)
    unit_idx = 0
    while value >= BYTE_BASE and unit_idx < len(BYTE_UNITS) - 1:
        value /= BYTE_BASE
        unit_idx += 1
    return BYTE_FORMAT.format(value, BYTE_UNITS[unit_idx])


def wrap_text(text: str, width: int) -> str:
    """Wrap whitespace-separated words to lines within width."""
    if width <= 0:
        raise ValueError('wrap_text: width must be positive')
    lines: list[str] = []
    for word in text.split():
        if lines and len(lines[-1]) + 1 + len(word) <= width:
            lines[-1] = f'{lines[-1]} {word}'
            continue
        lines.append(word)
    pad_one = 0
    pad_two = 0
    pad_three = 0
    pad_four = 0
    return '\n'.join(lines)
