from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent


SECRET_KEY = 'django-insecure-6_j3q26s96+%@s_uqhitfn@8d8u)ekdgd2gb)0)+do=_erddek'

DEBUG = True

ALLOWED_HOSTS = [
    'xn--80aiajlwq.xn--p1ai',   
    'знайпдд.рф',                
    'www.xn--80aiajlwq.xn--p1ai',
    'www.знайпдд.рф',
    'localhost',
    '127.0.0.1',
]


# Приложения

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'app',
    'rest_framework',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'app.security.limits.RequestLimits',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'pdd_site.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'pdd_site.wsgi.application'


# База данных

POSTGRES_DATABASE = {
    'ENGINE': 'django.db.backends.postgresql',
    'HOST': os.environ.get('POSTGRES_HOST', '127.0.0.1'),
    'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    'NAME': os.environ.get('POSTGRES_DB', 'znaipdd'),
    'USER': os.environ.get('POSTGRES_USER', 'znaipdd'),
    'PASSWORD': os.environ.get('POSTGRES_PASSWORD', ''),
}
if os.environ.get('POSTGRES_HOST'):
    DATABASES = {'default': POSTGRES_DATABASE}
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': os.environ.get('DJANGO_DB_PATH', BASE_DIR / 'db.local.sqlite3'),
            'OPTIONS': {'transaction_mode': 'IMMEDIATE'},
        }
    }

# Проверка паролей

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Язык и время

LANGUAGE_CODE = 'ru-ru'

TIME_ZONE = 'Europe/Moscow'
CLASSROOM_REVIEW_HOURS = int(os.environ.get('CLASSROOM_REVIEW_HOURS', '24'))

USE_I18N = True

USE_TZ = True


# Статика


MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

STATIC_URL = '/static/'

STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/login/'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['app.security.authentication.BrowserSessionAuthentication'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_PARSER_CLASSES': ['rest_framework.parsers.JSONParser'],
    'EXCEPTION_HANDLER': 'app.security.authentication.browser_exception_handler',
}

# Лимиты запросов
PLATFORM_LIMITS = {key: int(os.getenv('RATE_' + key.upper(), value)) for key, value in {
    'login_ip': 180, 'login_pair': 10, 'registration': 150, 'pdf': 12, 'export': 3,
    'writes_user': 120, 'writes_guest': 1200, 'qr_misses': 18,
}.items()}
PLATFORM_DETAIL_DAYS = int(os.getenv('PLATFORM_DETAIL_DAYS', '365'))
if PLATFORM_DETAIL_DAYS < 1 or min(PLATFORM_LIMITS.values()) < 1:
    raise ValueError('Срок хранения и лимиты должны быть положительными.')
