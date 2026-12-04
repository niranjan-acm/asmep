from modules.disciplines.registry import DisciplineConfig, register

register(
    DisciplineConfig(
        key="architecture",
        label="Architecture",
        review_checklist=[
            "Floor plans match approved brief",
            "Code and zoning compliance checked",
            "Material schedule complete",
        ],
    )
)
