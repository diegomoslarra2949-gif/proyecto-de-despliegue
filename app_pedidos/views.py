
# Importamos las herramientas que necesitamos para mostrar mensajes y controlar las páginas.
from django.contrib import messages
from django.contrib.auth.decorators import login_required

# Importamos transaction para guardar el pedido y sus detalles como una sola operación.
from django.db import transaction

from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

# Importamos los modelos que necesitamos para trabajar con productos y perfiles.
from app_catalogo.models import Producto
from app_usuarios.models import Perfil
from app_usuarios.permisos import es_administrador

# Importamos las funciones que permiten manejar los productos del carrito.
from . import carrito

# Importamos los modelos donde se guardan los pedidos y sus productos.
from .models import DetallePedido, Pedido
from app_agenda.models import Cita

def citas_por_pagar(usuario):
    if not usuario.is_authenticated:
        return Cita.objects.none()
    return Cita.objects.filter(
        cliente=usuario, pedido__isnull=True, estado="SOLICITADA"
    ).select_related("servicio", "mascota")
# Esta función muestra los productos que el usuario ha agregado al carrito.
def ver_carrito(request):
    items, total_productos = carrito.detallar(request)
    citas = list(citas_por_pagar(request.user))
    total = total_productos + sum(c.servicio.precio for c in citas)
    return render(request, "app_pedidos/carrito.html", {"items": items, "citas": citas, "total": total})
# Esta función permite agregar un producto al carrito.
# Solo se puede ejecutar cuando se envía el formulario.
@require_POST
def agregar_al_carrito(request, id):

    # Buscamos el producto seleccionado y verificamos que esté disponible.
    producto = get_object_or_404(Producto, id=id, disponible=True)

    # Obtenemos la cantidad solicitada y evitamos que sea menor a uno.
    cantidad = max(1, carrito.entero(request.POST.get("cantidad"), 1))

    # Consultamos cuántas unidades de ese producto ya están en el carrito.
    ya_en_carrito = carrito.cantidad_de(request, producto.id)

    if ya_en_carrito + cantidad > producto.stock:

        disponibles = max(0, producto.stock - ya_en_carrito)

        messages.error(
            request,
            f"No hay suficiente inventario de «{producto.nombre}». Puede agregar hasta {disponibles} unidad(es) más.",
        )

        # Regresamos a la página donde se muestran los detalles del producto.
        return redirect("detalle_producto", id=producto.id)

    carrito.agregar(request, producto.id, cantidad)

    messages.success(request, f"«{producto.nombre}» se agregó al carrito.")

    return redirect("ver_carrito")


# Esta función permite cambiar la cantidad de un producto que ya está en el carrito.
@require_POST
def actualizar_carrito(request, id):

    # Buscamos el producto que el usuario quiere modificar.
    producto = get_object_or_404(Producto, id=id)

    # Obtenemos la nueva cantidad seleccionada.
    cantidad = carrito.entero(request.POST.get("cantidad"), 1)

    # Comprobamos que la cantidad no sea mayor a las unidades disponibles.
    if cantidad > producto.stock:

        # Si no hay suficientes unidades, mostramos un mensaje.
        messages.error(request, f"Solo hay {producto.stock} unidad(es) de «{producto.nombre}».")

    else:
        # Si la cantidad es válida, actualizamos el producto en el carrito.
        carrito.fijar(request, producto.id, cantidad)

        # Informamos que los cambios fueron realizados.
        messages.info(request, "Carrito actualizado.")

    # Regresamos a la página del carrito.
    return redirect("ver_carrito")


# Esta función permite retirar un producto del carrito.
@require_POST
def quitar_del_carrito(request, id):

    # Eliminamos el producto seleccionado del carrito.
    carrito.quitar(request, id)

    # Mostramos un mensaje confirmando que fue retirado.
    messages.info(request, "Producto retirado del carrito.")

    # Regresamos al carrito para mostrar los cambios.
    return redirect("ver_carrito")


# Esta función permite eliminar todos los productos del carrito.
@require_POST
def vaciar_carrito(request):

    # Ejecutamos la función que deja el carrito completamente vacío.
    carrito.vaciar(request)

    # Informamos al usuario que ya no tiene productos en el carrito.
    messages.info(request, "Su carrito quedó vacío.")

    # Regresamos a la página del carrito.
    return redirect("ver_carrito")


# Esta función permite al usuario revisar y confirmar su pedido.
# Es necesario haber iniciado sesión para poder realizar la compra.
@login_required
def confirmar_pedido(request):

    # Obtenemos los productos del carrito y calculamos el valor total.
    items, total_productos = carrito.detallar(request)
    citas = list(citas_por_pagar(request.user))
    total = total_productos + sum(c.servicio.precio for c in citas)
    if not items and not citas:
        messages.warning(
            request,
            "Su carrito está vacío. Agregue productos antes de confirmar."
        )

        # Si está vacío, lo enviamos nuevamente a la lista de productos.
        return redirect("lista_productos")

    # Buscamos los datos del perfil del usuario.
    perfil = Perfil.objects.filter(usuario=request.user).first()

    # Definimos los valores iniciales que aparecerán en el formulario.
    # Si el usuario tiene una dirección guardada, la mostramos automáticamente.
    datos = {
        "direccion_entrega": perfil.direccion if perfil else "",
        "metodo_pago": "CONTRAENTREGA",
        "notas": "",
    }

    # Creamos una lista para guardar los errores que se puedan presentar.
    errores = []

    # Verificamos si el usuario envió el formulario.
    if request.method == "POST":

        # Recibimos la dirección, el método de pago y las notas del pedido.
        datos = {
            "direccion_entrega": request.POST.get("direccion_entrega", "").strip(),
            "metodo_pago": request.POST.get("metodo_pago", ""),
            "notas": request.POST.get("notas", "").strip(),
        }

        # Obtenemos los métodos de pago que están permitidos en el sistema.
        metodos_validos = [codigo for codigo, _ in Pedido.METODOS_PAGO]

        # Verificamos que el usuario haya escrito una dirección de entrega.
        if not datos["direccion_entrega"]:
            errores.append("La dirección de entrega es obligatoria.")

        # Comprobamos que la dirección tenga una longitud mínima.
        elif len(datos["direccion_entrega"]) < 6:
            errores.append("Escriba la dirección de entrega completa (por ejemplo, Calle 5 # 38-20).")

        # Revisamos que el método de pago seleccionado sea válido.
        if datos["metodo_pago"] not in metodos_validos:
            errores.append("Seleccione un método de pago válido.")

        # Verificamos que la compra cumpla con el valor mínimo establecido.
        if total < 20000:
            errores.append("El valor mínimo de compra es de $20.000.")

        # Recorremos los productos para revisar que todavía estén disponibles.
        for item in items:

            # Obtenemos el producto que se encuentra en el carrito.
            producto = item["producto"]

            # Comprobamos que el producto siga estando disponible.
            if not producto.disponible:
                errores.append(f"«{producto.nombre}» ya no está disponible.")

            # Revisamos que todavía exista suficiente inventario.
            elif item["cantidad"] > producto.stock:
                errores.append(f"Solo quedan {producto.stock} unidad(es) de «{producto.nombre}».")

        # Si no hay errores, podemos comenzar a registrar el pedido.
        if not errores:

            # Guardamos todas las operaciones juntas.
            # Si alguna falla, no se guarda ninguna de ellas.
            with transaction.atomic():

                # Creamos el pedido principal con los datos del cliente.
                pedido = Pedido.objects.create(
                    cliente=request.user,
                    direccion_entrega=datos["direccion_entrega"],
                    metodo_pago=datos["metodo_pago"],
                    notas=datos["notas"],
                    total=total,
                )

                # Recorremos los productos que hacen parte del pedido.
                for item in items:

                    # Obtenemos el producto seleccionado.
                    producto = item["producto"]

                    # Guardamos cada producto como parte del pedido.
                    DetallePedido.objects.create(
                        pedido=pedido,
                        producto=producto,
                        nombre_producto=producto.nombre,
                        precio_unitario=producto.precio,
                        cantidad=item["cantidad"],
                    )

                    # Descontamos del inventario las unidades que se compraron.
                    producto.stock -= item["cantidad"]

                    # Guardamos el nuevo valor del inventario.
                    producto.save(update_fields=["stock"])
                
                for cita in citas:
                    cita.pedido = pedido
                    cita.save(update_fields=["pedido"])

            # Después de registrar el pedido, dejamos el carrito vacío.
            carrito.vaciar(request)

            # Mostramos un mensaje confirmando que el pedido fue registrado.
            messages.success(
                request,
                f"¡Gracias por su compra! Su pedido #{pedido.id} fue registrado."
            )

            # Enviamos al usuario a la página donde puede consultar su pedido.
            return redirect("detalle_pedido", id=pedido.id)

    # Organizamos la información que necesita la página de confirmación.
    contexto = {
        "items": items,
        "total": total,
        "datos": datos,
        "errores": errores,
        "metodos_pago": Pedido.METODOS_PAGO,
        "citas": citas,
    }

    # Mostramos la página para que el usuario revise y confirme su compra.
    return render(request, "app_pedidos/confirmar.html", contexto)


# Esta función muestra los pedidos que ha realizado el usuario que inició sesión.
@login_required
def mis_pedidos(request):

    # Consultamos únicamente los pedidos que pertenecen al usuario actual.
    pedidos = Pedido.objects.filter(cliente=request.user)

    # Enviamos los pedidos a la página para que pueda consultarlos.
    return render(
        request,
        "app_pedidos/mis_pedidos.html",
        {"pedidos": pedidos}
    )


# Esta función muestra toda la información de un pedido seleccionado.
@login_required
def detalle_pedido(request, id):

    # Verificamos si el usuario que inició sesión es administrador.
    if es_administrador(request.user):

        # Si es administrador, puede consultar el pedido por su identificador.
        pedido = get_object_or_404(Pedido, id=id)

    else:
        # Si es un cliente, solamente puede consultar sus propios pedidos.
        pedido = get_object_or_404(
            Pedido,
            id=id,
            cliente=request.user
        )

    # Enviamos la información del pedido a la página de detalles.
    return render(
        request,
        "app_pedidos/pedido_detalle.html",
        {"pedido": pedido}
    )
