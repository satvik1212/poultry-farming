"""
Apps configuration with signals
apps/alerts/apps.py
"""

from django.apps import AppConfig


class AlertsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.alerts'
    
    def ready(self):
        """Import signals when app is ready"""
        import apps.alerts.signals  # noqa
