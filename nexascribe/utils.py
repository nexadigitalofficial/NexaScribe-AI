import re
import unicodedata

MANGLED_MAP = {
    '²': 'ı', 'Í': 'Ö', '÷': 'ö', '■': 'ş', 'Ã': 'Ç', '': 'ü',
    '³': 'ü', '­': 'ğ', '¦': 'İ', 'Æ': "'", 'Â': 'â', 'Ì': 'Ş',
    'ã¶': 'ö', 'ã¼': 'ü', 'ã§': 'ç', 'ãş': 'ş', 'ãŸ': 'ş', 'ä±': 'ı',
    'äŸ': 'ğ', 'â€¢': '', 'Ã§': 'ç', 'Ã¶': 'ö', 'Ã¼': 'ü', 'Ã°': 'ğ',
    '：': ':', '＇': "'", '＂': '"', '？': '?'
}

def clean_turkish_text(text: str) -> str:
    if not text:
        return ""
    for bad, good in MANGLED_MAP.items():
        text = text.replace(bad, good)
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
    return text.strip()

def sanitize_filename(name: str) -> str:
    name = clean_turkish_text(name)
    return re.sub(r'[\\/*?:"<>|]', "", name).strip()
