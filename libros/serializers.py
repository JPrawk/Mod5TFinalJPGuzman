from rest_framework import serializers
from .models import Autor, Genero, Idioma, Libro


class AutorSerializer(serializers.ModelSerializer):
    total_libros = serializers.SerializerMethodField()

    class Meta:
        model  = Autor
        fields = ['id', 'nombre', 'slug', 'total_libros']

    def get_total_libros(self, obj):
        return obj.libros.count()


class GeneroSerializer(serializers.ModelSerializer):
    total_libros = serializers.SerializerMethodField()

    class Meta:
        model  = Genero
        fields = ['id', 'nombre', 'slug', 'total_libros']

    def get_total_libros(self, obj):
        return obj.libros.count()


class IdiomaSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Idioma
        fields = ['id', 'codigo', 'nombre']


class LibroSerializer(serializers.ModelSerializer):
    autor_nombre  = serializers.CharField(source='autor.nombre', read_only=True)
    idioma_nombre = serializers.CharField(source='idioma.nombre', read_only=True)
    generos       = GeneroSerializer(many=True, read_only=True)
    portada_url   = serializers.SerializerMethodField()

    class Meta:
        model  = Libro
        fields = [
            'id', 'titulo',
            'autor', 'autor_nombre',
            'generos',
            'idioma', 'idioma_nombre',
            'descripcion', 'fecha_pub', 'paginas',
            'portada', 'portada_url',
            'calibre_id', 'ruta_archivo',
            'fecha_agregado',
        ]

    def get_portada_url(self, obj):
        request = self.context.get('request')
        if obj.portada and request:
            return request.build_absolute_uri(obj.portada.url)
        return None


class LibroResumenSerializer(serializers.ModelSerializer):
    """Versión resumida para listados."""
    autor_nombre = serializers.CharField(source='autor.nombre', read_only=True)
    generos      = serializers.StringRelatedField(many=True)
    portada_url  = serializers.SerializerMethodField()

    class Meta:
        model  = Libro
        fields = [
            'id', 'titulo', 'autor_nombre',
            'generos', 'fecha_pub', 'paginas',
            'portada_url'
        ]

    def get_portada_url(self, obj):
        request = self.context.get('request')
        if obj.portada and request:
            return request.build_absolute_uri(obj.portada.url)
        return None