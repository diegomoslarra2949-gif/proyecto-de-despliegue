from django.shortcuts import redirect,render
from django.contrib.auth.decorators import login_required
from app_catalogo.models import Producto, Servicio
from app_usuarios.permisos import es_administrador


def inicio(request):
    contexto = {
        "destacados": Producto.objects.filter(disponible=True, stock__gt=0)[:4],
        "servicios": Servicio.objects.filter(activo=True)[:3],
    }
    return render(request, "inicio.html", contexto)

@login_required
def panel_administrador(request):
    if not es_administrador(request.user):
        return render(request, "403.html", status=403)
    return redirect("admin:index")

def acerca(request):
    return render(request, "acerca.html")