from django.apps import AppConfig

class EpicsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'plane.epics'
    
    def ready(self):
        # Import signals when app is ready
        import plane.epics.signals  # noqa: F401

