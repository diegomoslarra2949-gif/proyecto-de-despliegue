
# Importamos las herramientas necesarias para mostrar mensajes y manejar las páginas.
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

# Importamos las funciones para iniciar, cerrar y verificar sesiones de usuario.
from django.contrib.auth import authenticate, login, logout

# Importamos los modelos que permiten trabajar con perfiles y mascotas.
from .models import Mascota, Perfil

# Importamos la función que se encarga de crear los roles del sistema.
from .permisos import crear_roles

# Importamos la herramienta que permite comprobar si un correo es válido.
from django.core.validators import validate_email


# Definimos los campos que se van a solicitar durante el registro del usuario.
CAMPOS_REGISTRO = (
    "username", "first_name", "last_name", "email",
    "email2", "telefono", "direccion", "barrio"
)


def contar_letras(texto):

    return sum(caracter.isalpha() for caracter in texto)


def direccion_valida(texto):

    # Comprobamos que tenga una longitud mínima, letras y al menos un número.
    return len(texto) >= 6 and contar_letras(texto) >= 3 and any(c.isdigit() for c in texto)


# Esta función revisa los datos ingresados durante el registro.
# Devuelve una lista con los errores encontrados.
def validar_registro(datos, password, password2):

    errores = []

    if not datos["username"]:
        errores.append("El nombre de usuario es obligatorio.")

    elif len(datos["username"]) > 150:
        errores.append("El nombre de usuario no puede superar los 150 caracteres.")

    elif User.objects.filter(username__iexact=datos["username"]).exists():
        errores.append("Ese nombre de usuario ya está en uso.")

    if not datos["first_name"]:
        errores.append("El nombre es obligatorio.")

    elif sum(caracter.isalpha() for caracter in datos["first_name"]) < 2:
        errores.append("El nombre debe tener al menos 2 letras.")

    correo = datos["email"].lower()

    # Comprobamos que el correo tenga un formato válido.
    try:
        validate_email(correo)

    except ValidationError:
        errores.append("El correo electrónico no es válido.")

    else:
        if User.objects.filter(email__iexact=correo).exists():
            errores.append("Ya existe una cuenta con ese correo electrónico.")

        # Comparamos los dos correos para verificar que sean iguales.
        elif correo != datos["email2"].lower():
            errores.append("Los correos electrónicos no coinciden.")

    telefono = datos["telefono"]

    if not telefono:
        errores.append("El teléfono es obligatorio.")

    elif not (telefono.isascii() and telefono.isdigit()) or len(telefono) != 10:
        errores.append("El teléfono debe tener exactamente 10 dígitos.")

   
    elif not telefono.startswith("3") or len(set(telefono)) == 1:
        errores.append("Ingrese un celular colombiano válido: empieza por 3 (por ejemplo 3001234567).")

    if not datos["barrio"]:
        errores.append("El barrio es obligatorio.")

    elif contar_letras(datos["barrio"]) < 3:
        errores.append("Escriba el nombre del barrio (por ejemplo, San Fernando).")

    if not datos["direccion"]:
        errores.append("La dirección es obligatoria.")

    elif not direccion_valida(datos["direccion"]):
        errores.append("Escriba la dirección completa, con letras y números (por ejemplo, Calle 5 # 38-20).")

    if password != password2:
        errores.append("Las contraseñas no coinciden.")

    else:
        try:
            validate_password(password)

        except ValidationError as error:
            # Guardamos los mensajes que indican qué debe corregirse en la contraseña.
            errores.extend(error.messages)

    # Devolvemos todos los errores encontrados.
    return errores


# Esta función permite registrar una nueva cuenta en el sistema.
def registro(request):

    if request.user.is_authenticated:
        return redirect("inicio")

    # Creamos las listas para almacenar errores y datos del formulario.
    errores = []
    datos = {}

    if request.method == "POST":

        datos = {
            campo: request.POST.get(campo, "").strip()
            for campo in CAMPOS_REGISTRO
        }

        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")

        # Enviamos los datos a la función que revisa si todo está correcto.
        errores = validar_registro(datos, password, password2)

        # Si no hay errores, podemos crear la cuenta del usuario.
        if not errores:

            # Registramos al usuario con sus datos y contraseña.
            usuario = User.objects.create_user(
                username=datos["username"],
                email=datos["email"],
                password=password,
                first_name=datos["first_name"],
                last_name=datos["last_name"],
            )

            # Creamos el perfil relacionado con el usuario.
            # Allí guardamos su teléfono, dirección y barrio.
            Perfil.objects.create(
                usuario=usuario,
                telefono=datos["telefono"],
                direccion=datos["direccion"],
                barrio=datos["barrio"],
            )

            cliente, _ = crear_roles()

            # Asignamos el rol de cliente al usuario recién registrado.
            usuario.groups.add(cliente)

            # Iniciamos sesión automáticamente después del registro.
            login(request, usuario)

            messages.success(
                request,
                f"¡Bienvenido(a), {usuario.get_full_name()}! Su cuenta fue creada correctamente."
            )

            # Enviamos al usuario a la página principal.
            return redirect("inicio")

    # Mostramos el formulario de registro junto con los posibles errores y datos ingresados.
    return render(
        request,
        "app_usuarios/registro.html",
        {"errores": errores, "datos": datos}
    )


# Esta función permite que los usuarios ingresen a su cuenta.
def iniciar_sesion(request):

    # Si ya existe una sesión iniciada, no es necesario mostrar el formulario.
    if request.user.is_authenticated:
        return redirect("inicio")

    # Obtenemos la página a la que el usuario quería ingresar antes de iniciar sesión.
    siguiente = request.POST.get("next") or request.GET.get("next", "")

    # Inicializamos la variable que guardará un posible mensaje de error.
    error = None

    if request.method == "POST":

        # Verificamos que el nombre de usuario y la contraseña sean correctos.
        usuario = authenticate(
            request,
            username=request.POST.get("username", "").strip(),
            password=request.POST.get("password", ""),
        )

        # Si los datos son correctos, iniciamos la sesión.
        if usuario is not None:

            login(request, usuario)

            messages.success(
                request,
                f"Hola de nuevo, {usuario.first_name or usuario.username}."
            )

            # Comprobamos que la dirección de destino sea segura.
            destino_seguro = url_has_allowed_host_and_scheme(
                siguiente,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure()
            )

            # Si existe una dirección válida, enviamos al usuario a esa página.
            if siguiente and destino_seguro:
                return redirect(siguiente)

            # Si no hay una dirección válida, lo enviamos al inicio.
            return redirect("inicio")

        # Si los datos no coinciden, mostramos un mensaje de error.
        error = "Usuario o contraseña incorrectos."

    # Mostramos el formulario de inicio de sesión.
    return render(
        request,
        "app_usuarios/login.html",
        {"error": error, "siguiente": siguiente}
    )


# Esta función permite cerrar la sesión del usuario.
# Solo se puede ejecutar mediante el envío de un formulario POST.
@require_POST
def cerrar_sesion(request):

    # Cerramos la sesión que se encuentra activa.
    logout(request)

    # Informamos al usuario que salió correctamente de su cuenta.
    messages.info(request, "Su sesión se cerró correctamente.")

    # Lo enviamos nuevamente a la página principal.
    return redirect("inicio")


# Esta función muestra la información del perfil del usuario.
# Es necesario haber iniciado sesión para ingresar.
@login_required
def perfil(request):

    perfil_cliente, _ = Perfil.objects.get_or_create(usuario=request.user)

    # Consultamos las mascotas que pertenecen al usuario actual.
    mascotas = Mascota.objects.filter(propietario=request.user)

    return render(
        request,
        "app_usuarios/perfil.html",
        {"perfil": perfil_cliente, "mascotas": mascotas}
    )


# Esta función permite registrar una nueva mascota.
# Solamente pueden ingresar los usuarios que hayan iniciado sesión.
@login_required
def nueva_mascota(request):

    # Creamos las listas para guardar los errores y los datos del formulario.
    errores = []
    datos = {}

    if request.method == "POST":

        datos = {
            campo: request.POST.get(campo, "").strip()
            for campo in ("nombre", "especie", "raza", "edad_anios")
        }

        especies_validas = [codigo for codigo, _ in Mascota.ESPECIES]

        if not datos["nombre"]:
            errores.append("El nombre de la mascota es obligatorio.")

        if datos["especie"] not in especies_validas:
            errores.append("Seleccione una especie válida.")

        if not datos["edad_anios"].isdigit() or int(datos["edad_anios"]) > 40:
            errores.append("La edad debe ser un número entero entre 0 y 40.")

        if not errores:

            Mascota.objects.create(
                propietario=request.user,
                nombre=datos["nombre"],
                especie=datos["especie"],
                raza=datos["raza"],
                edad_anios=int(datos["edad_anios"]),
            )

            messages.success(
                request,
                f"{datos['nombre']} fue registrado(a) correctamente."
            )

            return redirect("perfil")

    # Mostramos el formulario con los errores, los datos ingresados y las especies disponibles.
    return render(
        request,
        "app_usuarios/mascota_form.html",
        {
            "errores": errores,
            "datos": datos,
            "especies": Mascota.ESPECIES
        },
    )
