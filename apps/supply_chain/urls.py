from django.urls import path
from . import views

urlpatterns = [
    path('track/<uuid:batch_id>/', views.track_batch_web, name='track_batch_web'),
    path('api/track/<uuid:batch_id>/', views.track_batch, name='track_batch_api'),
]