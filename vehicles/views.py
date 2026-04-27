from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.db import transaction
from .models import Vehicle, MaintenanceRecord, VehicleUsageRecord, VehicleScrap
from .forms import (
    VehicleForm, MaintenanceRecordForm, MaintenanceItemForm,
    VehicleUsageEndForm, VehicleScrapForm, VehicleStatusChangeForm
)
from .services import VehicleService
from core.models import User


def is_vehicle_manager_or_admin(user):
    """检查用户是否是车管员或管理员"""
    return user.is_authenticated and (user.is_vehicle_manager or user.is_admin)


def is_driver_or_admin(user):
    """检查用户是否是司机或管理员"""
    return user.is_authenticated and (user.is_driver or user.is_admin)


@login_required
def vehicle_list(request):
    """车辆列表"""
    status_filter = request.GET.get('status', '')
    department_filter = request.GET.get('department', '')
    
    vehicles = Vehicle.objects.all().order_by('-created_at')
    
    if status_filter:
        vehicles = vehicles.filter(status=status_filter)
    if department_filter:
        vehicles = vehicles.filter(department_id=department_filter)
    
    paginator = Paginator(vehicles, 20)
    page = request.GET.get('page')
    vehicles = paginator.get_page(page)
    
    context = {
        'vehicles': vehicles,
        'status_choices': Vehicle.Status.choices,
        'current_status': status_filter,
        'current_department': department_filter,
    }
    return render(request, 'vehicles/vehicle_list.html', context)


@login_required
def vehicle_detail(request, pk):
    """车辆详情"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    
    maintenance_records = MaintenanceRecord.objects.filter(vehicle=vehicle).order_by('-created_at')[:10]
    usage_records = VehicleUsageRecord.objects.filter(vehicle=vehicle).order_by('-created_at')[:10]
    
    context = {
        'vehicle': vehicle,
        'maintenance_records': maintenance_records,
        'usage_records': usage_records,
    }
    return render(request, 'vehicles/vehicle_detail.html', context)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def vehicle_create(request):
    """创建车辆"""
    if request.method == 'POST':
        form = VehicleForm(request.POST, request.FILES)
        if form.is_valid():
            vehicle = form.save(commit=False)
            vehicle.status = Vehicle.Status.DRAFT
            vehicle.save()
            
            messages.success(request, _('车辆创建成功，请激活后使用'))
            return redirect('vehicles:vehicle_detail', pk=vehicle.pk)
    else:
        form = VehicleForm()
    
    context = {
        'form': form,
        'title': _('新增车辆'),
    }
    return render(request, 'vehicles/vehicle_form.html', context)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def vehicle_edit(request, pk):
    """编辑车辆"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    
    if request.method == 'POST':
        form = VehicleForm(request.POST, request.FILES, instance=vehicle)
        if form.is_valid():
            form.save()
            messages.success(request, _('车辆信息更新成功'))
            return redirect('vehicles:vehicle_detail', pk=vehicle.pk)
    else:
        form = VehicleForm(instance=vehicle)
    
    context = {
        'form': form,
        'vehicle': vehicle,
        'title': _('编辑车辆'),
    }
    return render(request, 'vehicles/vehicle_form.html', context)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def vehicle_activate(request, pk):
    """激活车辆"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    
    if vehicle.status != Vehicle.Status.DRAFT:
        messages.error(request, _('只能激活待建档状态的车辆'))
        return redirect('vehicles:vehicle_detail', pk=vehicle.pk)
    
    if request.method == 'POST':
        form = VehicleStatusChangeForm(request.POST)
        if form.is_valid():
            try:
                VehicleService.activate_vehicle(vehicle, activated_by=request.user)
                messages.success(request, _('车辆激活成功'))
            except ValueError as e:
                messages.error(request, str(e))
            return redirect('vehicles:vehicle_detail', pk=vehicle.pk)
    else:
        form = VehicleStatusChangeForm()
    
    context = {
        'form': form,
        'vehicle': vehicle,
        'title': _('激活车辆'),
    }
    return render(request, 'vehicles/vehicle_status_change.html', context)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def vehicle_scrap(request, pk):
    """申请车辆报废"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    
    if vehicle.status == Vehicle.Status.SCRAPPED:
        messages.error(request, _('车辆已报废'))
        return redirect('vehicles:vehicle_detail', pk=vehicle.pk)
    
    if vehicle.status == Vehicle.Status.IN_USE:
        messages.error(request, _('车辆正在使用中，不能申请报废'))
        return redirect('vehicles:vehicle_detail', pk=vehicle.pk)
    
    existing_scrap = VehicleScrap.objects.filter(
        vehicle=vehicle,
        status__in=[VehicleScrap.Status.PENDING, VehicleScrap.Status.APPROVED]
    ).first()
    
    if existing_scrap:
        messages.warning(request, _('该车辆已有报废申请'))
        return redirect('vehicles:scrap_detail', pk=existing_scrap.pk)
    
    if request.method == 'POST':
        form = VehicleScrapForm(request.POST)
        if form.is_valid():
            try:
                scrap = VehicleService.request_scrap(
                    vehicle,
                    scrap_reason=form.cleaned_data['scrap_reason'],
                    requested_by=request.user
                )
                messages.success(request, _('报废申请提交成功'))
                return redirect('vehicles:scrap_detail', pk=scrap.pk)
            except ValueError as e:
                messages.error(request, str(e))
    else:
        form = VehicleScrapForm()
    
    context = {
        'form': form,
        'vehicle': vehicle,
        'title': _('申请报废'),
    }
    return render(request, 'vehicles/vehicle_scrap.html', context)


@login_required
def scrap_list(request):
    """报废申请列表"""
    status_filter = request.GET.get('status', '')
    
    records = VehicleScrap.objects.all().order_by('-created_at')
    
    if status_filter:
        records = records.filter(status=status_filter)
    
    paginator = Paginator(records, 20)
    page = request.GET.get('page')
    records = paginator.get_page(page)
    
    context = {
        'records': records,
        'status_choices': VehicleScrap.Status.choices,
        'current_status': status_filter,
    }
    return render(request, 'vehicles/scrap_list.html', context)


@login_required
def scrap_detail(request, pk):
    """报废申请详情"""
    scrap = get_object_or_404(VehicleScrap, pk=pk)
    
    context = {
        'scrap': scrap,
    }
    return render(request, 'vehicles/scrap_detail.html', context)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def scrap_approve(request, pk):
    """批准报废申请"""
    scrap = get_object_or_404(VehicleScrap, pk=pk)
    
    if scrap.status != VehicleScrap.Status.PENDING:
        messages.error(request, _('只能审批待审核状态的报废申请'))
        return redirect('vehicles:scrap_detail', pk=pk)
    
    if request.method == 'POST':
        form = VehicleScrapForm(request.POST, instance=scrap)
        if form.is_valid():
            try:
                VehicleService.approve_scrap(
                    scrap,
                    approved_by=request.user,
                    scrap_value=form.cleaned_data.get('scrap_value', 0),
                    scrap_provider=form.cleaned_data.get('scrap_provider', '')
                )
                messages.success(request, _('报废申请已批准'))
                return redirect('vehicles:scrap_detail', pk=pk)
            except ValueError as e:
                messages.error(request, str(e))
    else:
        form = VehicleScrapForm(instance=scrap)
    
    context = {
        'form': form,
        'scrap': scrap,
        'title': _('批准报废申请'),
    }
    return render(request, 'vehicles/scrap_approve.html', context)


@login_required
def maintenance_list(request):
    """维保记录列表"""
    type_filter = request.GET.get('type', '')
    status_filter = request.GET.get('status', '')
    
    records = MaintenanceRecord.objects.all().order_by('-created_at')
    
    if type_filter:
        records = records.filter(type=type_filter)
    if status_filter:
        records = records.filter(status=status_filter)
    
    paginator = Paginator(records, 20)
    page = request.GET.get('page')
    records = paginator.get_page(page)
    
    context = {
        'records': records,
        'type_choices': MaintenanceRecord.Type.choices,
        'status_choices': MaintenanceRecord.Status.choices,
        'current_type': type_filter,
        'current_status': status_filter,
    }
    return render(request, 'vehicles/maintenance_list.html', context)


@login_required
def maintenance_detail(request, pk):
    """维保记录详情"""
    record = get_object_or_404(MaintenanceRecord, pk=pk)
    items = record.items.all()
    
    context = {
        'record': record,
        'items': items,
    }
    return render(request, 'vehicles/maintenance_detail.html', context)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def maintenance_create(request):
    """创建维保记录"""
    if request.method == 'POST':
        form = MaintenanceRecordForm(request.POST)
        if form.is_valid():
            maintenance = form.save(commit=False)
            maintenance.created_by = request.user
            maintenance.status = MaintenanceRecord.Status.PENDING
            maintenance.save()
            
            messages.success(request, _('维保记录创建成功'))
            return redirect('vehicles:maintenance_detail', pk=maintenance.pk)
    else:
        form = MaintenanceRecordForm()
    
    context = {
        'form': form,
        'title': _('新增维保记录'),
    }
    return render(request, 'vehicles/maintenance_form.html', context)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def maintenance_start(request, pk):
    """开始维保"""
    record = get_object_or_404(MaintenanceRecord, pk=pk)
    vehicle = record.vehicle
    
    if vehicle.status not in [Vehicle.Status.AVAILABLE, Vehicle.Status.IN_USE]:
        messages.error(request, _('车辆当前状态不允许开始维保'))
        return redirect('vehicles:maintenance_detail', pk=pk)
    
    if request.method == 'POST':
        try:
            VehicleService.start_maintenance(
                vehicle,
                maintenance_type=record.type,
                title=record.title,
                description=record.description,
                scheduled_date=record.scheduled_date,
                created_by=request.user
            )
            record.status = MaintenanceRecord.Status.IN_PROGRESS
            record.mileage_at_service = vehicle.current_mileage
            record.save()
            
            messages.success(request, _('维保已开始'))
            return redirect('vehicles:maintenance_detail', pk=pk)
        except ValueError as e:
            messages.error(request, str(e))
    
    context = {
        'record': record,
        'vehicle': vehicle,
        'title': _('开始维保'),
    }
    return render(request, 'vehicles/maintenance_start.html', context)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def maintenance_complete(request, pk):
    """完成维保"""
    record = get_object_or_404(MaintenanceRecord, pk=pk)
    
    if record.status == MaintenanceRecord.Status.COMPLETED:
        messages.error(request, _('该维保已完成'))
        return redirect('vehicles:maintenance_detail', pk=pk)
    
    if request.method == 'POST':
        actual_cost = request.POST.get('actual_cost', 0)
        next_service_mileage = request.POST.get('next_service_mileage')
        next_service_date = request.POST.get('next_service_date')
        
        try:
            VehicleService.complete_maintenance(
                record,
                actual_cost=float(actual_cost) if actual_cost else 0,
                next_service_mileage=int(next_service_mileage) if next_service_mileage else None,
                next_service_date=next_service_date if next_service_date else None,
                completed_by=request.user
            )
            messages.success(request, _('维保已完成'))
            return redirect('vehicles:maintenance_detail', pk=pk)
        except ValueError as e:
            messages.error(request, str(e))
    
    context = {
        'record': record,
        'title': _('完成维保'),
    }
    return render(request, 'vehicles/maintenance_complete.html', context)


@login_required
def usage_list(request):
    """使用记录列表"""
    records = VehicleUsageRecord.objects.all().order_by('-created_at')
    
    paginator = Paginator(records, 20)
    page = request.GET.get('page')
    records = paginator.get_page(page)
    
    context = {
        'records': records,
    }
    return render(request, 'vehicles/usage_list.html', context)


@login_required
def usage_detail(request, pk):
    """使用记录详情"""
    record = get_object_or_404(VehicleUsageRecord, pk=pk)
    
    context = {
        'record': record,
    }
    return render(request, 'vehicles/usage_detail.html', context)


@login_required
@user_passes_test(is_driver_or_admin)
def usage_start(request, pk):
    """开始使用车辆"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    
    if not vehicle.is_available:
        messages.error(request, _('车辆当前不可用'))
        return redirect('vehicles:vehicle_detail', pk=pk)
    
    if request.method == 'POST':
        purpose = request.POST.get('purpose', '')
        destination = request.POST.get('destination', '')
        
        try:
            usage_record = VehicleService.start_usage(
                vehicle,
                driver=request.user if request.user.is_driver else None,
                user=request.user,
                purpose=purpose,
                department=request.user.department
            )
            messages.success(request, _('开始使用车辆'))
            return redirect('vehicles:usage_detail', pk=usage_record.pk)
        except ValueError as e:
            messages.error(request, str(e))
    
    context = {
        'vehicle': vehicle,
        'title': _('开始使用车辆'),
    }
    return render(request, 'vehicles/usage_start.html', context)


@login_required
@user_passes_test(is_driver_or_admin)
def usage_end(request, pk):
    """结束使用车辆"""
    usage_record = get_object_or_404(VehicleUsageRecord, pk=pk)
    
    if usage_record.end_time:
        messages.error(request, _('该使用记录已结束'))
        return redirect('vehicles:usage_detail', pk=pk)
    
    if request.method == 'POST':
        form = VehicleUsageEndForm(request.POST)
        if form.is_valid():
            try:
                VehicleService.end_usage(
                    usage_record,
                    end_mileage=form.cleaned_data['end_mileage'],
                    remarks=form.cleaned_data.get('remarks', '')
                )
                messages.success(request, _('使用记录已结束'))
                return redirect('vehicles:usage_detail', pk=pk)
            except ValueError as e:
                messages.error(request, str(e))
    else:
        form = VehicleUsageEndForm()
    
    context = {
        'form': form,
        'record': usage_record,
        'title': _('结束使用车辆'),
    }
    return render(request, 'vehicles/usage_end.html', context)
