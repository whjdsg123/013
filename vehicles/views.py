from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from .models import Vehicle, MaintenanceRecord, VehicleUsageRecord, VehicleScrap


@login_required
def vehicle_list(request):
    """车辆列表"""
    vehicles = Vehicle.objects.all().order_by('-created_at')
    
    paginator = Paginator(vehicles, 20)
    page = request.GET.get('page')
    vehicles = paginator.get_page(page)
    
    context = {
        'vehicles': vehicles,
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
def vehicle_create(request):
    """创建车辆"""
    if request.method == 'POST':
        pass
    return render(request, 'vehicles/vehicle_form.html')


@login_required
def vehicle_edit(request, pk):
    """编辑车辆"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    if request.method == 'POST':
        pass
    context = {
        'vehicle': vehicle,
    }
    return render(request, 'vehicles/vehicle_form.html', context)


@login_required
def vehicle_scrap(request, pk):
    """申请车辆报废"""
    vehicle = get_object_or_404(Vehicle, pk=pk)
    if request.method == 'POST':
        pass
    context = {
        'vehicle': vehicle,
    }
    return render(request, 'vehicles/vehicle_scrap.html', context)


@login_required
def maintenance_list(request):
    """维保记录列表"""
    records = MaintenanceRecord.objects.all().order_by('-created_at')
    
    paginator = Paginator(records, 20)
    page = request.GET.get('page')
    records = paginator.get_page(page)
    
    context = {
        'records': records,
    }
    return render(request, 'vehicles/maintenance_list.html', context)


@login_required
def maintenance_detail(request, pk):
    """维保记录详情"""
    record = get_object_or_404(MaintenanceRecord, pk=pk)
    context = {
        'record': record,
    }
    return render(request, 'vehicles/maintenance_detail.html', context)


@login_required
def maintenance_create(request):
    """创建维保记录"""
    if request.method == 'POST':
        pass
    return render(request, 'vehicles/maintenance_form.html')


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
def scrap_list(request):
    """报废申请列表"""
    records = VehicleScrap.objects.all().order_by('-created_at')
    
    paginator = Paginator(records, 20)
    page = request.GET.get('page')
    records = paginator.get_page(page)
    
    context = {
        'records': records,
    }
    return render(request, 'vehicles/scrap_list.html', context)
