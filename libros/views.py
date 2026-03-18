from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Q, Count
from .models import Autor, Genero, Idioma, Libro
from .serializers import (
    AutorSerializer, GeneroSerializer, IdiomaSerializer,
    LibroSerializer, LibroResumenSerializer
)


# ── ModelViewSets ──────────────────────────────────────────────────────────────

class AutorViewSet(viewsets.ModelViewSet):
    """CRUD completo para Autores."""
    queryset         = Autor.objects.annotate(num_libros=Count('libros')).order_by('nombre')
    serializer_class = AutorSerializer
    filter_backends  = [filters.SearchFilter, filters.OrderingFilter]
    search_fields    = ['nombre']
    ordering_fields  = ['nombre', 'num_libros']

    @action(detail=True, methods=['get'], url_path='libros')
    def libros_del_autor(self, request, pk=None):
        """Devuelve todos los libros de un autor específico."""
        autor = self.get_object()
        libros = autor.libros.all()
        serializer = LibroResumenSerializer(
            libros, many=True, context={'request': request}
        )
        return Response({
            'autor' : autor.nombre,
            'total' : libros.count(),
            'libros': serializer.data
        })


class GeneroViewSet(viewsets.ModelViewSet):
    """CRUD completo para Géneros."""
    queryset         = Genero.objects.annotate(num_libros=Count('libros')).order_by('nombre')
    serializer_class = GeneroSerializer
    filter_backends  = [filters.SearchFilter]
    search_fields    = ['nombre']

    @action(detail=True, methods=['get'], url_path='libros')
    def libros_del_genero(self, request, pk=None):
        """Devuelve todos los libros de un género específico."""
        genero = self.get_object()
        libros = genero.libros.all()
        serializer = LibroResumenSerializer(
            libros, many=True, context={'request': request}
        )
        return Response({
            'genero': genero.nombre,
            'total' : libros.count(),
            'libros': serializer.data
        })


class LibroViewSet(viewsets.ModelViewSet):
    """CRUD completo para Libros."""
    queryset        = Libro.objects.select_related(
                          'autor', 'idioma'
                      ).prefetch_related('generos')
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields   = ['titulo', 'autor__nombre', 'generos__nombre']
    ordering_fields = ['titulo', 'fecha_pub', 'paginas']
    ordering        = ['titulo']

    def get_serializer_class(self):
        if self.action == 'list':
            return LibroResumenSerializer
        return LibroSerializer


# ── Custom API: Búsqueda avanzada ──────────────────────────────────────────────

class BusquedaAvanzadaAPIView(APIView):
    """
    Busca libros por múltiples criterios simultáneamente.

    Parámetros GET:
      - q          : texto libre (título, autor, descripción)
      - autor      : nombre del autor (parcial)
      - genero     : nombre del género (parcial)
      - idioma     : código de idioma (ej: spa)
      - año_desde  : año mínimo de publicación
      - año_hasta  : año máximo de publicación
      - paginas_min: páginas mínimas
      - paginas_max: páginas máximas

    Ejemplo:
      /api/buscar/?q=misterio&genero=policial&año_desde=2000
    """

    def get(self, request):
        queryset = Libro.objects.select_related(
            'autor', 'idioma'
        ).prefetch_related('generos')

        # Búsqueda de texto libre
        q = request.query_params.get('q', '').strip()
        if q:
            queryset = queryset.filter(
                Q(titulo__icontains=q)       |
                Q(autor__nombre__icontains=q) |
                Q(descripcion__icontains=q)
            )

        # Filtro por autor
        autor = request.query_params.get('autor', '').strip()
        if autor:
            queryset = queryset.filter(autor__nombre__icontains=autor)

        # Filtro por género
        genero = request.query_params.get('genero', '').strip()
        if genero:
            queryset = queryset.filter(generos__nombre__icontains=genero)

        # Filtro por idioma
        idioma = request.query_params.get('idioma', '').strip()
        if idioma:
            queryset = queryset.filter(idioma__codigo__icontains=idioma)

        # Rango de años
        año_desde = request.query_params.get('año_desde')
        año_hasta = request.query_params.get('año_hasta')
        if año_desde:
            queryset = queryset.filter(fecha_pub__year__gte=año_desde)
        if año_hasta:
            queryset = queryset.filter(fecha_pub__year__lte=año_hasta)

        # Rango de páginas
        paginas_min = request.query_params.get('paginas_min')
        paginas_max = request.query_params.get('paginas_max')
        if paginas_min:
            queryset = queryset.filter(paginas__gte=paginas_min)
        if paginas_max:
            queryset = queryset.filter(paginas__lte=paginas_max)

        queryset = queryset.distinct()

        serializer = LibroResumenSerializer(
            queryset, many=True, context={'request': request}
        )

        return Response({
            'total_resultados' : queryset.count(),
            'filtros_aplicados': {k: v for k, v in request.query_params.items()},
            'resultados'       : serializer.data
        }, status=status.HTTP_200_OK)


# ── Custom API: Estadísticas ───────────────────────────────────────────────────

class EstadisticasAPIView(APIView):
    """
    Estadísticas generales de la biblioteca.
    GET /api/estadisticas/
    """

    def get(self, request):
        from django.db.models import Avg, Sum

        stats = {
            'total_libros'    : Libro.objects.count(),
            'total_autores'   : Autor.objects.count(),
            'total_generos'   : Genero.objects.count(),
            'total_idiomas'   : Idioma.objects.count(),
            'promedio_paginas': round(
                Libro.objects.aggregate(Avg('paginas'))['paginas__avg'] or 0, 1
            ),
            'total_paginas'   : Libro.objects.aggregate(
                                    Sum('paginas'))['paginas__sum'] or 0,
            'top_generos'     : list(
                Genero.objects.annotate(total=Count('libros'))
                .order_by('-total')
                .values('nombre', 'total')[:5]
            ),
            'top_autores'     : list(
                Autor.objects.annotate(total=Count('libros'))
                .order_by('-total')
                .values('nombre', 'total')[:5]
            ),
        }

        return Response(stats, status=status.HTTP_200_OK)