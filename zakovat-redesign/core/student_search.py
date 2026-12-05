"""Yagona qidiruv qoidasi: ism turlicha yozilsa ham (apostrof, lotin/kirill, so'z tartibi, ortiqcha bo'shliq) topiladi.

Bu modul faqat solishtiradi; ma'lumotni o'zgartirmaydi. Ism kalitida o' va g' dagi apostrof tashlab yuboriladi,
shuning uchun «O'rinboyev», «Oʻrinboyev», «Orinboyev» va «Ўринбоев» bir xil kalitga keladi."""
import re

from .names import normalize_username

_CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z", "и": "i",
    "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t",
    "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "", "ь": "", "ы": "i",
    "э": "e", "ю": "yu", "я": "ya", "ў": "o", "қ": "q", "ғ": "g", "ҳ": "h",
}


def search_key(value) -> str:
    text = normalize_username(value or "")
    text = "".join(_CYR.get(ch, ch) for ch in text)
    text = text.replace("'", "")
    return re.sub(r"\s+", " ", text).strip()


def name_matches(name, query) -> bool:
    """Qidiruvdagi har bir so'z ismning biror joyida bo'lsa mos (so'z tartibi ahamiyatsiz)."""
    tokens = search_key(query).split()
    if not tokens:
        return True
    key = search_key(name)
    return all(t in key for t in tokens)


def digits(raw) -> str:
    return "".join(ch for ch in (raw or "") if ch.isdigit())


def student_matches(student, query, phone_fields=("phone",)) -> bool:
    q = (query or "").strip()
    if not q:
        return True
    if name_matches(student.full_name, q):
        return True
    qd = digits(q)
    return len(qd) >= 3 and any(qd in digits(getattr(student, f, "")) for f in phone_fields)


def find_students(queryset, query, limit=None, phone_fields=("phone",)):
    """queryset ichidan mos o'quvchilar (Python'da filtrlanadi: bazadagi icontains apostrofni tanimaydi)."""
    out = []
    for st in queryset:
        if student_matches(st, query, phone_fields):
            out.append(st)
            if limit and len(out) >= limit:
                break
    return out
