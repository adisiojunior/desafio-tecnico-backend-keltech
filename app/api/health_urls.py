"""
Health check URLs.
"""
from django.urls import path
from app.api import views

urlpatterns = [
    path('', views.health_check, name='health'),
]
