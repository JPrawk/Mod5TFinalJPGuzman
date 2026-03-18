from django.db import models
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from datetime import date
import os


# ── Validaciones personalizadas ────────────────────────────────────────────────

def validar_fecha_no_futura(value):
    """El libro no puede tener una fecha de publicación futura."""
    if value and value > date.today():
        raise ValidationError(
            f'La fecha {value} no puede ser una fecha futura.'
        )


def validar_paginas_positivas(value):
    """El número de páginas debe ser mayor a 0."""
    if value is not None and value <= 0:
        raise ValidationError(
            f'El número de páginas ({value}) debe ser un valor positivo.'
        )


def validar_extension_imagen(value):
    """La portada debe ser un archivo de imagen válido."""
    ext = os.path.splitext(value.name)[1].lower()
    extensiones_validas = ['.jpg', '.jpeg', '.png', '.webp']
    if ext not in extensiones_validas:
        raise ValidationError(
            f'Formato no soportado. Use: {", ".join(extensiones_validas)}'
        )


# ── Modelos ────────────────────────────────────────────────────────────────────

class Autor(models.Model):
    nombre = models.CharField(max_length=255, unique=True)
    slug   = models.SlugField(max_length=255, unique=True, blank=True)

    class Meta:
        verbose_name        = 'Autor'
        verbose_name_plural = 'Autores'
        ordering            = ['nombre']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre


class Genero(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    slug   = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        verbose_name        = 'Género'
        verbose_name_plural = 'Géneros'
        ordering            = ['nombre']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.nombre)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nombre


class Idioma(models.Model):
    codigo = models.CharField(max_length=10, unique=True)
    nombre = models.CharField(max_length=100)

    CODIGOS_CONOCIDOS = {
        'spa': 'Español',
        'es' : 'Español',
        'en' : 'Inglés',
        'eng': 'Inglés',
        'fr' : 'Francés',
        'fra': 'Francés',
        'de' : 'Alemán',
        'deu': 'Alemán',
        'it' : 'Italiano',
        'ita': 'Italiano',
        'pt' : 'Portugués',
        'por': 'Portugués',
    }

    class Meta:
        verbose_name        = 'Idioma'
        verbose_name_plural = 'Idiomas'
        ordering            = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.codigo})'

    @classmethod
    def obtener_o_crear(cls, codigo):
        """Crea o recupera un idioma resolviendo el nombre automáticamente."""
        codigo = codigo.strip().lower()
        nombre = cls.CODIGOS_CONOCIDOS.get(codigo, codigo.upper())
        idioma, _ = cls.objects.get_or_create(
            codigo=codigo,
            defaults={'nombre': nombre}
        )
        return idioma


def ruta_portada(instance, filename):
    """Guarda la portada en media/portadas/<autor>/<titulo>/cover.jpg"""
    autor_slug  = slugify(instance.autor.nombre) if instance.autor else 'sin-autor'
    titulo_slug = slugify(instance.titulo)
    ext = os.path.splitext(filename)[1].lower() or '.jpg'
    return f'portadas/{autor_slug}/{titulo_slug}{ext}'


class Libro(models.Model):
    # Datos principales
    titulo    = models.CharField(max_length=500)
    autor     = models.ForeignKey(
                    Autor, on_delete=models.SET_NULL,
                    null=True, blank=True, related_name='libros'
                )
    generos   = models.ManyToManyField(
                    Genero, blank=True, related_name='libros'
                )
    idioma    = models.ForeignKey(
                    Idioma, on_delete=models.SET_NULL,
                    null=True, blank=True, related_name='libros'
                )

    # Detalles
    descripcion = models.TextField(blank=True, default='')
    fecha_pub   = models.DateField(
                      null=True, blank=True,
                      validators=[validar_fecha_no_futura]
                  )
    paginas     = models.IntegerField(
                      null=True, blank=True,
                      validators=[validar_paginas_positivas]
                  )

    # Portada
    portada = models.ImageField(
                  upload_to=ruta_portada,
                  null=True, blank=True,
                  validators=[validar_extension_imagen]
              )

    # Metadatos técnicos
    calibre_id   = models.IntegerField(null=True, blank=True, unique=True)
    ruta_archivo = models.CharField(max_length=1000, blank=True, default='')

    # Control de fechas
    fecha_agregado    = models.DateTimeField(auto_now_add=True)
    fecha_actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Libro'
        verbose_name_plural = 'Libros'
        ordering            = ['titulo']

    def __str__(self):
        autor = self.autor.nombre if self.autor else 'Autor desconocido'
        return f'{self.titulo} — {autor}'