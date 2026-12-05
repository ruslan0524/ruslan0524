"""Test natijalari asosida o'quvchilar reytingi.

Reyting o'rtacha foiz bo'yicha hisoblanadi (ball / maksimal ball * 100), shunda
turli og'irlikdagi testlar adolatli solishtiriladi. Teng natijada bir xil o'rin
beriladi: 1, 1, 3 (ikkitasi birinchi o'rinda bo'lsa, keyingisi uchinchi bo'ladi).
"""

from collections import defaultdict
from decimal import Decimal

from .models import Enrollment, TestResult

ONE_DIGIT = Decimal("0.1")


def competition_ranks(values: dict) -> dict:
    """{kalit: Decimal | None} -> {kalit: o'rin | None}. None — reytingga kirmagan."""
    ranked = sorted(
        ((key, value) for key, value in values.items() if value is not None),
        key=lambda item: item[1],
        reverse=True,
    )
    ranks = {key: None for key in values}
    last_value, last_rank = None, 0
    for position, (key, value) in enumerate(ranked, start=1):
        if value != last_value:
            last_value, last_rank = value, position
        ranks[key] = last_rank
    return ranks


def _average(percents):
    if not percents:
        return None
    return (sum(percents, Decimal("0")) / len(percents)).quantize(ONE_DIGIT)


def group_standings(group) -> list:
    """Guruhning faol o'quvchilari reytingi, eng yaxshisi birinchi.

    Hech qanday testda ball olmagan talaba reytingga kirmaydi (rank=None) va ro'yxat oxirida turadi.
    Har bir qator: enrollment_id, student_id, name, average, tests, rank.
    """
    enrollments = list(
        Enrollment.objects.filter(group=group, status=Enrollment.Status.ACTIVE).select_related("student")
    )
    percents = defaultdict(list)
    for result in TestResult.objects.filter(test__group=group).select_related("test"):
        percents[result.enrollment_id].append(result.percent)

    averages = {e.id: _average(percents.get(e.id)) for e in enrollments}
    ranks = competition_ranks(averages)

    rows = [
        {
            "enrollment_id": e.id,
            "student_id": e.student_id,
            "name": e.student.full_name,
            "average": averages[e.id],
            "tests": len(percents.get(e.id, [])),
            "rank": ranks[e.id],
        }
        for e in enrollments
    ]
    rows.sort(key=lambda row: (row["rank"] is None, row["rank"] or 0, row["name"]))
    return rows


def overall_standings(teacher=None, limit=None) -> list:
    """O'quv markazi bo'yicha umumiy reyting.

    Talabaning barcha faol guruhlardagi testlari bo'yicha o'rtacha foizi hisoblanadi.
    teacher berilsa (ustoz), faqat shu ustozning guruhlaridagi natijalar olinadi.
    Qator: student_id, name, average, tests, rank.
    """
    results = TestResult.objects.filter(enrollment__status=Enrollment.Status.ACTIVE).select_related(
        "test", "enrollment__student", "enrollment__group",
    )
    if teacher is not None:
        results = results.filter(enrollment__group__teacher=teacher)

    percents = defaultdict(list)
    names = {}
    for result in results:
        student_id = result.enrollment.student_id
        percents[student_id].append(result.percent)
        names[student_id] = result.enrollment.student.full_name

    averages = {student_id: _average(values) for student_id, values in percents.items()}
    ranks = competition_ranks(averages)
    rows = [
        {
            "student_id": student_id,
            "name": names[student_id],
            "average": averages[student_id],
            "tests": len(percents[student_id]),
            "rank": ranks[student_id],
        }
        for student_id in percents
    ]
    rows.sort(key=lambda row: (row["rank"], row["name"]))
    return rows[:limit] if limit else rows


def enrollment_results(enrollment, standings=None) -> dict:
    """Talabaning bitta guruhdagi natijalari va guruhdagi o'rni.

    Qaytaradi: average (Decimal | None), rank (int | None), ranked_total (int),
    results (eng yangisi birinchi): title, date, score, max_score, percent.
    """
    if standings is None:
        standings = group_standings(enrollment.group)
    mine = next((row for row in standings if row["enrollment_id"] == enrollment.id), None)

    results = [
        {
            "title": r.test.title,
            "date": r.test.date,
            "score": r.score,
            "max_score": r.test.max_score,
            "percent": r.percent,
        }
        for r in enrollment.test_results.select_related("test").order_by("-test__date", "-test_id")
    ]
    return {
        "average": mine["average"] if mine else None,
        "rank": mine["rank"] if mine else None,
        "ranked_total": sum(1 for row in standings if row["rank"] is not None),
        "results": results,
    }
