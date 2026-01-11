from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    KecamatanViewSet, JenisBantuanViewSet,
    PenerimaBantuanViewSet, PhotoViewSet
)

router = DefaultRouter()
router.register(r'kecamatan', KecamatanViewSet, basename='kecamatan')
router.register(r'jenis-bantuan', JenisBantuanViewSet, basename='jenis-bantuan')
router.register(r'penerima-bantuan', PenerimaBantuanViewSet, basename='penerima-bantuan')
router.register(r'photos', PhotoViewSet, basename='photos')

urlpatterns = [
    path('', include(router.urls)),
]