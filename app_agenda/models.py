from django.conf import settings
from django.db import models

from app_catalogo.models import Servicio
from app_usuarios.models import Mascota

#esta clase la utlizo para crear la tabla de citas en la base de datos, donde se guardan las citas solicitadas por los clientes para sus mascotas, con el servicio que desean, la fecha y hora de la cita, el estado de la cita y observaciones adicionales.
class Cita(models.Model):
    ESTADOS = [
        ("SOLICITADA", "Solicitada"),
        ("CONFIRMADA", "Confirmada"),
        ("REALIZADA", "Realizada"),
        ("CANCELADA", "Cancelada"),
    ]
    

    cliente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="citas")
    mascota = models.ForeignKey(Mascota, on_delete=models.CASCADE)
    servicio = models.ForeignKey(Servicio, on_delete=models.PROTECT)
    fecha_hora = models.DateTimeField(verbose_name="Fecha y hora")
    estado = models.CharField(max_length=10, choices=ESTADOS, default="SOLICITADA")
    observaciones = models.CharField(max_length=200, blank=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    pedido = models.ForeignKey(
        "app_pedidos.Pedido", null=True, blank=True, on_delete=models.SET_NULL, related_name="citas"
    )

    class Meta:
        ordering = ["fecha_hora"]

    def __str__(self):
        return f"{self.servicio.nombre} - {self.mascota.nombre} - {self.fecha_hora:%d/%m/%Y %H:%M}"