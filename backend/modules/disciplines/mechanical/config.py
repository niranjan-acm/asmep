from modules.disciplines.registry import DisciplineConfig, register

register(
    DisciplineConfig(
        key="mechanical",
        label="Mechanical",
        review_checklist=[
            "HVAC load calculation attached",
            "Equipment schedule complete",
            "Duct and pipe routing coordinated",
        ],
    )
)
