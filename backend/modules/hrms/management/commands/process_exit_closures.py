from uuid import UUID

from django.core.management.base import BaseCommand, CommandError

from kernel.common.exceptions import DomainError, PermissionDeniedError
from kernel.tenancy.context import tenant_context
from modules.hrms.models import ExitAccessClosure
from modules.hrms.services.attendance_policy import today
from modules.hrms.services.exit_access import run_due


class Command(BaseCommand):
    help = "Preview due exit closures or execute with the currently authorized scheduling assignment."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", required=True, type=UUID)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        blocked = 0
        with tenant_context(options["tenant"]):
            rows = list(ExitAccessClosure.objects.filter(status="scheduled").select_related("company"))
            for row in rows:
                if row.due > today(row.company):
                    continue
                self.stdout.write(f"Due closure {row.pk}")
                if options["apply"]:
                    try:
                        run_due(key=row.pk)
                    except (DomainError, PermissionDeniedError) as exc:
                        blocked += 1
                        self.stderr.write(f"Blocked closure {row.pk} due {row.due}: {exc}")
        if blocked:
            raise CommandError(f"{blocked} closures need manual review.")
