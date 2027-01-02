from django.db.models import Q

from modules.hrms import models as m
from modules.hrms.services.compliance_committee import members


def assigned(ctx):
    return (
        ctx.rows(m.CaseAssignment)
        .filter(
            active=True,
            member__in=members(ctx).filter(employee=ctx.me),
        )
        .exclude(Q(case__employee=ctx.me) | Q(case__respondent=ctx.me))
    )


def cases(ctx):
    return ctx.rows(m.ConfidentialCase).filter(Q(employee=ctx.me) | Q(pk__in=assigned(ctx).values("case_id")))
