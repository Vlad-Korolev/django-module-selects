# django_modules/selects/apps.py
"""Конфигурация расширения select."""

from django.apps import AppConfig


class SelectsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "django_modules.selects"
    label = "selects"
    verbose_name = "Селекты"
