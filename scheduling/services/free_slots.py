from datetime import datetime, time, timedelta

from django.utils import timezone

from .overlap import overlaps, subtract_interval
from .duration import resolve_duration
from appointments.services.active_appointments import active_appointments


def get_free_slots(provider, service, date, duration_minutes=None, exclude_appointment_id=None):
    """ساعت‌های آزاد یک ارائه‌دهنده برای یک خدمت در یک روز."""
    duration = resolve_duration(service, duration_minutes)
    step = service.step_minutes or 15
    now = timezone.now()
    skip_past = date == timezone.localtime(now).date()
    slots = []

    if service.capacity == 1:
        for start, end in _free_intervals(provider, date, now, exclude_appointment_id):
            current = start
            while current + timedelta(minutes=duration) <= end:
                if not skip_past or current >= now:
                    slots.append(current.time())
                current += timedelta(minutes=step)
        return slots

    base_intervals = _base_intervals(provider, date)
    active = _active_appointments(provider, date, now, exclude_appointment_id)
    for start, end in base_intervals:
        current = start
        while current + timedelta(minutes=duration) <= end:
            if not skip_past or current >= now:
                candidate_end = current + timedelta(minutes=duration)
                count = 0
                blocked_by_other_service = False
                same_service = []
                for appt in active:
                    appt_start = timezone.localtime(appt.start_at)
                    appt_end = timezone.localtime(appt.end_at)
                    if overlaps(current, candidate_end, appt_start, appt_end):
                        if appt.service_id != service.id:
                            blocked_by_other_service = True
                            break
                        same_service.append((appt_start, appt_end))
                if same_service:
                    events = []
                    for appt_start, appt_end in same_service:
                        if appt_end > current and appt_start < candidate_end:
                            events.append((max(appt_start, current), 1))
                            events.append((min(appt_end, candidate_end), -1))
                    concurrent = 0
                    for _, change in sorted(events, key=lambda event: (event[0], event[1])):
                        concurrent += change
                        count = max(count, concurrent)
                if not blocked_by_other_service and count < service.capacity:
                    slots.append(current.time())
            current += timedelta(minutes=step)
    return slots


def _base_intervals(provider, date):
    """ساعت کاری منهای مرخصی، بدون کم کردن نوبت‌ها."""
    our_weekday = (date.weekday() + 2) % 7
    intervals = []
    for wh in provider.working_hours.filter(weekday=our_weekday):
        intervals.append((
            timezone.make_aware(datetime.combine(date, wh.start_time)),
            timezone.make_aware(datetime.combine(date, wh.end_time)),
        ))
    intervals = _merge_intervals(intervals)
    for to in provider.time_offs.filter(date=date):
        if to.start_time is None and to.end_time is None:
            return []
        if to.start_time is None or to.end_time is None:
            continue
        off_start = timezone.make_aware(datetime.combine(date, to.start_time))
        off_end = timezone.make_aware(datetime.combine(date, to.end_time))
        intervals = [
            piece
            for start, end in intervals
            for piece in subtract_interval(start, end, off_start, off_end)
        ]
    return _merge_intervals(intervals)


def _merge_intervals(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _active_appointments(provider, date, now, exclude_appointment_id=None):
    """نوبت‌های فعالِ هم‌پوشان با روز موردنظر، بدون هولدهای منقضی."""
    day_start = timezone.make_aware(
        datetime.combine(date, time.min)
    )
    day_end = timezone.make_aware(
        datetime.combine(date + timedelta(days=1), time.min)
    )

    queryset = active_appointments(provider=provider, now=now).filter(
        start_at__lt=day_end,
        end_at__gt=day_start,
    )

    if exclude_appointment_id is not None:
        queryset = queryset.exclude(pk=exclude_appointment_id)

    return list(queryset)



def _free_intervals(provider, date, now, exclude_appointment_id=None):
    """بازه‌های خالی = ساعت کاری منهای مرخصی منهای نوبت‌های فعال."""
    intervals = _base_intervals(provider, date)
    for appt in _active_appointments(provider, date, now, exclude_appointment_id):
        intervals = [
            piece
            for start, end in intervals
            for piece in subtract_interval(
                start,
                end,
                timezone.localtime(appt.start_at),
                timezone.localtime(appt.end_at),
            )
        ]
    return intervals