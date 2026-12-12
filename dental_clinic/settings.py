"""
Django settings for dental_clinic project.

AimSmile - Dental Clinic Management System
"""

from pathlib import Path
import os
import warnings

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env', override=False)

DEBUG = os.getenv('DEBUG', 'true').strip().lower() in {
    '1', 'true', 'yes', 'on',
}
VERCEL_DEPLOYMENT = os.getenv('VERCEL', '').strip().lower() in {
    '1', 'true', 'yes', 'on',
}
RENDER_DEPLOYMENT = any(
    os.getenv(name, '').strip().lower() in {'1', 'true', 'yes', 'on'}
    for name in ('RENDER',)
) or bool(
    os.getenv('RENDER_EXTERNAL_HOSTNAME', '').strip()
    or os.getenv('RENDER_EXTERNAL_URL', '').strip()
)
ALWAYSDATA_DEPLOYMENT = (
    os.getenv('ALWAYSDATA_DEPLOYMENT', '').strip().lower()
    in {'1', 'true', 'yes', 'on'}
)

SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured(
            'SECRET_KEY must be set when DEBUG is disabled.'
        )
    SECRET_KEY = (
        'django-insecure-&&nxld253nd+=u)z9(s5!uxjszbiq%i6!'
        'hh4sf**wx3-*!5&@-'
    )

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv('ALLOWED_HOSTS', '').split(',')
    if host.strip()
]
render_hostname = os.getenv('RENDER_EXTERNAL_HOSTNAME', '').strip()
if render_hostname and render_hostname not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(render_hostname)
vercel_hostnames = [
    os.getenv(name, '').strip()
    for name in ('VERCEL_URL', 'VERCEL_PROJECT_PRODUCTION_URL')
]
for hostname in vercel_hostnames:
    if hostname and hostname not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(hostname)
if VERCEL_DEPLOYMENT and '.vercel.app' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append('.vercel.app')
if not ALLOWED_HOSTS and DEBUG:
    ALLOWED_HOSTS = ['*']
elif not ALLOWED_HOSTS:
    raise ImproperlyConfigured(
        'Set ALLOWED_HOSTS when DEBUG is disabled.'
    )

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]
if render_hostname:
    render_origin = f'https://{render_hostname}'
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)
for hostname in vercel_hostnames:
    if hostname:
        vercel_origin = f'https://{hostname}'
        if vercel_origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(vercel_origin)
if VERCEL_DEPLOYMENT and 'https://*.vercel.app' not in CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS.append('https://*.vercel.app')

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'
X_FRAME_OPTIONS = 'DENY'


INSTALLED_APPS = [
    # NOTE: default Django admin is intentionally NOT installed — this project
    # ships its own custom management panel (see the `manage_panel` app).
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    # Local apps
    'accounts',
    'clinic',
    'pages',
    'aiassistant',
    'manage_panel',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'dental_clinic.middleware.SecurityHeadersMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'dental_clinic.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'accounts.context_processors.theme_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'dental_clinic.wsgi.application'


DB_ENGINE = os.getenv('DB_ENGINE', 'mysql').strip().lower()
db_ssl_value = os.getenv('DB_SSL', '').strip().lower()
db_ssl_enabled = db_ssl_value in {'1', 'true', 'yes', 'on'}
allow_insecure_db_connection = (
    os.getenv('ALLOW_INSECURE_DB_CONNECTION', '').strip().lower()
    in {'1', 'true', 'yes', 'on'}
)
if VERCEL_DEPLOYMENT or RENDER_DEPLOYMENT or ALWAYSDATA_DEPLOYMENT:
    if RENDER_DEPLOYMENT:
        deployment_platform = 'Render'
    elif ALWAYSDATA_DEPLOYMENT:
        deployment_platform = 'Alwaysdata'
    else:
        deployment_platform = 'Vercel'
    if DB_ENGINE != 'mysql':
        raise ImproperlyConfigured(
            f"DB_ENGINE must be 'mysql' on {deployment_platform}; "
            'SQLite is not persistent.'
        )
    required_database_settings = (
        'DB_NAME',
        'DB_USER',
        'DB_PASSWORD',
        'DB_HOST',
        'DB_PORT',
    )
    missing_database_settings = [
        name for name in required_database_settings if not os.getenv(name)
    ]
    if missing_database_settings:
        raise ImproperlyConfigured(
            f'Set these {deployment_platform} database environment variables: '
            + ', '.join(missing_database_settings)
        )
    render_demo_insecure_allowed = (
        RENDER_DEPLOYMENT
        and db_ssl_value in {'0', 'false', 'no', 'off'}
        and allow_insecure_db_connection
    )
    if not db_ssl_enabled and not render_demo_insecure_allowed:
        ssl_error = (
            f'DB_SSL must be enabled for the {deployment_platform} '
            'database connection.'
        )
        if RENDER_DEPLOYMENT:
            ssl_error += (
                ' For demo-only Render deployments, explicitly set '
                'DB_SSL=false and ALLOW_INSECURE_DB_CONNECTION=true.'
            )
        raise ImproperlyConfigured(
            ssl_error
        )
    if RENDER_DEPLOYMENT and not db_ssl_enabled:
        warnings.warn(
            'Insecure MySQL transport is enabled on Render. Use only with '
            'fake demo data; database credentials and data are unencrypted.',
            RuntimeWarning,
        )

if DB_ENGINE == 'sqlite':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
elif DB_ENGINE == 'mysql':
    import pymysql

    pymysql.install_as_MySQLdb()
    mysql_options = {
        'charset': 'utf8mb4',
        'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
    }
    if db_ssl_enabled:
        db_ssl_ca = Path(os.getenv(
            'DB_SSL_CA',
            '/etc/ssl/certs/ca-certificates.crt',
        ))
        if not db_ssl_ca.is_file():
            raise ImproperlyConfigured(
                f'DB_SSL_CA does not exist: {db_ssl_ca}'
            )
        mysql_options['ssl'] = {
            'ca': str(db_ssl_ca),
            'check_hostname': True,
        }
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': os.getenv('DB_NAME', 'aimsmile'),
            'USER': os.getenv('DB_USER', 'root'),
            'PASSWORD': os.getenv('DB_PASSWORD', ''),
            'HOST': os.getenv('DB_HOST', '127.0.0.1'),
            'PORT': os.getenv('DB_PORT', '3306'),
            'OPTIONS': mysql_options,
        }
    }
else:
    raise ImproperlyConfigured(
        "DB_ENGINE must be either 'mysql' or 'sqlite'."
    )


AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
     'OPTIONS': {'min_length': 6}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
]


LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Manila'
USE_I18N = True
USE_TZ = True


# Static files
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

media_bucket = os.getenv('AWS_STORAGE_BUCKET_NAME', '').strip()
media_region = (
    os.getenv('AWS_S3_REGION_NAME')
    or os.getenv('AWS_REGION')
    or ''
).strip()
if VERCEL_DEPLOYMENT and not media_bucket:
    raise ImproperlyConfigured(
        'AWS_STORAGE_BUCKET_NAME must be set on Vercel so uploaded files '
        'are stored persistently.'
    )
if VERCEL_DEPLOYMENT and not media_region:
    raise ImproperlyConfigured(
        'AWS_S3_REGION_NAME must be set on Vercel for persistent media storage.'
    )
if VERCEL_DEPLOYMENT and not (
    os.getenv('AWS_ACCESS_KEY_ID') and os.getenv('AWS_SECRET_ACCESS_KEY')
):
    raise ImproperlyConfigured(
        'AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY must be set on Vercel '
        'to access persistent media storage.'
    )

default_storage = {
    'BACKEND': 'django.core.files.storage.FileSystemStorage',
}
if media_bucket:
    s3_options = {
        'bucket_name': media_bucket,
        'region_name': media_region or None,
        'default_acl': None,
        'file_overwrite': False,
    }
    s3_endpoint_url = os.getenv('AWS_S3_ENDPOINT_URL', '').strip()
    if s3_endpoint_url:
        s3_options['endpoint_url'] = s3_endpoint_url
    default_storage = {
        'BACKEND': 'storages.backends.s3.S3Storage',
        'OPTIONS': s3_options,
    }

STORAGES = {
    'default': default_storage,
    'staticfiles': {
        'BACKEND': (
            'whitenoise.storage.CompressedManifestStaticFilesStorage'
            if not DEBUG
            else 'django.contrib.staticfiles.storage.StaticFilesStorage'
        ),
    },
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom user
AUTH_USER_MODEL = 'accounts.User'

# Auth redirects
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:redirect_dashboard'
LOGOUT_REDIRECT_URL = 'pages:home'

MESSAGE_STORAGE = 'django.contrib.messages.storage.session.SessionStorage'

# Currency used across the app
CLINIC_CURRENCY = '₱'


def env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


# Email is console-only by default. Configure SMTP before enabling recovery in
# a deployed environment.
EMAIL_BACKEND = os.getenv(
    'EMAIL_BACKEND',
    'django.core.mail.backends.console.EmailBackend',
)
EMAIL_HOST = os.getenv('EMAIL_HOST', '')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = env_bool('EMAIL_USE_TLS', True)
EMAIL_USE_SSL = env_bool('EMAIL_USE_SSL', False)
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'webmaster@localhost')
site_url = (
    os.getenv('SITE_URL')
    or os.getenv('VERCEL_PROJECT_PRODUCTION_URL')
    or os.getenv('VERCEL_URL')
    or os.getenv('RENDER_EXTERNAL_URL')
    or 'http://127.0.0.1:8000'
)
if '://' not in site_url:
    site_url = f'https://{site_url}'
SITE_URL = site_url.rstrip('/')

# Provider integrations stay off until their credentials are explicitly set.
RECAPTCHA_ENABLED = env_bool('RECAPTCHA_ENABLED')
RECAPTCHA_SITE_KEY = os.getenv('RECAPTCHA_SITE_KEY', '')
RECAPTCHA_SECRET_KEY = os.getenv('RECAPTCHA_SECRET_KEY', '')

TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID', '')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN', '')
TWILIO_FROM_NUMBER = os.getenv('TWILIO_FROM_NUMBER', '')
SMS_LOGIN_ENABLED = env_bool(
    'SMS_LOGIN_ENABLED',
    bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER),
)
SEMAPHORE_API_KEY = os.getenv('SEMAPHORE_API_KEY', '')
SEMAPHORE_SENDER_NAME = os.getenv('SEMAPHORE_SENDER_NAME', '')
APPOINTMENT_SMS_NOTIFICATIONS = env_bool(
    'APPOINTMENT_SMS_NOTIFICATIONS',
    bool(SEMAPHORE_API_KEY),
)
APPOINTMENT_EMAIL_NOTIFICATIONS = env_bool('APPOINTMENT_EMAIL_NOTIFICATIONS')

GOOGLE_CALENDAR_CLIENT_ID = os.getenv('GOOGLE_CALENDAR_CLIENT_ID', '')
GOOGLE_CALENDAR_CLIENT_SECRET = os.getenv('GOOGLE_CALENDAR_CLIENT_SECRET', '')
GOOGLE_CALENDAR_REDIRECT_URI = os.getenv(
    'GOOGLE_CALENDAR_REDIRECT_URI',
    f'{SITE_URL}/app/google-calendar/callback/',
)
GOOGLE_CALENDAR_TOKEN_ENCRYPTION_KEY = os.getenv(
    'GOOGLE_CALENDAR_TOKEN_ENCRYPTION_KEY',
    '',
)

FACE_RECOGNITION_ENABLED = env_bool('FACE_RECOGNITION_ENABLED')
AWS_REGION = os.getenv('AWS_REGION', '')
AWS_REKOGNITION_COLLECTION_ID = os.getenv(
    'AWS_REKOGNITION_COLLECTION_ID',
    'aimsmile-patient-signups',
)
IDENTITY_TESSERACT_CMD = os.getenv('IDENTITY_TESSERACT_CMD', '')
IDENTITY_VERIFICATION_ENCRYPTION_KEY = os.getenv(
    'IDENTITY_VERIFICATION_ENCRYPTION_KEY',
    '',
)
IDENTITY_MODEL_DIR = Path(os.getenv(
    'IDENTITY_MODEL_DIR',
    str(BASE_DIR / 'models' / 'identity'),
))
IDENTITY_FACE_MATCH_THRESHOLD = float(
    os.getenv('IDENTITY_FACE_MATCH_THRESHOLD', '0.363')
)

XENDIT_ENABLED = env_bool('XENDIT_ENABLED')
XENDIT_API_KEY = os.getenv('XENDIT_API_KEY', '')
XENDIT_CALLBACK_TOKEN = os.getenv('XENDIT_CALLBACK_TOKEN', '')

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'django.request': {
            'handlers': ['console'],
            'level': 'ERROR',
            'propagate': False,
        },
    },
}

