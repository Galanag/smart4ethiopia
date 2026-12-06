from . import models
from . import wizard
from .data_loader import import_administrative_areas


def post_init_hook(env):
    """Load the bundled Ethiopian administrative boundary CSV at install time."""
    import_administrative_areas(env)
