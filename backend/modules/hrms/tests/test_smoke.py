from django.apps import apps


def test_app_registered():
    assert apps.get_app_config("hrms").name == "modules.hrms"
