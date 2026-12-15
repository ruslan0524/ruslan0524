"""O'quvchi qidiruvi: ism/familiya (qisman, tartib, apostrof, kirill, imlo), telefon (har qanday yozuv) — server va brauzer bir xil."""
import json
import shutil
import subprocess
from pathlib import Path
from unittest import skipUnless

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.models import Student, User
from core.student_search import find_students, student_matches

PEOPLE = {
    "A": ("Davronjonov Ibrohim", "+998901234567", "+998 93 111-22-33"),
    "B": ("Oʻrinboyev Sardor", "+998 90 765 43 21", ""),
    "C": ("G‘ulomov Jasur", "998977654321", ""),
    "D": ("Қодиров Азиз", "+998991112233", ""),
    "E": ("Muxammad Aliyev", "901112233", ""),
    "F": ("Sh'erzod Yo'ldoshev", "+998 88 123 45 67", ""),
}
CASES = [
    ("davr", "A"), ("DAVRONJONOV", "A"), ("ibrohim", "A"), ("Ibrohim Davronjonov", "A"), ("ronjon", "A"),
    ("  davronjonov   ibr ", "A"), ("o'rinboyev", "B"), ("Orinboyev", "B"), ("sardor orinboyev", "B"),
    ("gulomov", "C"), ("g'ulomov", "C"), ("kodirov", "D"), ("қодиров", "D"), ("Qodirov", "D"), ("aziz", "D"),
    ("muhammad", "E"), ("mukhammad aliyev", "E"), ("sherzod yoldoshev", "F"), ("yo`ldoshev", "F"),
    ("901234567", "A"), ("90 123 45 67", "A"), ("+998 90 123-45-67", "A"), ("998901234567", "A"), ("4567", "A"),
    ("(90) 123 45 67", "A"), ("0901234567", "A"), ("90-123-45-67", "A"), ("931112233", "A"), ("93 111 22 33", "A"),
    ("765 43 21", "B"), ("+998977654321", "C"), ("991112233", "D"), ("901112233", "E"), ("88 123 45 67", "F"),
]
NOT = [("davronjonov", "B"), ("12", "A"), ("zzzz", "A"), ("999999999", "A"), ("zzz", "A"), ("ya", "A"), ("yu", "B"), ("yo", "C")]


def _students():
    return {k: Student(full_name=n, phone=p, parent_phone=pp) for k, (n, p, pp) in PEOPLE.items()}


class ServerSearchTests(SimpleTestCase):
    def test_expected_people_are_found(self):
        people = _students()
        for q, k in CASES:
            self.assertTrue(student_matches(people[k], q, ("phone", "parent_phone")), (q, k))

    def test_unrelated_people_are_not(self):
        people = _students()
        for q, k in NOT:
            self.assertFalse(student_matches(people[k], q, ("phone", "parent_phone")), (q, k))

    def test_word_start_matches_come_first(self):
        mid = Student(full_name="Halimov Bobur", phone="+998900000001")   # «ali» so'z ichida
        start = Student(full_name="Aliyev Vali", phone="+998900000002")    # «ali» so'z boshida
        out = find_students([mid, start], "ali")
        self.assertEqual([s.full_name for s in out], ["Aliyev Vali", "Halimov Bobur"])


@skipUnless(shutil.which("node"), "node o'rnatilmagan")
class BrowserSearchParityTests(SimpleTestCase):
    """zk-search.js (brauzer) xuddi shu savollarda serverdagi qoida bilan bir xil natija beradi."""

    def test_js_matches_python(self):
        js = Path(__file__).parent / "static" / "core" / "zk-search.js"
        script = ("const z=require(process.argv[1]);const d=JSON.parse(process.argv[2]);"
                  "console.log(JSON.stringify(d.queries.map(q=>d.people.map(p=>z.matches(p[0],[p[1],p[2]],q)))));")
        queries = [q for q, _ in CASES + NOT]
        people = list(PEOPLE.values())
        out = subprocess.run(["node", "-e", script, str(js), json.dumps({"queries": queries, "people": people})],
                             capture_output=True, text=True, check=True).stdout
        got = json.loads(out)
        py = _students()
        for qi, q in enumerate(queries):
            for pi, (k, st) in enumerate(py.items()):
                self.assertEqual(got[qi][pi], student_matches(st, q, ("phone", "parent_phone")), (q, k))


class LivePagesTests(TestCase):
    def test_students_page_carries_parent_phone_for_live_search(self):
        admin = User.objects.create_user("lv_admin", password="x", role="admin", is_staff=True)
        Student.objects.create(full_name="Sinov Bola", phone="+998901112233", parent_phone="+998931234567")
        self.client.force_login(admin)
        html = self.client.get(reverse("dashboard_students")).content.decode()
        self.assertIn('data-phone="+998901112233|+998931234567"', html)
        self.assertIn("zk-search.js", html)
