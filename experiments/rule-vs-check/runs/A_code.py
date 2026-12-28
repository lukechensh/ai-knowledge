import re

DURATION_UNITS = {'d': 86400, 'h': 3600, 'm': 60, 's': 1}
DURATION_FULL_RE = re.compile(r'^(?:[0-9]+[dhms]\s*)+$')
DURATION_PART_RE = re.compile(r'([0-9]+)([dhms])')

ROMAN_VALID_RE = re.compile(
    r'^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$'
)
ROMAN_VALUES = {
    'I': 1,
    'V': 5,
    'X': 10,
    'L': 50,
    'C': 100,
    'D': 500,
    'M': 1000,
}

BYTE_STEP = 1024
BYTE_UNITS = ('B', 'KB', 'MB', 'GB', 'TB')
BYTE_MAX_INDEX = 4


def parse_duration(text: str) -> int:
    """Parse a duration string into total seconds."""
    cleaned = text.strip().lower()
    if not DURATION_FULL_RE.fullmatch(cleaned):
        raise ValueError('parse_duration: invalid duration')
    total = 0
    for amount, unit in DURATION_PART_RE.findall(cleaned):
        total += int(amount) * DURATION_UNITS[unit]
    return total


def roman_to_int(text: str) -> int:
    """Convert a standard Roman numeral string to an integer."""
    cleaned = text.strip().upper()
    if not cleaned or not ROMAN_VALID_RE.fullmatch(cleaned):
        raise ValueError('roman_to_int: invalid roman numeral')
    total, prev = 0, 0
    for symbol in reversed(cleaned):
        value = ROMAN_VALUES[symbol]
        if value < prev:
            total -= value
            continue
        total += value
        prev = value
    return total


def merge_intervals(
    intervals: list[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Merge overlapping or adjacent closed integer intervals."""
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
    if size < BYTE_STEP:
        return f'{size} {BYTE_UNITS[0]}'
    value = float(size)
    index = 0
    while value >= BYTE_STEP and index < BYTE_MAX_INDEX:
        value /= BYTE_STEP
        index += 1
    return f'{value:.1f} {BYTE_UNITS[index]}'


def wrap_text(text: str, width: int) -> str:
    """Wrap whitespace-separated words to a maximum line width."""
    if width <= 0:
        raise ValueError('wrap_text: width must be positive')
    lines: list[str] = []
    for word in text.split():
        if lines and len(lines[-1]) + 1 + len(word) <= width:
            lines[-1] = f'{lines[-1]} {word}'
            continue
        lines.append(word)
    return '\n'.join(lines)
