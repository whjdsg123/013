from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from .models import DepartmentBudget, BudgetFreeze, ExpenseReport, BudgetTransaction


@login_required
def budget_list(request):
    """预算列表"""
    budgets = DepartmentBudget.objects.all().order_by('-year', '-month')
    
    paginator = Paginator(budgets, 20)
    page = request.GET.get('page')
    budgets = paginator.get_page(page)
    
    context = {
        'budgets': budgets,
    }
    return render(request, 'budgets/budget_list.html', context)


@login_required
def budget_detail(request, pk):
    """预算详情"""
    budget = get_object_or_404(DepartmentBudget, pk=pk)
    
    freezes = BudgetFreeze.objects.filter(department_budget=budget).order_by('-created_at')[:10]
    transactions = BudgetTransaction.objects.filter(department_budget=budget).order_by('-created_at')[:10]
    
    context = {
        'budget': budget,
        'freezes': freezes,
        'transactions': transactions,
    }
    return render(request, 'budgets/budget_detail.html', context)


@login_required
def budget_create(request):
    """创建预算"""
    if request.method == 'POST':
        pass
    return render(request, 'budgets/budget_form.html')


@login_required
def freeze_list(request):
    """预算冻结列表"""
    freezes = BudgetFreeze.objects.all().order_by('-created_at')
    
    paginator = Paginator(freezes, 20)
    page = request.GET.get('page')
    freezes = paginator.get_page(page)
    
    context = {
        'freezes': freezes,
    }
    return render(request, 'budgets/freeze_list.html', context)


@login_required
def freeze_detail(request, pk):
    """预算冻结详情"""
    freeze = get_object_or_404(BudgetFreeze, pk=pk)
    context = {
        'freeze': freeze,
    }
    return render(request, 'budgets/freeze_detail.html', context)


@login_required
def expense_list(request):
    """报销单列表"""
    expenses = ExpenseReport.objects.all().order_by('-created_at')
    
    paginator = Paginator(expenses, 20)
    page = request.GET.get('page')
    expenses = paginator.get_page(page)
    
    context = {
        'expenses': expenses,
    }
    return render(request, 'budgets/expense_list.html', context)


@login_required
def expense_detail(request, pk):
    """报销单详情"""
    expense = get_object_or_404(ExpenseReport, pk=pk)
    context = {
        'expense': expense,
    }
    return render(request, 'budgets/expense_detail.html', context)


@login_required
def expense_create(request):
    """创建报销单"""
    if request.method == 'POST':
        pass
    return render(request, 'budgets/expense_form.html')


@login_required
def expense_approve(request, pk):
    """审批报销单"""
    expense = get_object_or_404(ExpenseReport, pk=pk)
    if request.method == 'POST':
        pass
    context = {
        'expense': expense,
    }
    return render(request, 'budgets/expense_approve.html', context)


@login_required
def transaction_list(request):
    """预算交易记录列表"""
    transactions = BudgetTransaction.objects.all().order_by('-created_at')
    
    paginator = Paginator(transactions, 20)
    page = request.GET.get('page')
    transactions = paginator.get_page(page)
    
    context = {
        'transactions': transactions,
    }
    return render(request, 'budgets/transaction_list.html', context)
