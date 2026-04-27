from django.urls import path
from . import views

app_name = 'budgets'

urlpatterns = [
    path('', views.budget_list, name='budget_list'),
    path('<int:pk>/', views.budget_detail, name='budget_detail'),
    path('create/', views.budget_create, name='budget_create'),
    
    path('freeze/', views.freeze_list, name='freeze_list'),
    path('freeze/<int:pk>/', views.freeze_detail, name='freeze_detail'),
    
    path('expense/', views.expense_list, name='expense_list'),
    path('expense/<int:pk>/', views.expense_detail, name='expense_detail'),
    path('expense/create/', views.expense_create, name='expense_create'),
    path('expense/<int:pk>/approve/', views.expense_approve, name='expense_approve'),
    
    path('transactions/', views.transaction_list, name='transaction_list'),
]
