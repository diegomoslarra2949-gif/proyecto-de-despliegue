from django.apps import AppConfig

#utilizando la clase AppConfig para configurar la aplicación de agenda de citas, estableciendo el nombre de la aplicación y el nombre legible para el panel de administración de Django.
class AppAgendaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'app_agenda'
    verbose_name = 'Agenda de Citas'
