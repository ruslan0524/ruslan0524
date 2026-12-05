"""Foydalanuvchi nomini solishtirish uchun yagona qoida.

Bir xil ismni turlicha yozish (katta-kichik harf, ortiqcha bo'shliq, apostrof turlari)
kirishni buzmasligi uchun nom avval shu funksiya orqali normallashtiriladi.
Bu modul hech narsani import qilmaydi, shuning uchun modellar va backend'lar uni xavfsiz ishlatadi.
"""

import re
import unicodedata

# O'zbek tilida o' va g' dagi apostrof o'rnida ishlatiladigan barcha belgilar
APOSTROPHES = "’‘ʻʼ`´"


def normalize_username(value: str) -> str:
    value = unicodedata.normalize("NFKC", value or "")
    for ch in APOSTROPHES:
        value = value.replace(ch, "'")
    value = re.sub(r"\s+", " ", value).strip()
    return value.casefold()
