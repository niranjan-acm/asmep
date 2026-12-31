from .base import *  # noqa: F403
from .base import env

DEBUG = True
ONBOARDING_PREVIEW = env.bool("ONBOARDING_PREVIEW", default=False)

HRMS_ENCRYPT_SENSITIVE_DATA = env("HRMS_ENCRYPT_SENSITIVE_DATA", default="true").strip().lower() not in (
    "false",
    "0",
    "off",
)
