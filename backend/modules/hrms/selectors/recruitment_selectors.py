from modules.hrms.models import Applicant, JobPosting


def jobs(params):
    qs = JobPosting.objects.all()
    if params.get("status"):
        qs = qs.filter(status=params["status"])
    return qs


def applicants(params):
    qs = Applicant.objects.select_related("job")
    for field in ("job", "status"):
        if params.get(field):
            qs = qs.filter(**{f"{field}_id" if field == "job" else field: params[field]})
    return qs
