import os

import dj_database_url

from .development import *  # noqa: F403

DATABASES = {"default": dj_database_url.parse(os.environ["TEST_DATABASE_URL"])}
