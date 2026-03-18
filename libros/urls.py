from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AutorViewSet, GeneroViewSet, LibroViewSet,
    BusquedaAvanzadaAPIView, EstadisticasAPIView
)

router = DefaultRouter()
router.register(r'autores', AutorViewSet, basename='autor')
router.register(r'generos', GeneroViewSet, basename='genero')
router.register(r'libros',  LibroViewSet,  basename='libro')

urlpatterns = [
    path('', include(router.urls)),

    # Custom APIs
    path('buscar/',       BusquedaAvanzadaAPIView.as_view(), name='busqueda-avanzada'),
    path('estadisticas/', EstadisticasAPIView.as_view(),     name='estadisticas'),
]