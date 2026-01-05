"""
Huey configuration for async task processing.
"""
from huey import PriorityRedisHuey
from django.conf import settings

# Create Huey instance with Redis connection parameters
huey = PriorityRedisHuey(
    name=settings.HUEY['name'],
    host=settings.HUEY['connection']['host'],
    port=settings.HUEY['connection']['port'],
    db=settings.HUEY['connection']['db']
)
