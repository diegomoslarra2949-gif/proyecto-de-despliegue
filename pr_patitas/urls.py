"""
URL configuration for pr_patitas project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include,path

from . import views

admin.site.site_header = "Patitas del Valle · Administración"
admin.site.site_title = "Patitas del Valle"
admin.site.index_title = "Panel de gestión"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.inicio, name='inicio'),
    path('usuarios/', include('app_usuarios.urls')),
    path('catalogo/', include('app_catalogo.urls')),
    path('tienda/', include('app_pedidos.urls')),
    path('agenda/', include('app_agenda.urls')),
    path('panel/', views.panel_administrador, name='panel_administrador'),
    path('acerca/', views.acerca, name='acerca'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)