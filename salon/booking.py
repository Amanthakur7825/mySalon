"""Studio scheduling rules and slot availability helpers."""
from datetime import date, datetime, time, timedelta
from typing import Iterable

from .models import Appointment, Service, Stylist

# Opening hours per Python weekday (0=Monday .. 6=Sunday)
STUDIO_HOURS: dict[int, tuple[time, time] | None] = {
    0: (time(10, 0), time(22, 0)),
    1: (time(10, 0), time(22, 0)),
    2: (time(10, 0), time(22, 0)),
    3: (time(10, 0), time(22, 0)),
    4: (time(10, 0), time(22, 0)),
    5: (time(10, 0), time(22, 0)),
    6: (time(10, 0), time(22, 0)),
}

SLOT_STEP_MINUTES = 30


def get_studio_hours(target_date: date) -> tuple[time, time] | None:
    """Return (open_time, close_time) for target_date, or None when closed."""
    return STUDIO_HOURS.get(target_date.weekday())


def is_slot_available(
    target_date: date,
    target_time: time,
    service: Service,
    stylist: Stylist | None = None,
) -> bool:
    """Return True if a booking can fit within studio hours and without stylist conflict."""
    hours = get_studio_hours(target_date)
    if hours is None:
        return False

    open_time, close_time = hours
    candidate_start = datetime.combine(target_date, target_time)
    candidate_end = candidate_start + timedelta(minutes=service.duration_minutes)

    if target_time < open_time or candidate_end > datetime.combine(target_date, close_time):
        return False

    if target_date == date.today() and candidate_start <= datetime.now():
        return False

    day_appointments = Appointment.objects.filter(
        appointment_date=target_date,
    ).exclude(status=Appointment.Status.CANCELLED).select_related('service')

    if stylist is not None:
        stylist_appts = day_appointments.filter(stylist=stylist)
        return not any(appt.overlaps_with(target_time, service.duration_minutes) for appt in stylist_appts)

    # No preferred stylist: available if at least one active stylist is free
    active_stylists = list(Stylist.objects.filter(is_active=True))
    if not active_stylists:
        return True

    for candidate_stylist in active_stylists:
        stylist_appts = [a for a in day_appointments if a.stylist_id == candidate_stylist.id]
        if not any(appt.overlaps_with(target_time, service.duration_minutes) for appt in stylist_appts):
            return True
    return False


def get_day_slots(
    target_date: date,
    service: Service,
    stylist: Stylist | None = None,
) -> list[dict]:
    """Build all candidate time slots for target_date with availability flags."""
    hours = get_studio_hours(target_date)
    if hours is None:
        return []

    open_time, close_time = hours
    cursor = datetime.combine(target_date, open_time)
    close_dt = datetime.combine(target_date, close_time)
    slots: list[dict] = []

    while cursor + timedelta(minutes=service.duration_minutes) <= close_dt:
        slot_time = cursor.time()
        available = is_slot_available(target_date, slot_time, service, stylist)
        slots.append({
            'value': slot_time.strftime('%H:%M'),
            'label': cursor.strftime('%I:%M %p').lstrip('0'),
            'available': available,
        })
        cursor += timedelta(minutes=SLOT_STEP_MINUTES)

    return slots
