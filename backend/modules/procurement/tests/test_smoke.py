from django.apps import apps


def test_app_registered():
    assert apps.get_app_config("procurement").name == "modules.procurement"
