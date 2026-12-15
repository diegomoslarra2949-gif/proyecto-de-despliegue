
# Importamos las herramientas que necesitamos para trabajar con fechas y horas.
from datetime import datetime, timedelta

# Importamos funciones de Django para mostrar mensajes y controlar el acceso.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

# Importamos los modelos de servicios y mascotas.
from app_catalogo.models import Servicio
from app_usuarios.models import Mascota

# Importamos el modelo donde se guardan las citas.
from .models import Cita


# Definimos los horarios de atención del negocio.
HORA_APERTURA = 8
HORA_CIERRE = 17
DIA_CERRADO = 6
SABADO = 5
HORA_CIERRE_SABADO = 12

# Cantidad máxima de días con los que se puede reservar una cita.
DIAS_MAXIMOS = 60


def validar_cita(servicio, mascota, fecha_texto, hora_texto, minuto_texto, periodo):
    # Creamos una lista para guardar los posibles errores.
    errores = []

    if mascota is None:
        errores.append("Seleccione una de sus mascotas.")

    try:
        fecha = datetime.strptime(fecha_texto, "%Y-%m-%d").date()

        # Obtenemos la hora y los minutos seleccionados.
        hora = int(hora_texto)
        minuto = int(minuto_texto)

        # Comprobamos que la hora esté entre 1 y 12.
        if hora not in range(1, 13):
            raise ValueError

        if minuto not in (0, 30):
            raise ValueError

        # Verificamos que el periodo sea AM o PM.
        if periodo not in ("AM", "PM"):
            raise ValueError

        # Convertimos la hora de formato AM/PM a formato de 24 horas.
        if periodo == "AM":
            hora_24 = 0 if hora == 12 else hora
        else:
            hora_24 = 12 if hora == 12 else hora + 12

        hora_final = datetime.strptime(
            f"{hora_24:02d}:{minuto:02d}",
            "%H:%M"
        ).time()

        # Unimos la fecha y la hora seleccionadas.
        naive = datetime.combine(fecha, hora_final)

    except (TypeError, ValueError):
        # Si los datos no son correctos, mostramos un mensaje de error.
        errores.append("Seleccione una fecha y hora válidas.")
        return None, errores

    # Ajustamos la fecha y hora a la zona horaria del proyecto.
    fecha_hora = timezone.make_aware(naive)

    # Obtenemos la fecha y hora actual.
    ahora = timezone.now()

    # Verificamos que la cita tenga mínimo una hora de anticipación.
    if fecha_hora < ahora + timedelta(hours=1):
        errores.append(
            "La cita debe programarse con al menos una hora de anticipación."
        )

    if fecha_hora > ahora + timedelta(days=DIAS_MAXIMOS):
        errores.append(
            "Las citas se pueden programar máximo con 60 días de anticipación."
        )

    if fecha.weekday() == DIA_CERRADO:
        errores.append("No atendemos los domingos. Elija de lunes a sábado.")

    elif fecha.weekday() == SABADO:
        if not (8 <= hora_24 < 12):
            errores.append(
                "Los sábados atendemos de 8:00 AM a 12:00 PM."
            )

    else:
        if not (8 <= hora_24 < 17):
            errores.append(
                "El horario es de 8:00 AM a 5:00 PM."
            )

    # Si no hay errores, revisamos si ese horario ya está reservado.
    if not errores:
        cupo_ocupado = (
            Cita.objects.filter(
                servicio=servicio,
                fecha_hora=fecha_hora
            )
            .exclude(estado="CANCELADA")
            .exists()
        )

        # Si encontramos otra cita en ese horario, no permitimos reservar.
        if cupo_ocupado:
            errores.append(
                "Ese horario ya está reservado para este servicio. Elija otro."
            )

    # Si todo está correcto devolvemos la fecha y hora.
    # Si hay errores devolvemos None y la lista de mensajes.
    return (None if errores else fecha_hora), errores


@login_required
def agendar(request, servicio_id):

    # Buscamos el servicio que el cliente quiere reservar.
    servicio = get_object_or_404(
        Servicio,
        id=servicio_id,
        activo=True
    )

    # Mostramos únicamente las mascotas que pertenecen al usuario.
    mascotas = Mascota.objects.filter(propietario=request.user)

    # Si el usuario no tiene mascotas registradas, lo enviamos a registrarla.
    if not mascotas.exists():
        messages.warning(
            request,
            "Para agendar un servicio primero registre a su mascota."
        )
        return redirect("nueva_mascota")

    # Creamos una lista para guardar los errores.
    errores = []

    # Guardamos los campos vacíos para mostrar el formulario inicialmente.
    datos = {
        "mascota": "",
        "fecha": "",
        "hora": "",
        "minuto": "",
        "periodo": "",
        "observaciones": ""
    }

    # Verificamos si el formulario fue enviado.
    if request.method == "POST":

        # Recibimos la información que el cliente escribió en el formulario.
        datos = {
            "mascota": request.POST.get("mascota", ""),
            "fecha": request.POST.get("fecha", ""),
            "hora": request.POST.get("hora", ""),
            "minuto": request.POST.get("minuto", ""),
            "periodo": request.POST.get("periodo", ""),
            "observaciones": request.POST.get(
                "observaciones", ""
            ).strip(),
        }

        mascota = (
            mascotas.filter(id=datos["mascota"]).first()
            if datos["mascota"].isdigit()
            else None
        )

        fecha_hora, errores = validar_cita(
            servicio,
            mascota,
            datos["fecha"],
            datos["hora"],
            datos["minuto"],
            datos["periodo"]
        )

        # Si no encontramos errores, guardamos la cita en la base de datos.
        if not errores:

            Cita.objects.create(
                cliente=request.user,
                mascota=mascota,
                servicio=servicio,
                fecha_hora=fecha_hora,
                observaciones=datos["observaciones"],
            )

            messages.success(
                request,
                "Su cita fue solicitada. Le confirmaremos pronto."
            )

            # Enviamos al usuario a la sección donde puede ver sus citas.
            return redirect("mis_citas")

    # Enviamos la información necesaria para mostrar el formulario.
    contexto = {
        "servicio": servicio,
        "mascotas": mascotas,
        "datos": datos,
        "errores": errores,
        "horas": range(1, 13),
        "minutos": (0, 30),
    }

    # Mostramos la página para agendar una cita.
    return render(
        request,
        "app_agenda/agendar.html",
        contexto
    )


@login_required
def mis_citas(request):

    # Consultamos las citas que pertenecen al usuario que inició sesión.
    # También traemos los datos del servicio y la mascota de cada cita.
    citas = Cita.objects.filter(
        cliente=request.user
    ).select_related("servicio", "mascota")

    # Enviamos las citas a la plantilla para mostrarlas.
    return render(
        request,
        "app_agenda/mis_citas.html",
        {"citas": citas}
    )


@login_required
@require_POST
def cancelar_cita(request, id):

    # Buscamos la cita y verificamos que pertenezca al usuario actual.
    cita = get_object_or_404(
        Cita,
        id=id,
        cliente=request.user
    )

    # Permitimos cancelar solamente las citas solicitadas o confirmadas.
    if cita.estado in ("SOLICITADA", "CONFIRMADA"):

        # Cambiamos el estado de la cita a cancelada.
        cita.estado = "CANCELADA"

        # Guardamos únicamente el cambio de estado.
        cita.save(update_fields=["estado"])

        messages.info(request, "La cita fue cancelada.")

    else:
        # Si la cita tiene otro estado, no permitimos cancelarla.
        messages.error(request, "Esta cita ya no se puede cancelar.")

    # Regresamos a la sección de mis citas.
    return redirect("mis_citas")
