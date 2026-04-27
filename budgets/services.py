from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from datetime import date
from .models import (
    BudgetType, DepartmentBudget, BudgetFreeze,
    ExpenseReport, ExpenseItem, BudgetTransaction
)
from core.models import Department, User


class BudgetService:
    """预算管理服务 - 实现预算管控和报销比对"""

    @staticmethod
    def create_budget(department, budget_type, period_type, year, month, total_amount, is_active=True):
        """创建部门预算"""
        if period_type == DepartmentBudget.PeriodType.MONTHLY and not month:
            raise ValueError(_('月度预算必须指定月份'))
        
        if period_type == DepartmentBudget.PeriodType.YEARLY:
            month = None
        
        budget = DepartmentBudget.objects.create(
            department=department,
            budget_type=budget_type,
            period_type=period_type,
            year=year,
            month=month,
            total_amount=total_amount,
            used_amount=0,
            frozen_amount=0,
            remaining_amount=total_amount,
            is_active=is_active
        )
        return budget

    @staticmethod
    def get_current_budget(department, budget_type, target_date=None):
        """获取指定日期的有效预算"""
        if target_date is None:
            target_date = date.today()
        
        yearly_budgets = DepartmentBudget.objects.filter(
            department=department,
            budget_type=budget_type,
            period_type=DepartmentBudget.PeriodType.YEARLY,
            year=target_date.year,
            is_active=True
        )
        
        monthly_budgets = DepartmentBudget.objects.filter(
            department=department,
            budget_type=budget_type,
            period_type=DepartmentBudget.PeriodType.MONTHLY,
            year=target_date.year,
            month=target_date.month,
            is_active=True
        )
        
        if monthly_budgets.exists():
            return monthly_budgets.first()
        return yearly_budgets.first()

    @staticmethod
    def check_available_budget(department, budget_type, amount, target_date=None):
        """检查预算是否足够"""
        budget = BudgetService.get_current_budget(department, budget_type, target_date)
        
        if not budget:
            return {'available': False, 'reason': _('未找到有效预算'), 'budget': None}
        
        available = budget.remaining_amount - budget.frozen_amount
        if available < amount:
            return {
                'available': False,
                'reason': _('预算不足。可用额度: {}, 申请额度: {}').format(available, amount),
                'budget': budget,
                'available_amount': available,
                'requested_amount': amount
            }
        
        return {
            'available': True,
            'budget': budget,
            'available_amount': available,
            'requested_amount': amount
        }

    @staticmethod
    @transaction.atomic
    def freeze_budget(department, budget_type, amount, reason, reference_type=None, reference_id=None, user=None):
        """冻结预算额度"""
        check_result = BudgetService.check_available_budget(department, budget_type, amount)
        
        if not check_result['available']:
            raise ValueError(check_result['reason'])
        
        budget = check_result['budget']
        
        old_used = budget.used_amount
        old_frozen = budget.frozen_amount
        old_total = budget.total_amount
        
        budget.frozen_amount += amount
        budget.save()
        
        freeze = BudgetFreeze.objects.create(
            department_budget=budget,
            amount=amount,
            reason=reason,
            reference_type=reference_type,
            reference_id=reference_id,
            status=BudgetFreeze.Status.FROZEN
        )
        
        BudgetTransaction.objects.create(
            department_budget=budget,
            transaction_type=BudgetTransaction.TransactionType.FREEZE,
            amount=amount,
            before_total=old_total,
            before_used=old_used,
            before_frozen=old_frozen,
            after_total=budget.total_amount,
            after_used=budget.used_amount,
            after_frozen=budget.frozen_amount,
            description=_('冻结预算: {}').format(reason),
            reference_type=reference_type,
            reference_id=reference_id,
            operated_by=user
        )
        
        return freeze

    @staticmethod
    @transaction.atomic
    def release_budget(freeze, user=None, reason=''):
        """释放冻结的预算"""
        if freeze.status != BudgetFreeze.Status.FROZEN:
            raise ValueError(_('只有已冻结的预算可以释放'))
        
        budget = freeze.department_budget
        
        old_used = budget.used_amount
        old_frozen = budget.frozen_amount
        old_total = budget.total_amount
        
        budget.frozen_amount -= freeze.amount
        budget.save()
        
        freeze.status = BudgetFreeze.Status.RELEASED
        freeze.released_at = timezone.now()
        freeze.released_by = user
        freeze.remarks = reason
        freeze.save()
        
        BudgetTransaction.objects.create(
            department_budget=budget,
            transaction_type=BudgetTransaction.TransactionType.RELEASE,
            amount=freeze.amount,
            before_total=old_total,
            before_used=old_used,
            before_frozen=old_frozen,
            after_total=budget.total_amount,
            after_used=budget.used_amount,
            after_frozen=budget.frozen_amount,
            description=_('释放预算: {}').format(reason or freeze.reason),
            reference_type=freeze.reference_type,
            reference_id=freeze.reference_id,
            operated_by=user
        )
        
        return freeze

    @staticmethod
    @transaction.atomic
    def consume_budget(freeze, user=None):
        """消费冻结的预算（报销审批通过后）"""
        if freeze.status != BudgetFreeze.Status.FROZEN:
            raise ValueError(_('只有已冻结的预算可以消费'))
        
        budget = freeze.department_budget
        
        old_used = budget.used_amount
        old_frozen = budget.frozen_amount
        old_total = budget.total_amount
        
        budget.used_amount += freeze.amount
        budget.frozen_amount -= freeze.amount
        budget.save()
        
        freeze.status = BudgetFreeze.Status.CONSUMED
        freeze.released_at = timezone.now()
        freeze.released_by = user
        freeze.save()
        
        BudgetTransaction.objects.create(
            department_budget=budget,
            transaction_type=BudgetTransaction.TransactionType.EXPENSE,
            amount=freeze.amount,
            before_total=old_total,
            before_used=old_used,
            before_frozen=old_frozen,
            after_total=budget.total_amount,
            after_used=budget.used_amount,
            after_frozen=budget.frozen_amount,
            description=_('消费预算: {}').format(freeze.reason),
            reference_type=freeze.reference_type,
            reference_id=freeze.reference_id,
            operated_by=user
        )
        
        return freeze


class ExpenseService:
    """报销管理服务 - 实现报销比对和超支检查"""

    @staticmethod
    @transaction.atomic
    def create_expense_report(applicant, department, budget_type, title, description='', vehicle=None, maintenance_record=None):
        """创建报销单"""
        expense = ExpenseReport.objects.create(
            title=title,
            description=description,
            applicant=applicant,
            department=department,
            budget_type=budget_type,
            total_amount=0,
            status=ExpenseReport.Status.DRAFT,
            vehicle=vehicle,
            maintenance_record=maintenance_record
        )
        return expense

    @staticmethod
    def add_expense_item(expense, name, unit_price, quantity=1, description='', date=None, invoice_no=''):
        """添加报销项目"""
        if expense.status != ExpenseReport.Status.DRAFT:
            raise ValueError(_('只能在草稿状态添加项目'))
        
        item = ExpenseItem.objects.create(
            expense_report=expense,
            name=name,
            description=description,
            date=date or timezone.now().date(),
            quantity=quantity,
            unit_price=unit_price,
            total_price=quantity * unit_price,
            invoice_no=invoice_no
        )
        
        return item

    @staticmethod
    def calculate_total_amount(expense):
        """计算报销单总金额"""
        from django.db.models import Sum
        total = expense.items.aggregate(Sum('total_price'))['total_price__sum'] or 0
        expense.total_amount = total
        expense.save()
        return total

    @staticmethod
    @transaction.atomic
    def submit_expense(expense, user=None):
        """提交报销申请"""
        if expense.status != ExpenseReport.Status.DRAFT:
            raise ValueError(_('只能提交草稿状态的报销单'))
        
        if expense.total_amount <= 0:
            ExpenseService.calculate_total_amount(expense)
            if expense.total_amount <= 0:
                raise ValueError(_('报销单金额必须大于0'))
        
        check_result = BudgetService.check_available_budget(
            expense.department,
            expense.budget_type,
            expense.total_amount
        )
        
        if not check_result['available']:
            raise ValueError(check_result['reason'])
        
        freeze = BudgetService.freeze_budget(
            department=expense.department,
            budget_type=expense.budget_type,
            amount=expense.total_amount,
            reason=_('报销单 {} 冻结预算').format(expense.title),
            reference_type='ExpenseReport',
            reference_id=expense.id,
            user=user or expense.applicant
        )
        
        expense.budget_freeze = freeze
        expense.status = ExpenseReport.Status.PENDING
        expense.submitted_at = timezone.now()
        expense.save()
        
        return expense

    @staticmethod
    @transaction.atomic
    def approve_expense(expense, approved_by, approval_remarks=''):
        """审批报销单（通过）"""
        if expense.status != ExpenseReport.Status.PENDING:
            raise ValueError(_('只能审批待审核状态的报销单'))
        
        if expense.budget_freeze:
            BudgetService.consume_budget(
                freeze=expense.budget_freeze,
                user=approved_by
            )
        
        expense.status = ExpenseReport.Status.APPROVED
        expense.approved_by = approved_by
        expense.approval_remarks = approval_remarks
        expense.approved_at = timezone.now()
        expense.save()
        
        return expense

    @staticmethod
    @transaction.atomic
    def reject_expense(expense, rejected_by, rejection_reason=''):
        """驳回报销单"""
        if expense.status != ExpenseReport.Status.PENDING:
            raise ValueError(_('只能驳回待审核状态的报销单'))
        
        if expense.budget_freeze:
            BudgetService.release_budget(
                freeze=expense.budget_freeze,
                user=rejected_by,
                reason=_('报销单被驳回，释放预算')
            )
        
        expense.status = ExpenseReport.Status.REJECTED
        expense.approved_by = rejected_by
        expense.approval_remarks = rejection_reason
        expense.approved_at = timezone.now()
        expense.save()
        
        return expense

    @staticmethod
    @transaction.atomic
    def pay_expense(expense, paid_by):
        """确认付款"""
        if expense.status != ExpenseReport.Status.APPROVED:
            raise ValueError(_('只能对已批准的报销单进行付款'))
        
        expense.status = ExpenseReport.Status.PAID
        expense.paid_by = paid_by
        expense.paid_at = timezone.now()
        expense.save()
        
        return expense

    @staticmethod
    def cancel_expense(expense, user=None):
        """取消报销单"""
        if expense.status not in [ExpenseReport.Status.DRAFT, ExpenseReport.Status.PENDING]:
            raise ValueError(_('只能取消草稿或待审核状态的报销单'))
        
        if expense.budget_freeze and expense.status == ExpenseReport.Status.PENDING:
            BudgetService.release_budget(
                freeze=expense.budget_freeze,
                user=user,
                reason=_('报销单被取消，释放预算')
            )
        
        expense.status = ExpenseReport.Status.CANCELLED
        expense.save()
        
        return expense

    @staticmethod
    def check_budget_before_submit(expense):
        """提交前检查预算"""
        if expense.total_amount <= 0:
            return {'valid': False, 'reason': _('报销单金额必须大于0')}
        
        check_result = BudgetService.check_available_budget(
            expense.department,
            expense.budget_type,
            expense.total_amount
        )
        
        return {
            'valid': check_result['available'],
            'reason': check_result.get('reason', ''),
            'budget': check_result.get('budget'),
            'available_amount': check_result.get('available_amount', 0),
            'requested_amount': check_result.get('requested_amount', 0)
        }
