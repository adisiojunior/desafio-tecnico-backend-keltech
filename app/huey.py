"""
Huey instance for this app.
Import tasks here so they are registered.
"""
from portscope.huey_config import huey
from app.tasks import reversibility_tasks  # noqa

__all__ = ['huey']
