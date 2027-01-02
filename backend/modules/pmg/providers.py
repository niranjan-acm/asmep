from kernel.contracts.projects import Projects, projects
from modules.pmg import interfaces

_provider = Projects(
    project_matches=interfaces.project_matches,
    employee_project_options=interfaces.employee_project_options,
)


def register_provider() -> None:
    projects.register(_provider)
