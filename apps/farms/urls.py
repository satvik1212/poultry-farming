from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FarmViewSet, BatchViewSet, StockUpdateViewSet

router = DefaultRouter()
router.register("farms", FarmViewSet, basename="farm")
router.register("batches", BatchViewSet, basename="batch")
router.register("stock-updates", StockUpdateViewSet, basename="stockupdate")

urlpatterns = router.urls
