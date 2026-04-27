from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.db import transaction
from .models import (
    BudgetType, DepartmentBudget, BudgetFreeze,
    ExpenseReport, ExpenseItem, BudgetTransaction
)
from .forms import (
    DepartmentBudgetForm, ExpenseReportForm, ExpenseItemForm,
    ExpenseReviewForm, BudgetAdjustmentForm
)
from .services import BudgetService, ExpenseService
from core.models import User


def is_financial_or_admin(user):
    """检查用户是否是财务人员或管理员"""
    return user.is_authenticated and (user.is_financial_staff or user.is_admin)


def can_manage_budget(user):
    """检查用户是否可以管理预算"""
    return user.is_authenticated and (user.is_admin or user.is_financial_staff)


@login_required
def budget_list(request):
    """预算列表"""
    department_filter = request.GET.get('department', '')
    year_filter = request.GET.get('year', '')
    type_filter = request.GET.get('type', '')
    
    budgets = DepartmentBudget.objects.all().order_by('-year', '-month')
    
    if department_filter:
        budgets = budgets.filter(department_id=department_filter)
    if year_filter:
        budgets = budgets.filter(year=int(year_filter))
    if type_filter:
        budgets = budgets.filter(budget_type_id=type_filter)
    
    paginator = Paginator(budgets, 20)
    page = request.GET.get('page')
    budgets = paginator.get_page(page)
    
    years = DepartmentBudget.objects.values_list('year', flat=True).distinct().order_by('-year')
    
    context = {
        'budgets': budgets,
        'years': list(years),
        'current_department': department_filter,
        'current_year': year_filter,
        'current_type': type_filter,
    }
    return render(request, 'budgets/budget_list.html', context)


@login_required
def budget_detail(request, pk):
    """预算详情"""
    budget = get_object_or_404(DepartmentBudget, pk=pk)
    
    freezes = BudgetFreeze.objects.filter(department_budget=budget).order_by('-created_at')
    transactions = BudgetTransaction.objects.filter(department_budget=budget).order_by('-created_at')
    
    context = {
        'budget': budget,
        'freezes': freezes,
        'transactions': transactions,
    }
    return render(request, 'budgets/budget_detail.html', context)


@login_required
@user_passes_test(can_manage_budget)
def budget_create(request):
    """创建预算"""
    if request.method == 'POST':
        form = DepartmentBudgetForm(request.POST)
        if form.is_valid():
            budget = form.save(commit=False)
            budget.used_amount = 0
            budget.frozen_amount = 0
            budget.remaining_amount = budget.total_amount
            budget.save()
            
            messages.success(request, _('预算创建成功'))
            return redirect('budgets:budget_detail', pk=budget.pk)
    else:
        form = DepartmentBudgetForm()
    
    context = {
        'form': form,
        'title': _('新增预算'),
    }
    return render(request, 'budgets/budget_form.html', context)


@login_required
@user_passes_test(can_manage_budget)
def budget_adjust(request, pk):
    """调整预算"""
    budget = get_object_or_404(DepartmentBudget, pk=pk)
    
    if request.method == 'POST':
        form = BudgetAdjustmentForm(request.POST)
        if form.is_valid():
            adjustment_type = form.cleaned_data['adjustment_type']
            amount = form.cleaned_data['amount']
            reason = form.cleaned_data['reason']
            
            old_total = budget.total_amount
            old_used = budget.used_amount
            old_frozen = budget.frozen_amount
            
            if adjustment_type == BudgetAdjustmentForm.INCREASE:
                budget.total_amount += amount
            else:
                if budget.total_amount - amount < budget.used_amount + budget.frozen_amount:
                    messages.error(request, _('预算调整后总额不能小于已使用+已冻结金额'))
                    return redirect('budgets:budget_detail', pk=pk)
                budget.total_amount -= amount
            
            budget.remaining_amount = budget.total_amount - budget.used_amount - budget.frozen_amount
            budget.save()
            
            BudgetTransaction.objects.create(
                department_budget=budget,
                transaction_type=BudgetTransaction.TransactionType.ADJUSTMENT,
                amount=amount if adjustment_type == BudgetAdjustmentForm.INCREASE else -amount,
                before_total=old_total,
                before_used=old_used,
                before_frozen=old_frozen,
                after_total=budget.total_amount,
                after_used=budget.used_amount,
                after_frozen=budget.frozen_amount,
                description=_('预算调整: {}').format(reason),
                operated_by=request.user
            )
            
            messages.success(request, _('预算调整成功'))
            return redirect('budgets:budget_detail', pk=pk)
    else:
        form = BudgetAdjustmentForm()
    
    context = {
        'form': form,
        'budget': budget,
        'title': _('调整预算'),
    }
    return render(request, 'budgets/budget_adjust.html', context)


@login_required
def freeze_list(request):
    """预算冻结列表"""
    status_filter = request.GET.get('status', '')
    
    freezes = BudgetFreeze.objects.all().order_by('-created_at')
    
    if status_filter:
        freezes = freezes.filter(status=status_filter)
    
    paginator = Paginator(freezes, 20)
    page = request.GET.get('page')
    freezes = paginator.get_page(page)
    
    context = {
        'freezes': freezes,
        'status_choices': BudgetFreeze.Status.choices,
        'current_status': status_filter,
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
@user_passes_test(can_manage_budget)
def freeze_release(request, pk):
    """释放冻结的预算"""
    freeze = get_object_or_404(BudgetFreeze, pk=pk)
    
    if freeze.status != BudgetFreeze.Status.FROZEN:
        messages.error(request, _('只有已冻结的预算可以释放'))
        return redirect('budgets:freeze_detail', pk=pk)
    
    if request.method == 'POST':
        reason = request.POST.get('reason', _('手动释放'))
        
        try:
            BudgetService.release_budget(freeze, user=request.user, reason=reason)
            messages.success(request, _('预算已释放'))
        except ValueError as e:
            messages.error(request, str(e))
        
        return redirect('budgets:freeze_detail', pk=pk)
    
    context = {
        'freeze': freeze,
        'title': _('释放预算冻结'),
    }
    return render(request, 'budgets/freeze_release.html', context)


@login_required
def expense_list(request):
    """报销单列表"""
    status_filter = request.GET.get('status', '')
    department_filter = request.GET.get('department', '')
    
    expenses = ExpenseReport.objects.all().order_by('-created_at')
    
    if status_filter:
        expenses = expenses.filter(status=status_filter)
    if department_filter:
        expenses = expenses.filter(department_id=department_filter)
    
    paginator = Paginator(expenses, 20)
    page = request.GET.get('page')
    expenses = paginator.get_page(page)
    
    context = {
        'expenses': expenses,
        'status_choices': ExpenseReport.Status.choices,
        'current_status': status_filter,
        'current_department': department_filter,
    }
    return render(request, 'budgets/expense_list.html', context)


@login_required
def expense_detail(request, pk):
    """报销单详情"""
    expense = get_object_or_404(ExpenseReport, pk=pk)
    items = expense.items.all()
    
    budget_check = None
    if expense.status == ExpenseReport.Status.DRAFT:
        budget_check = ExpenseService.check_budget_before_submit(expense)
    
    context = {
        'expense': expense,
        'items': items,
        'budget_check': budget_check,
    }
    return render(request, 'budgets/expense_detail.html', context)


@login_required
def expense_create(request):
    """创建报销单"""
    if request.method == 'POST':
        form = ExpenseReportForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.applicant = request.user
            if request.user.department:
                expense.department = request.user.department
            expense.status = ExpenseReport.Status.DRAFT
            expense.save()
            
            messages.success(request, _('报销单创建成功，请添加项目后提交'))
            return redirect('budgets:expense_detail', pk=expense.pk)
    else:
        form = ExpenseReportForm()
        if request.user.department:
            form.initial['department'] = request.user.department
    
    context = {
        'form': form,
        'title': _('新增报销单'),
    }
    return render(request, 'budgets/expense_form.html', context)


@login_required
def expense_add_item(request, pk):
    """添加报销项目"""
    expense = get_object_or_404(ExpenseReport, pk=pk)
    
    if expense.status != ExpenseReport.Status.DRAFT:
        messages.error(request, _('只能在草稿状态添加项目'))
        return redirect('budgets:expense_detail', pk=pk)
    
    if request.method == 'POST':
        form = ExpenseItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.expense_report = expense
            item.save()
            
            ExpenseService.calculate_total_amount(expense)
            
            messages.success(request, _('报销项目添加成功'))
            return redirect('budgets:expense_detail', pk=pk)
    else:
        form = ExpenseItemForm()
    
    context = {
        'form': form,
        'expense': expense,
        'title': _('添加报销项目'),
    }
    return render(request, 'budgets/expense_item_form.html', context)


@login_required
@transaction.atomic
def expense_submit(request, pk):
    """提交报销申请"""
    expense = get_object_or_404(ExpenseReport, pk=pk)
    
    if expense.status != ExpenseReport.Status.DRAFT:
        messages.error(request, _('只能提交草稿状态的报销单'))
        return redirect('budgets:expense_detail', pk=pk)
    
    if expense.total_amount <= 0:
        ExpenseService.calculate_total_amount(expense)
        if expense.total_amount <= 0:
            messages.error(request, _('报销单金额必须大于0，请添加报销项目'))
            return redirect('budgets:expense_detail', pk=pk)
    
    try:
        ExpenseService.submit_expense(expense, user=request.user)
        messages.success(request, _('报销单提交成功'))
    except ValueError as e:
        messages.error(request, str(e))
    
    return redirect('budgets:expense_detail', pk=pk)


@login_required
@user_passes_test(is_financial_or_admin)
def expense_approve(request, pk):
    """审批报销单"""
    expense = get_object_or_404(ExpenseReport, pk=pk)
    
    if expense.status != ExpenseReport.Status.PENDING:
        messages.error(request, _('只能审批待审核状态的报销单'))
        return redirect('budgets:expense_detail', pk=pk)
    
    if request.method == 'POST':
        form = ExpenseReviewForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            remarks = form.cleaned_data['remarks']
            
            try:
                if action == ExpenseReviewForm.APPROVE:
                    ExpenseService.approve_expense(
                        expense,
                        approved_by=request.user,
                        approval_remarks=remarks
                    )
                    messages.success(request, _('报销单已批准'))
                else:
                    ExpenseService.reject_expense(
                        expense,
                        rejected_by=request.user,
                        rejection_reason=remarks
                    )
                    messages.success(request, _('报销单已驳回'))
            except ValueError as e:
                messages.error(request, str(e))
            
            return redirect('budgets:expense_detail', pk=pk)
    else:
        form = ExpenseReviewForm()
    
    context = {
        'form': form,
        'expense': expense,
        'title': _('审批报销单'),
    }
    return render(request, 'budgets/expense_approve.html', context)


@login_required
@user_passes_test(is_financial_or_admin)
def expense_pay(request, pk):
    """确认付款"""
    expense = get_object_or_404(ExpenseReport, pk=pk)
    
    if expense.status != ExpenseReport.Status.APPROVED:
        messages.error(request, _('只能对已批准的报销单进行付款'))
        return redirect('budgets:expense_detail', pk=pk)
    
    if request.method == 'POST':
        try:
            ExpenseService.pay_expense(expense, paid_by=request.user)
            messages.success(request, _('付款已确认'))
        except ValueError as e:
            messages.error(request, str(e))
        
        return redirect('budgets:expense_detail', pk=pk)
    
    context = {
        'expense': expense,
        'title': _('确认付款'),
    }
    return render(request, 'budgets/expense_pay.html', context)


@login_required
def expense_cancel(request, pk):
    """取消报销单"""
    expense = get_object_or_404(ExpenseReport, pk=pk)
    
    if expense.status not in [ExpenseReport.Status.DRAFT, ExpenseReport.Status.PENDING]:
        messages.error(request, _('只能取消草稿或待审核状态的报销单'))
        return redirect('budgets:expense_detail', pk=pk)
    
    if request.method == 'POST':
        reason = request.POST.get('reason', _('用户取消'))
        
        try:
            ExpenseService.cancel_expense(expense, user=request.user)
            messages.success(request, _('报销单已取消'))
        except ValueError as e:
            messages.error(request, str(e))
        
        return redirect('budgets:expense_list')
    
    context = {
        'expense': expense,
        'title': _('取消报销单'),
    }
    return render(request, 'budgets/expense_cancel.html', context)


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


@login_required
def check_budget_available(request):
    """检查预算是否足够（AJAX接口）"""
    from django.http import JsonResponse
    
    department_id = request.GET.get('department')
    budget_type_id = request.GET.get('budget_type')
    amount = request.GET.get('amount', '0')
    
    try:
        amount = float(amount)
    except (ValueError, TypeError):
        return JsonResponse({'error': _('无效的金额')}, status=400)
    
    from core.models import Department
    from budgets.models import BudgetType
    
    try:
        department = Department.objects.get(id=department_id)
        budget_type = BudgetType.objects.get(id=budget_type_id)
    except (Department.DoesNotExist, BudgetType.DoesNotExist):
        return JsonResponse({'error': _('无效的部门或预算类型')}, status=400)
    
    check_result = BudgetService.check_available_budget(
        department=department,
        budget_type=budget_type,
        amount=amount
    )
    
    return JsonResponse({
        'available': check_result['available'],
        'reason': check_result.get('reason', ''),
        'available_amount': float(check_result.get('available_amount', 0)) if check_result.get('available_amount') else 0,
        'requested_amount': float(check_result.get('requested_amount', 0)) if check_result.get('requested_amount') else 0,
    })
