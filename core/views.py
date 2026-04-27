from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.db.models import Count, Sum, Q
from datetime import date, timedelta
from .models import User, Department, PositionLevel
from .forms import UserProfileForm
from vehicles.models import Vehicle, MaintenanceRecord
from reservations.models import VehicleReservation
from violations.models import Violation, Accident
from budgets.models import DepartmentBudget, ExpenseReport
from notifications.models import Notification, Reminder


def home(request):
    """首页"""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    return render(request, 'core/home.html')


@login_required
def dashboard(request):
    """仪表板"""
    today = date.today()
    thirty_days_later = today + timedelta(days=30)
    seven_days_later = today + timedelta(days=7)
    
    vehicle_stats = {
        'total': Vehicle.objects.count(),
        'available': Vehicle.objects.filter(status=Vehicle.Status.AVAILABLE).count(),
        'in_use': Vehicle.objects.filter(status=Vehicle.Status.IN_USE).count(),
        'maintenance': Vehicle.objects.filter(status=Vehicle.Status.MAINTENANCE).count(),
        'reserved': Vehicle.objects.filter(status=Vehicle.Status.RESERVED).count(),
        'scrapped': Vehicle.objects.filter(status=Vehicle.Status.SCRAPPED).count(),
        'draft': Vehicle.objects.filter(status=Vehicle.Status.DRAFT).count(),
    }
    
    reservation_stats = {
        'pending': VehicleReservation.objects.filter(
            status=VehicleReservation.Status.PENDING
        ).count(),
        'approved': VehicleReservation.objects.filter(
            status=VehicleReservation.Status.APPROVED
        ).count(),
        'in_progress': VehicleReservation.objects.filter(
            status=VehicleReservation.Status.IN_PROGRESS
        ).count(),
        'today': VehicleReservation.objects.filter(
            start_time__date=today
        ).count(),
        'my_pending': VehicleReservation.objects.filter(
            requester=request.user,
            status=VehicleReservation.Status.PENDING
        ).count(),
        'my_approved': VehicleReservation.objects.filter(
            requester=request.user,
            status__in=[VehicleReservation.Status.APPROVED, VehicleReservation.Status.CONFIRMED]
        ).count(),
    }
    
    violation_stats = {
        'pending_violation': Violation.objects.filter(
            status=Violation.Status.PENDING
        ).count(),
        'pending_accident': Accident.objects.filter(
            status=Accident.Status.PENDING
        ).count(),
        'duplicate': Violation.objects.filter(
            is_duplicate=True
        ).count(),
        'total_violation': Violation.objects.count(),
        'total_accident': Accident.objects.count(),
    }
    
    notification_stats = {
        'unread': Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).count(),
        'pending_reminders': Reminder.objects.filter(
            assignee=request.user,
            status__in=[Reminder.Status.PENDING, Reminder.Status.IN_PROGRESS]
        ).count(),
        'overdue_reminders': Reminder.objects.filter(
            assignee=request.user,
            status=Reminder.Status.OVERDUE
        ).count(),
    }
    
    upcoming_expirations = {
        'inspection_soon': Vehicle.objects.filter(
            inspection_expiry__gte=today,
            inspection_expiry__lte=thirty_days_later
        ).order_by('inspection_expiry')[:5],
        'insurance_soon': Vehicle.objects.filter(
            insurance_expiry__gte=today,
            insurance_expiry__lte=thirty_days_later
        ).order_by('insurance_expiry')[:5],
        'maintenance_due': MaintenanceRecord.objects.filter(
            status__in=[MaintenanceRecord.Status.PENDING, MaintenanceRecord.Status.IN_PROGRESS],
            scheduled_date__gte=today,
            scheduled_date__lte=seven_days_later
        ).order_by('scheduled_date')[:5],
    }
    
    recent_reservations = VehicleReservation.objects.filter(
        requester=request.user
    ).select_related('vehicle', 'driver').order_by('-created_at')[:5]
    
    recent_violations = Violation.objects.filter(
        Q(driver=request.user) | Q(submitter=request.user)
    ).select_related('vehicle').order_by('-created_at')[:5]
    
    recent_accidents = Accident.objects.filter(
        Q(driver=request.user) | Q(submitter=request.user)
    ).select_related('vehicle').order_by('-created_at')[:5]
    
    budget_overview = []
    if request.user.department:
        department_budgets = DepartmentBudget.objects.filter(
            department=request.user.department,
            is_active=True,
            year=today.year
        ).select_related('budget_type')
        
        for budget in department_budgets:
            usage_percent = 0
            if budget.total_amount > 0:
                usage_percent = round(((budget.used_amount + budget.frozen_amount) / budget.total_amount) * 100, 1)
            
            budget_overview.append({
                'type': budget.budget_type,
                'total': budget.total_amount,
                'used': budget.used_amount,
                'frozen': budget.frozen_amount,
                'remaining': budget.remaining_amount,
                'usage_percent': usage_percent,
            })
    
    pending_expenses = ExpenseReport.objects.filter(
        applicant=request.user,
        status__in=[ExpenseReport.Status.DRAFT, ExpenseReport.Status.PENDING]
    ).count()
    
    context = {
        'user': request.user,
        'today': today,
        'vehicle_stats': vehicle_stats,
        'reservation_stats': reservation_stats,
        'violation_stats': violation_stats,
        'notification_stats': notification_stats,
        'upcoming_expirations': upcoming_expirations,
        'recent_reservations': recent_reservations,
        'recent_violations': recent_violations,
        'recent_accidents': recent_accidents,
        'budget_overview': budget_overview,
        'pending_expenses': pending_expenses,
        'Vehicle_Status': Vehicle.Status,
        'Reservation_Status': VehicleReservation.Status,
        'Violation_Status': Violation.Status,
        'Accident_Status': Accident.Status,
    }
    return render(request, 'core/dashboard.html', context)


@login_required
def profile(request):
    """用户个人资料"""
    context = {
        'user': request.user,
    }
    return render(request, 'core/profile.html', context)


@login_required
def profile_edit(request):
    """编辑用户个人资料"""
    user = request.user
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, _('个人资料更新成功！'))
            return redirect('core:profile')
    else:
        form = UserProfileForm(instance=user)
    
    context = {
        'form': form,
    }
    return render(request, 'core/profile_edit.html', context)
