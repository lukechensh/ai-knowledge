import re

UNIT_SECONDS: dict[str, int] = {
    'd': 86400,
    'h': 3600,
    'm': 60,
    's': 1,
}
DURATION_PATTERN = re.compile(r'\s*(\d+)([dhms])\s*')
ROMAN_PATTERN = re.compile(
    r'^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$'
)
ROMAN_VALUES: dict[str, int] = {
    'I': 1,
    'V': 5,
    'X': 10,
    'L': 50,
    'C': 100,
    'D': 500,
    'M': 1000,
}
BYTE_BASE = 1024
BYTE_UNITS = ('B', 'KB', 'MB', 'GB', 'TB')
LAST_INDEX = -1


def parse_duration(text: str) -> int:
    """Parse a duration string into total seconds."""
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError('parse_duration: empty input')
    total, pos = 0, 0
    while pos < len(cleaned):
        match = DURATION_PATTERN.match(cleaned, pos)
        if match is None:
            raise ValueError('parse_duration: invalid format')
        amount, unit = match.groups()
        total += int(amount) * UNIT_SECONDS[unit]
        pos = match.end()
    return total


def roman_to_int(text: str) -> int:
    """Convert a standard Roman numeral string to an integer."""
    cleaned = text.strip().upper()
    if not cleaned or ROMAN_PATTERN.match(cleaned) is None:
        raise ValueError('roman_to_int: invalid roman numeral')
    total, prev = 0, 0
    for char in reversed(cleaned):
        val = ROMAN_VALUES[char]
        if val < prev:
            total -= val
            continue
        total += val
        prev = val
    return total


def merge_intervals(
    intervals: list[tuple[int, int]],
) -> list[tuple[int, int]]:
    """Merge overlapping or adjacent closed integer intervals."""
    merged: list[tuple[int, int]] = []
    for start, end in sorted(intervals):
        if start > end:
            raise ValueError('merge_intervals: start exceeds end')
        if not merged or start > merged[LAST_INDEX][1]:
            merged.append((start, end))
            continue
        prev_start, prev_end = merged[LAST_INDEX]
        merged[LAST_INDEX] = (prev_start, max(prev_end, end))
    return merged


def format_bytes(size: int) -> str:
    """Format a byte count into a human-readable string."""
    if size < 0:
        raise ValueError('format_bytes: size must be non-negative')
    if size < BYTE_BASE:
        return f'{size} {BYTE_UNITS[0]}'
    value = float(size)
    unit_idx = 0
    max_idx = len(BYTE_UNITS) - 1
    while value >= BYTE_BASE and unit_idx < max_idx:
        value /= BYTE_BASE
        unit_idx += 1
    return f'{value:.1f} {BYTE_UNITS[unit_idx]}'


def wrap_text(text: str, width: int) -> str:
    """Wrap text into lines no longer than the given width."""
    if width <= 0:
        raise ValueError('wrap_text: width must be positive')
    lines: list[str] = []
    for word in text.split():
        if not lines or len(lines[LAST_INDEX]) + 1 + len(word) > width:
            lines.append(word)
            continue
        lines[LAST_INDEX] = f'{lines[LAST_INDEX]} {word}'
    return '\n'.join(lines)
