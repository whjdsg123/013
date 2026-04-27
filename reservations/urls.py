from django.urls import path
from . import views

app_name = 'reservations'

urlpatterns = [
    path('', views.reservation_list, name='reservation_list'),
    path('<int:pk>/', views.reservation_detail, name='reservation_detail'),
    path('create/', views.reservation_create, name='reservation_create'),
    path('<int:pk>/edit/', views.reservation_edit, name='reservation_edit'),
    path('<int:pk>/submit/', views.reservation_submit, name='reservation_submit'),
    path('<int:pk>/cancel/', views.reservation_cancel, name='reservation_cancel'),
    path('<int:pk>/approve/', views.reservation_approve, name='reservation_approve'),
    path('<int:pk>/confirm/', views.reservation_confirm, name='reservation_confirm'),
    
    path('my/', views.my_reservations, name='my_reservations'),
    path('calendar/', views.reservation_calendar, name='reservation_calendar'),
    
    path('<int:pk>/qr-pickup/', views.qr_pickup, name='qr_pickup'),
    path('<int:pk>/qr-return/', views.qr_return, name='qr_return'),
    path('qr-scan/', views.qr_scan, name='qr_scan'),
    path('qr-scan/<int:pk>/', views.qr_scan_detail, name='qr_scan_detail'),
    
    path('conflicts/', views.conflict_list, name='conflict_list'),
    
    path('api/check-availability/', views.check_availability, name='check_availability'),
]
