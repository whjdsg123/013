from django.urls import path
from . import views

app_name = 'vehicles'

urlpatterns = [
    path('', views.vehicle_list, name='vehicle_list'),
    path('<int:pk>/', views.vehicle_detail, name='vehicle_detail'),
    path('create/', views.vehicle_create, name='vehicle_create'),
    path('<int:pk>/edit/', views.vehicle_edit, name='vehicle_edit'),
    path('<int:pk>/activate/', views.vehicle_activate, name='vehicle_activate'),
    path('<int:pk>/scrap/', views.vehicle_scrap, name='vehicle_scrap'),
    
    path('maintenance/', views.maintenance_list, name='maintenance_list'),
    path('maintenance/<int:pk>/', views.maintenance_detail, name='maintenance_detail'),
    path('maintenance/create/', views.maintenance_create, name='maintenance_create'),
    path('maintenance/<int:pk>/start/', views.maintenance_start, name='maintenance_start'),
    path('maintenance/<int:pk>/complete/', views.maintenance_complete, name='maintenance_complete'),
    
    path('usage/', views.usage_list, name='usage_list'),
    path('usage/<int:pk>/', views.usage_detail, name='usage_detail'),
    path('vehicle/<int:pk>/start-usage/', views.usage_start, name='usage_start'),
    path('usage/<int:pk>/end/', views.usage_end, name='usage_end'),
    
    path('scrap/', views.scrap_list, name='scrap_list'),
    path('scrap/<int:pk>/', views.scrap_detail, name='scrap_detail'),
    path('scrap/<int:pk>/approve/', views.scrap_approve, name='scrap_approve'),
]
