from django.urls import path
from . import views

app_name = 'violations'

urlpatterns = [
    path('violation/', views.violation_list, name='violation_list'),
    path('violation/<int:pk>/', views.violation_detail, name='violation_detail'),
    path('violation/create/', views.violation_create, name='violation_create'),
    path('violation/<int:pk>/review/', views.violation_review, name='violation_review'),
    
    path('accident/', views.accident_list, name='accident_list'),
    path('accident/<int:pk>/', views.accident_detail, name='accident_detail'),
    path('accident/create/', views.accident_create, name='accident_create'),
    path('accident/<int:pk>/review/', views.accident_review, name='accident_review'),
]
