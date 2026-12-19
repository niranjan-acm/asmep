"""PUBLIC surface of the hrms module. Other modules may only import from here."""


def valid_project_links(company_id, branch_id, manager_id):
    from modules.hrms.models import Branch, Company, Employee

    if not Company.objects.filter(pk=company_id, is_active=True).exists():
        return False
    if branch_id and not Branch.objects.filter(pk=branch_id, company_id=company_id, is_active=True).exists():
        return False
    return (
        not manager_id
        or Employee.objects.filter(pk=manager_id, company_id=company_id, is_deleted=False)
        .exclude(status__in=["resigned", "terminated"])
        .exists()
    )
