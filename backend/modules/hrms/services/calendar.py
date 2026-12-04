from datetime import date, timedelta

from modules.hrms.models import Company, Holiday


def daterange(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def holiday_dates(company: Company, start: date, end: date) -> set[date]:
    return set(
        Holiday.objects.filter(company=company, date__range=(start, end), is_optional=False).values_list(
            "date", flat=True
        )
    )


def working_days(company: Company, start: date, end: date) -> list[date]:
    """Days between start and end that are neither weekly-offs nor holidays."""
    off = set(company.weekly_off_days)
    holidays = holiday_dates(company, start, end)
    return [d for d in daterange(start, end) if d.weekday() not in off and d not in holidays]
