from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('registro/', views.registro, name='registro'),
    path('login/', views.iniciar_sesion, name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),
    path('perfil/', views.perfil, name='perfil'),
    path('mascotas/nueva/', views.nueva_mascota, name='nueva_mascota'),
        path('recuperar/', auth_views.PasswordResetView.as_view(
        template_name='app_usuarios/recuperar.html',
        email_template_name='app_usuarios/correo_recuperar.txt',
        html_email_template_name='app_usuarios/correo_recuperar.html',
        subject_template_name='app_usuarios/correo_recuperar_asunto.txt',
    ), name='password_reset'),
    path('recuperar/enviado/', auth_views.PasswordResetDoneView.as_view(
        template_name='app_usuarios/recuperar_enviado.html',
    ), name='password_reset_done'),
    path('recuperar/completado/', auth_views.PasswordResetCompleteView.as_view(
        template_name='app_usuarios/recuperar_listo.html',
    ), name='password_reset_complete'),
    path('recuperar/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='app_usuarios/recuperar_nueva.html',
    ), name='password_reset_confirm'),
]