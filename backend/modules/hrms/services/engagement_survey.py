import json

from django.db import transaction

from modules.hrms import models as m
from modules.hrms.services.compliance_document import protect, reveal
from modules.hrms.services.engagement_event import eligible, target
from modules.hrms.services.engagement_master import audit, check, find, permit


def questions(ctx, row):
    return ctx.rows(m.EngagementSurveyQuestion).filter(survey=row).order_by("created_at", "pk")


def responses(ctx, row):
    return ctx.rows(m.EngagementSurveyResponse).filter(survey=row)


def validate_answer(question, value):
    check(isinstance(value, str) and 0 < len(value) <= 2000, "Answer every question.")
    if question.kind == "rating":
        check(value in ("1", "2", "3", "4", "5"))
    elif question.kind == "yes_no":
        check(value in ("Yes", "No"))
    elif question.kind == "single":
        check(value in question.options)
    elif question.kind == "multiple":
        choices = value.split("|")
        check(len(set(choices)) == len(choices) and set(choices) <= set(question.options))


def summary(ctx, row):
    check(row.status == "closed")
    entries = responses(ctx, row).exclude(answers="")
    if row.anonymous:
        policy = (
            ctx.rows(m.EngagementPolicy)
            .filter(active=True, effective__lte=ctx.day)
            .order_by("-effective", "-pk")
            .first()
        )
        check(entries.count() >= (policy.minimum if policy else 5), "Too few responses for anonymous results.")
    answers = [json.loads(reveal(entry.answers)) for entry in entries]
    result = []
    for q in questions(ctx, row):
        counts = {}
        for answer in answers:
            value = answer[str(q.pk)]
            for option in value.split("|") if q.kind == "multiple" else [value]:
                counts[option] = counts.get(option, 0) + 1
        result.append({"question": q.title, "counts": counts})
    audit(ctx.actor, row, "results")
    return {"results": result}


@transaction.atomic
def handle(*, ctx):
    d, op = ctx.data, ctx.op
    if op == "create":
        check(ctx.day <= d["start"] <= d["end"])
        ctx.save(
            m.EngagementSurvey(
                company=ctx.company, status="draft", **ctx.pick("title start end anonymous"), **target(ctx)
            )
        )
        return
    row = find(ctx.rows(m.EngagementSurvey), d["id"])
    if op == "question":
        check(row.status == "draft")
        options = []
        if d["question_type"] in ("single", "multiple"):
            options = [v.strip() for v in d.get("options", "").split(",")]
            check(
                2 <= len(options) <= 30
                and len(options) == len(set(options))
                and all(options)
                and all("|" not in v for v in options),
                "Provide distinct comma-separated options.",
            )
        check(not (row.anonymous and d["question_type"] == "text"), "Anonymous surveys use structured questions only.")
        ctx.save(
            m.EngagementSurveyQuestion(
                company=ctx.company, survey=row, title=d["question_title"], kind=d["question_type"], options=options
            )
        )
    elif op == "respond":
        permit(eligible(ctx, row))
        check(row.status == "published" and row.start <= ctx.day <= row.end)
        check(not responses(ctx, row).filter(employee=ctx.me).exists(), "Already submitted.")
        answers = d["answers"]
        check(isinstance(answers, dict) and len(answers) == questions(ctx, row).count())
        for question in questions(ctx, row):
            validate_answer(question, answers.get(str(question.pk)))
        if row.anonymous:
            ctx.save(m.EngagementSurveyResponse(company=ctx.company, survey=row, employee=ctx.me), private=True)
        ctx.save(
            m.EngagementSurveyResponse(
                company=ctx.company,
                survey=row,
                employee=None if row.anonymous else ctx.me,
                answers=protect(json.dumps(answers)),
            ),
            private=row.anonymous,
        )
    elif op == "results":
        return summary(ctx, row)
    else:
        if op == "publish":
            check(row.status == "draft" and questions(ctx, row).exists() and row.end >= ctx.day)
            row.status = "published"
        else:
            check(row.status == "published")
            row.status = "closed"
        ctx.save(row)
