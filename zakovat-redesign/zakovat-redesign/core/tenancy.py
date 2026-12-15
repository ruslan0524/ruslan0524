"""Tashkilot (tenant) mosligi qoidalari.

Qoidalar (faqat bog'langan maydonlar to'ldirilgan bo'lsa tekshiriladi; NULL — eski/legacy holat, ruxsat etiladi):
- Group.course.organization va Group.organization bir xil bo'lishi kerak (course tashkilotga ega bo'lsa).
- Group.branch.organization va Group.organization bir xil bo'lishi kerak.
- Filial biriktirilgan guruhda tashkilot ham bo'lishi shart.
"""

from django.core.exceptions import ValidationError


def check_group_tenancy(group) -> None:
    errors = []
    org_id = group.organization_id

    if group.branch_id:
        if org_id is None:
            errors.append("Filial biriktirilgan guruhda tashkilot ham ko'rsatilishi shart.")
        elif group.branch.organization_id != org_id:
            errors.append("Filial boshqa tashkilotga tegishli.")

    if org_id and group.course_id:
        course_org_id = group.course.organization_id
        if course_org_id and course_org_id != org_id:
            errors.append("Kurs boshqa tashkilotga tegishli.")

    if errors:
        raise ValidationError(errors)
