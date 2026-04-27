from django.urls import path
from . import views

app_name = 'reservations'

urlpatterns = [
    path('', views.reservation_list, name='reservation_list'),
    path('<int:pk>/', views.reservation_detail, name='reservation_detail'),
    path('create/', views.reservation_create, name='reservation_create'),
    path('<int:pk>/edit/', views.reservation_edit, name='reservation_edit'),
    path('<int:pk>/cancel/', views.reservation_cancel, name='reservation_cancel'),
    path('<int:pk>/approve/', views.reservation_approve, name='reservation_approve'),
    
    path('my/', views.my_reservations, name='my_reservations'),
    path('calendar/', views.reservation_calendar, name='reservation_calendar'),
    
    path('qr-scan/', views.qr_scan, name='qr_scan'),
    path('qr-scan/<int:pk>/', views.qr_scan_detail, name='qr_scan_detail'),
    
    path('conflicts/', views.conflict_list, name='conflict_list'),
]
