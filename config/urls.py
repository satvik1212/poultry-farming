from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema')),
    
    # App URLs
    path('api/', include('apps.farms.urls')),
    path('api/', include('apps.orders.urls')),
    path('api/', include('apps.insurance.urls')),
    path('', include('apps.supply_chain.urls')),  # For tracking pages
]