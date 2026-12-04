from rest_framework.test import APIClient

from modules.disciplines.registry import all_disciplines


def test_five_disciplines_registered():
    assert {d.key for d in all_disciplines()} == {
        "architecture",
        "electrical",
        "structural",
        "mechanical",
        "plumbing",
    }


def test_list_api(db, user):
    client = APIClient()
    client.force_authenticate(user)
    assert len(client.get("/api/v1/disciplines/").json()) == 5
