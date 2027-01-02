from collections import Counter
from datetime import timedelta

from modules.hrms import models as m
from modules.hrms.selectors.engagement_reports import actual, permitted
from modules.hrms.services.engagement_budget import exposure
from modules.hrms.services.engagement_calculation import total
from modules.hrms.services.engagement_event import eligible


def celebrations(ctx):
    rows = []
    for pref in ctx.rows(m.EngagementPrivacyPreference).filter(employee__in=ctx.staff).select_related("employee"):
        person = pref.employee
        for kind, allowed, day in (
            ("Birthday", pref.birthday, person.date_of_birth),
            ("Work anniversary", pref.anniversary, person.date_of_joining),
        ):
            if not allowed or not day:
                continue
            for year in (ctx.day.year, ctx.day.year + 1):
                try:
                    when = day.replace(year=year)
                except ValueError:
                    continue
                if ctx.day <= when < ctx.day + timedelta(days=366) and year > day.year:
                    rows.append(
                        dict(
                            id=str(pref.pk) + kind,
                            title=str(person),
                            kind=kind,
                            date=when,
                            service_years=year - day.year if pref.anniversary and kind != "Birthday" else "",
                        )
                    )
                    break
    return sorted(rows, key=lambda r: r["date"])


def balances(ctx):
    for line in ctx.rows(m.EngagementBudgetLine).filter(budget__status__in=["active", "closed"]):
        spent = actual(ctx, line)
        yield dict(
            id=str(line.pk),
            title=line.title,
            budget=line.budget.code,
            version=line.budget.version,
            amount=str(line.amount),
            actual=str(spent),
            balance=str(line.amount - spent),
            available=str(line.amount - exposure(ctx, line)),
        )


def dashboard(ctx):
    cards = {}
    charts = []
    if ctx.manager and permitted(ctx, 18):
        budgets = ctx.rows(m.EngagementBudget).filter(status="active")
        roots = budgets.values("root")
        bills = ctx.rows(m.EngagementExpense).filter(event__line__budget__root__in=roots)
        planned = sum(total(b) for b in budgets)
        approved = bills.filter(status__in=["approved", "paid"])
        spent = sum(b.approved for b in approved)
        cards.update(
            budget=str(planned),
            actual=str(spent),
            balance=str(planned - spent),
            pending_expenses=bills.filter(status="submitted").count(),
        )
        monthly = Counter()
        costs = Counter()
        category = Counter()
        for item in ctx.rows(m.EngagementBudgetPhasing).filter(line__budget__in=budgets):
            monthly[item.month.strftime("%Y-%m")] += item.amount
        for bill in approved:
            costs[bill.incurred.strftime("%Y-%m")] += bill.approved
            category[bill.category.title] += bill.approved
        charts.extend([("Monthly allocation", monthly), ("Monthly expenses", costs), ("Expense categories", category)])
        cards["utilization_percent"] = round(float(spent / planned) * 100, 1) if planned else 0
    if ctx.manager and permitted(ctx, 14):
        people = ctx.rows(m.EngagementEventParticipant).filter(status="registered")
        present = people.filter(attendance="present")
        cards.update(
            registrations=people.count(),
            attended=present.count(),
            participation_percent=round(100 * present.count() / people.count(), 1) if people else 0,
        )
        charts.extend(
            [
                ("Event attendance", Counter(p.event.title for p in present)),
                ("Department participation", Counter(str(p.employee.department) for p in present)),
            ]
        )
        if permitted(ctx, 15):
            charts.append(("Feedback rating", Counter(str(p.score) for p in present if p.score)))
    if ctx.manager and permitted(ctx, 8):
        cards["pending_budgets"] = ctx.rows(m.EngagementBudget).filter(status__in=["submitted", "reviewed"]).count()
    if ctx.manager and permitted(ctx, 24):
        cards["pending_suggestions"] = ctx.rows(m.EngagementSuggestion).filter(status="submitted").count()
    if ctx.manager and permitted(ctx, 10):
        events = ctx.rows(m.EngagementEvent)
        cards["completed_events"] = events.filter(status="closed").count()
        cards["published_events"] = events.filter(status="published").count()
    if ctx.me:
        from modules.hrms.access import engagement_rights
        from modules.hrms.services.engagement_master import CODES

        for key, index, model, filters in [
            ("my_registrations", 13, m.EngagementEventParticipant, dict(employee=ctx.me, status="registered")),
            ("my_rewards", 21, m.EngagementRecognition, dict(employee=ctx.me, status="approved")),
            ("my_appreciations", 22, m.EngagementAppreciation, dict(employee=ctx.me, status="approved")),
            ("my_suggestions", 24, m.EngagementSuggestion, dict(employee=ctx.me)),
        ]:
            if "view" in engagement_rights(actor=ctx.actor, menu=CODES[index])[0]:
                cards[key] = ctx.rows(model).filter(**filters).count()
        for index, model, label in [
            (10, m.EngagementEvent, "upcoming_events"),
            (19, m.EngagementAnnouncement, "announcements"),
            (23, m.EngagementSurvey, "active_surveys"),
        ]:
            if "view" in engagement_rights(actor=ctx.actor, menu=CODES[index])[0]:
                items = ctx.rows(model).filter(status="published")
                items = (
                    items.filter(start__date__gte=ctx.day)
                    if index == 10
                    else items.filter(start__lte=ctx.day, end__gte=ctx.day)
                )
                cards[label] = sum(eligible(ctx, row) for row in items)
        if "view" in engagement_rights(actor=ctx.actor, menu=CODES[20])[0]:
            cards["birthdays_next_30_days"] = sum(
                r["kind"] == "Birthday" and r["date"] < ctx.day + timedelta(days=30) for r in celebrations(ctx)
            )
    return cards, [
        dict(id=str(i) + key, title=key, chart=name, count=float(value))
        for i, (name, counts) in enumerate(charts)
        for key, value in sorted(counts.items())
    ]
