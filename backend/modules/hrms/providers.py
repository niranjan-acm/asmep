from kernel.contracts.workforce import Workforce, workforce
from modules.hrms import interfaces

_provider = Workforce(
    valid_project_links=interfaces.valid_project_links,
)


def register_provider() -> None:
    workforce.register(_provider)
