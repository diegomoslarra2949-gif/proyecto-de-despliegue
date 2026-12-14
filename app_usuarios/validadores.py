from django.core.exceptions import ValidationError

def _letras(texto):
    return sum(caracter.isalpha() for caracter in texto)


def validar_direccion(valor):
    texto = valor.strip()
    if not (len(texto) >= 6 and _letras(texto) >= 3 and any(c.isdigit() for c in texto)):
        raise ValidationError("Escriba la dirección completa, con letras y números (por ejemplo, Calle 5 # 38-20).")


def validar_barrio(valor):
    if _letras(valor) < 3:
        raise ValidationError("Escriba el nombre del barrio (por ejemplo, San Fernando).")


def validar_celular(valor):
    if not (valor.isascii() and valor.isdigit()) or len(valor) != 10:
        raise ValidationError("El teléfono debe tener exactamente 10 dígitos.")
    if not valor.startswith("3") or len(set(valor)) == 1:
        raise ValidationError("Ingrese un celular colombiano válido: empieza por 3 (por ejemplo 3001234567).")