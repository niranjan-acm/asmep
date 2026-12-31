from .local import *  # noqa: F403

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # fast tests only
MEDIA_ROOT = "/tmp/platform-test-media"
ONBOARDING_ORIGIN = "http://localhost:5173"
ONBOARDING_EMAIL_ENABLED = False
ONBOARDING_PREVIEW = True
