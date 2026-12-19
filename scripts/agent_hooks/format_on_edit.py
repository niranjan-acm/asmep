"""Retired automatic entry point. No file may be formatted implicitly."""


def format_file(*args, **kwargs):
    raise PermissionError("Automatic formatting disabled by owner policy.")
