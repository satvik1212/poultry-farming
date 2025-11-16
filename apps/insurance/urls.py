from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import InsuranceClaimViewSet

router = DefaultRouter()
router.register("claims", InsuranceClaimViewSet, basename="insurance-claims")

urlpatterns = router.urls
