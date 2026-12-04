from modules.disciplines.registry import DisciplineConfig, register

register(
    DisciplineConfig(
        key="structural",
        label="Structural",
        review_checklist=[
            "Design basis and loads documented",
            "Member sizing calculations checked",
            "Reinforcement details reviewed",
        ],
    )
)
