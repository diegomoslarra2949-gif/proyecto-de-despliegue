from .carrito import cantidad_total, detallar


def datos_carrito(request):
    """Hace que los datos del carrito estén disponibles en TODAS las plantillas."""
    _, total = detallar(request)
    return {
        "carrito_cantidad": cantidad_total(request),
        "carrito_total": total,
    }