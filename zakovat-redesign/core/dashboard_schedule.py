"""Dars jadvali: har bir hafta kuni bo'yicha guruhlar va vaqtlar."""

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render
from django.utils import timezone

from .attendance_rules import DAY_CODES, DAY_FULL, parse_schedule
from .schedule_conflicts import end_time
from .dashboard import _can_use_panel, _teacher_name, _visible_groups
from .templatetags.zk_ui import subject_color


@login_required
def schedule_view(request):
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    days = [{"code": c, "label": DAY_FULL[i], "items": []} for i, c in enumerate(DAY_CODES)]
    from django.db.models import Count
    from .models import Enrollment
    groups = list(_visible_groups(request.user).select_related("course", "teacher"))
    counts = dict(Enrollment.objects.filter(status=Enrollment.Status.ACTIVE, group__in=groups)
                  .values_list("group_id").annotate(n=Count("id")))
    for group in groups:
        day_set, time_str = parse_schedule(group.schedule)
        for day in days:
            if day["code"] in day_set:
                day["items"].append({
                    "id": group.id, "time": time_str or "—", "course": group.course.name, "group": group.name,
                    "teacher": _teacher_name(group.teacher), "color": subject_color(group.course.name),
                    "until": end_time(time_str, group.lesson_minutes), "room": group.room,
                    "students": counts.get(group.id, 0),
                })
    for day in days:
        day["items"].sort(key=lambda x: x["time"])
    today_idx = timezone.localdate().weekday()
    for i, day in enumerate(days):
        day["today"] = i == today_idx
        day["short"] = ("Du", "Se", "Chor", "Pay", "Ju", "Sha", "Yak")[i]
    return render(request, "dashboard/jadval.html", {"days": days, "today_idx": today_idx,
                                                     "total": sum(len(d["items"]) for d in days)})
