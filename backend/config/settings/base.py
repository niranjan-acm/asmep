from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR.parent / ".env")

SECRET_KEY = env("SECRET_KEY", default="dev-insecure-change-me")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["*"] if DEBUG else [])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "corsheaders",
    # kernel (shared, no business logic)
    "kernel.tenancy",
    "kernel.accounts",
    "kernel.audit",
    "kernel.events",
    # business modules
    "modules.pmg",
    "modules.disciplines",
    "modules.hrms",
    "modules.procurement",
    # <new-module-apps>
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

DATABASES = {"default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"  # swap for S3 storage (django-storages) in production

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

SIMPLE_JWT = {"CHECK_REVOKE_TOKEN": True}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "kernel.rbac.sessions.RoleAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "kernel.common.pagination.StandardPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "kernel.common.api.exception_handler",
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Company Platform API",
    "DESCRIPTION": (
        "Start with **Authentication** and sign in. Paste the access token into **Authorize**. "
        "Open **HRMS access** to check your profile, manage logins and roles, or delegate permissions."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "ProjectStatusEnum": [
            ("planned", "Planned"),
            ("active", "Active"),
            ("on_hold", "On hold"),
            ("completed", "Completed"),
        ],
        "ApplicationStatusEnum": [
            ("applied", "Applied"),
            ("screening", "Screening"),
            ("shortlisted", "Shortlisted"),
            ("hold", "On hold"),
            ("selected", "Selected"),
            ("withdrawn", "Withdrawn"),
            ("interview", "Interview"),
            ("offered", "Offered"),
            ("onboarding", "Pre-Onboarding"),
            ("hired", "Hired"),
            ("rejected", "Rejected"),
        ],
        "InterviewModeEnum": ["online", "offline", "telephone"],
        "InterviewDeliveryStatusEnum": ["sent", "failed", "retry"],
        "EmployeeImportModeEnum": [
            ("create", "Create only"),
            ("update", "Update only"),
            ("upsert", "Create and update"),
            ("validate", "Validate only"),
        ],
        "EmployeeImportBatchStatusEnum": [
            ("uploaded", "Uploaded"),
            ("validating", "Validating"),
            ("ready", "Ready"),
            ("invalid", "Validation failed"),
            ("processing", "Processing"),
            ("completed", "Completed"),
            ("failed", "Failed"),
            ("cancelled", "Cancelled"),
        ],
        "EmployeeImportRowStatusEnum": [
            ("pending", "Pending"),
            ("valid", "Valid"),
            ("warning", "Warning"),
            ("invalid", "Invalid"),
            ("imported", "Imported"),
            ("skipped", "Skipped"),
            ("failed", "Failed"),
        ],
        "AttendanceStatusEnum": [
            ("present", "Present"),
            ("half_day", "Half day"),
            ("absent", "Absent"),
            ("incomplete", "Incomplete (missing punch)"),
            ("on_leave", "On leave"),
        ],
        "AttendanceCorrectionStatusEnum": [
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
    },
}

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:5173"])

REDIS_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_TASK_ACKS_LATE = True
CELERY_BEAT_SCHEDULE = {
    "dispatch-outbox": {"task": "kernel.events.tasks.dispatch_outbox", "schedule": 5.0},
}
PASSWORD_RESET_TIMEOUT = 900

ROLE_SCOPE_VALIDATOR = "config.role_scopes.valid_scope"

ROLE_SCOPE_LABELS = "config.role_scopes.scope_labels"
ACCOUNT_EMPLOYEE_CODE = "config.role_scopes.employee_code"
ACCOUNT_EMPLOYEE_LINK = "config.role_scopes.link_account"
ACCOUNT_EMPLOYEE_OPTIONS = "config.role_scopes.account_employees"

HRMS_ENCRYPT_SENSITIVE_DATA = True

# Invitation links must use a configured public origin, never the request Host.
ONBOARDING_ORIGIN = env("ONBOARDING_ORIGIN", default="")
ONBOARDING_PREVIEW = False
ONBOARDING_EMAIL_ENABLED = env.bool("ONBOARDING_EMAIL_ENABLED", default=False)
ONBOARDING_SMTP_HOST = env("ONBOARDING_SMTP_HOST", default="")
ONBOARDING_SMTP_PORT = env.int("ONBOARDING_SMTP_PORT", default=587)
ONBOARDING_SMTP_USER = env("ONBOARDING_SMTP_USER", default="")
ONBOARDING_SMTP_PASSWORD = env("ONBOARDING_SMTP_PASSWORD", default="")
ONBOARDING_FROM_EMAIL = env("ONBOARDING_FROM_EMAIL", default="")
