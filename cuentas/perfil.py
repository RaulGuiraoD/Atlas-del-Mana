"""El perfil: apodo y avatar. Solo los ve su dueño."""

from django import forms

from comandantes.idioma import t, t_luego
from comandantes.temas import limpiar

from .models import Perfil

LARGO = 20
# Dibujados en avatares.html. Son nuestros: ni fotos que guardar ni símbolos de otros.
AVATARES = {
    "rosa": t_luego("Rosa de los vientos"), "llama": t_luego("Llama"), "ola": t_luego("Ola"), "hoja": t_luego("Hoja"),
    "luna": t_luego("Luna"), "garra": t_luego("Garra"), "espada": t_luego("Espada"), "escudo": t_luego("Escudo"),
    "corona": t_luego("Corona"), "calavera": t_luego("Calavera"), "ojo": t_luego("Ojo"), "pocion": t_luego("Poción"),
}


class Formulario(forms.Form):
    apodo = forms.CharField(required=False, max_length=200)
    avatar = forms.ChoiceField(required=False, choices=[(clave, clave) for clave in AVATARES])

    def clean_apodo(self):
        apodo = limpiar(self.cleaned_data["apodo"])
        if len(apodo) > LARGO:
            raise forms.ValidationError(t("Como mucho, {n} letras.", n=LARGO))
        return apodo


def de(usuario):
    return Perfil.objects.filter(usuario=usuario).first() or Perfil()


def guardar(usuario, datos):
    Perfil.objects.update_or_create(usuario=usuario, defaults={"apodo": datos["apodo"], "avatar": datos["avatar"]})
