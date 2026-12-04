from modules.disciplines.registry import DisciplineConfig, register

register(
    DisciplineConfig(
        key="plumbing",
        label="Plumbing",
        review_checklist=[
            "Fixture unit count verified",
            "Pipe sizing calculated",
            "Drainage slopes and venting checked",
        ],
    )
)
