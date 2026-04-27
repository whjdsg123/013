from django.urls import path
from . import views

app_name = 'budgets'

urlpatterns = [
    path('', views.budget_list, name='budget_list'),
    path('<int:pk>/', views.budget_detail, name='budget_detail'),
    path('create/', views.budget_create, name='budget_create'),
    path('<int:pk>/adjust/', views.budget_adjust, name='budget_adjust'),
    
    path('freeze/', views.freeze_list, name='freeze_list'),
    path('freeze/<int:pk>/', views.freeze_detail, name='freeze_detail'),
    path('freeze/<int:pk>/release/', views.freeze_release, name='freeze_release'),
    
    path('expense/', views.expense_list, name='expense_list'),
    path('expense/<int:pk>/', views.expense_detail, name='expense_detail'),
    path('expense/create/', views.expense_create, name='expense_create'),
    path('expense/<int:pk>/add-item/', views.expense_add_item, name='expense_add_item'),
    path('expense/<int:pk>/submit/', views.expense_submit, name='expense_submit'),
    path('expense/<int:pk>/approve/', views.expense_approve, name='expense_approve'),
    path('expense/<int:pk>/pay/', views.expense_pay, name='expense_pay'),
    path('expense/<int:pk>/cancel/', views.expense_cancel, name='expense_cancel'),
    
    path('transactions/', views.transaction_list, name='transaction_list'),
    
    path('api/check-budget/', views.check_budget_available, name='check_budget'),
]
