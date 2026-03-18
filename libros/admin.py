from django.contrib import admin
from django.utils.html import format_html
from .models import Autor, Genero, Idioma, Libro


@admin.register(Autor)
class AutorAdmin(admin.ModelAdmin):
    list_display        = ['nombre', 'total_libros']
    search_fields       = ['nombre']
    prepopulated_fields = {'slug': ('nombre',)}

    def total_libros(self, obj):
        return obj.libros.count()
    total_libros.short_description = 'Libros'


@admin.register(Genero)
class GeneroAdmin(admin.ModelAdmin):
    list_display        = ['nombre', 'total_libros']
    search_fields       = ['nombre']
    prepopulated_fields = {'slug': ('nombre',)}

    def total_libros(self, obj):
        return obj.libros.count()
    total_libros.short_description = 'Libros'


@admin.register(Idioma)
class IdiomaAdmin(admin.ModelAdmin):
    list_display  = ['nombre', 'codigo', 'total_libros']
    search_fields = ['nombre', 'codigo']

    def total_libros(self, obj):
        return obj.libros.count()
    total_libros.short_description = 'Libros'


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display      = ['titulo', 'autor', 'mostrar_generos',
                         'idioma', 'fecha_pub', 'paginas', 'miniatura']
    list_filter       = ['generos', 'idioma', 'fecha_pub']
    search_fields     = ['titulo', 'autor__nombre']
    filter_horizontal = ['generos']
    readonly_fields   = ['miniatura_grande', 'fecha_agregado', 'fecha_actualizado']

    fieldsets = (
        ('Información principal', {
            'fields': ('titulo', 'autor', 'generos', 'idioma')
        }),
        ('Detalles', {
            'fields': ('descripcion', 'fecha_pub', 'paginas')
        }),
        ('Portada', {
            'fields': ('portada', 'miniatura_grande')
        }),
        ('Metadatos técnicos', {
            'fields': ('calibre_id', 'ruta_archivo',
                       'fecha_agregado', 'fecha_actualizado'),
            'classes': ('collapse',)
        }),
    )

    def mostrar_generos(self, obj):
        return ', '.join([g.nombre for g in obj.generos.all()])
    mostrar_generos.short_description = 'Géneros'

    def miniatura(self, obj):
        if obj.portada:
            return format_html(
                '<img src="{}" style="height:50px; border-radius:4px;" />',
                obj.portada.url
            )
        return '—'
    miniatura.short_description = 'Portada'

    def miniatura_grande(self, obj):
        if obj.portada:
            return format_html(
                '<img src="{}" style="height:200px; border-radius:6px;" />',
                obj.portada.url
            )
        return 'Sin portada'
    miniatura_grande.short_description = 'Vista previa'