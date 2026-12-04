from modules.disciplines.registry import DisciplineConfig, register

register(
    DisciplineConfig(
        key="electrical",
        label="Electrical",
        review_checklist=[
            "Load calculation attached",
            "Single-line diagram reviewed",
            "Earthing and protection verified",
        ],
    )
)
