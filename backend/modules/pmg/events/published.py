PROJECT_CREATED = "pmg.project.created.v1"


def project_created_payload(project) -> dict:
    return {"project_id": str(project.id), "code": project.code, "name": project.name}
