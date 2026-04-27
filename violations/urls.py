from django.urls import path
from . import views

app_name = 'violations'

urlpatterns = [
    path('violation/', views.violation_list, name='violation_list'),
    path('violation/<int:pk>/', views.violation_detail, name='violation_detail'),
    path('violation/create/', views.violation_create, name='violation_create'),
    path('violation/<int:pk>/submit/', views.violation_submit, name='violation_submit'),
    path('violation/<int:pk>/review/', views.violation_review, name='violation_review'),
    path('violation/<int:pk>/mark_paid/', views.violation_mark_paid, name='violation_mark_paid'),
    path('violation/check_duplicate/', views.check_duplicate_ajax, name='check_duplicate'),
    
    path('accident/', views.accident_list, name='accident_list'),
    path('accident/<int:pk>/', views.accident_detail, name='accident_detail'),
    path('accident/create/', views.accident_create, name='accident_create'),
    path('accident/<int:pk>/submit/', views.accident_submit, name='accident_submit'),
    path('accident/<int:pk>/review/', views.accident_review, name='accident_review'),
    path('accident/<int:pk>/resolve/', views.accident_resolve, name='accident_resolve'),
    
    path('accident/<int:accident_pk>/responsibility/create/', views.responsibility_create, name='responsibility_create'),
    path('responsibility/<int:pk>/edit/', views.responsibility_edit, name='responsibility_edit'),
    path('responsibility/<int:pk>/delete/', views.responsibility_delete, name='responsibility_delete'),
]
