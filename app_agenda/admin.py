from django.contrib import admin

from .models import Cita

# esta clase se utiliza para personalizar la vista de administración de citas en el panel de administración de Django, mostrando los campos relevantes y permitiendo filtrar y buscar citas por estado, tipo de servicio, nombre de mascota y nombre de usuario del cliente.
class CitaAdmin(admin.ModelAdmin):
    list_display = ("servicio", "mascota", "cliente", "fecha_hora", "estado")
    list_filter = ("estado", "servicio__tipo")
    search_fields = ("mascota__nombre", "cliente__username")
    list_editable = ("estado",)


admin.site.register(Cita, CitaAdmin)