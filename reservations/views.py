from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from .models import VehicleReservation, QRCodeScanRecord, ReservationConflict


@login_required
def reservation_list(request):
    """预约列表"""
    reservations = VehicleReservation.objects.all().order_by('-created_at')
    
    paginator = Paginator(reservations, 20)
    page = request.GET.get('page')
    reservations = paginator.get_page(page)
    
    context = {
        'reservations': reservations,
    }
    return render(request, 'reservations/reservation_list.html', context)


@login_required
def reservation_detail(request, pk):
    """预约详情"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    qr_scans = QRCodeScanRecord.objects.filter(reservation=reservation).order_by('scanned_at')
    
    context = {
        'reservation': reservation,
        'qr_scans': qr_scans,
    }
    return render(request, 'reservations/reservation_detail.html', context)


@login_required
def reservation_create(request):
    """创建预约"""
    if request.method == 'POST':
        pass
    return render(request, 'reservations/reservation_form.html')


@login_required
def reservation_edit(request, pk):
    """编辑预约"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    if request.method == 'POST':
        pass
    context = {
        'reservation': reservation,
    }
    return render(request, 'reservations/reservation_form.html', context)


@login_required
def reservation_cancel(request, pk):
    """取消预约"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    if request.method == 'POST':
        pass
    context = {
        'reservation': reservation,
    }
    return render(request, 'reservations/reservation_cancel.html', context)


@login_required
def reservation_approve(request, pk):
    """审批预约"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    if request.method == 'POST':
        pass
    context = {
        'reservation': reservation,
    }
    return render(request, 'reservations/reservation_approve.html', context)


@login_required
def my_reservations(request):
    """我的预约"""
    reservations = VehicleReservation.objects.filter(requester=request.user).order_by('-created_at')
    
    paginator = Paginator(reservations, 20)
    page = request.GET.get('page')
    reservations = paginator.get_page(page)
    
    context = {
        'reservations': reservations,
    }
    return render(request, 'reservations/my_reservations.html', context)


@login_required
def reservation_calendar(request):
    """预约日历视图"""
    reservations = VehicleReservation.objects.filter(
        status__in=[
            VehicleReservation.Status.APPROVED,
            VehicleReservation.Status.CONFIRMED,
            VehicleReservation.Status.IN_PROGRESS
        ]
    ).order_by('start_time')
    
    context = {
        'reservations': reservations,
    }
    return render(request, 'reservations/reservation_calendar.html', context)


@login_required
def qr_scan(request):
    """扫码记录列表"""
    scans = QRCodeScanRecord.objects.all().order_by('-scanned_at')
    
    paginator = Paginator(scans, 20)
    page = request.GET.get('page')
    scans = paginator.get_page(page)
    
    context = {
        'scans': scans,
    }
    return render(request, 'reservations/qr_scan_list.html', context)


@login_required
def qr_scan_detail(request, pk):
    """扫码记录详情"""
    scan = get_object_or_404(QRCodeScanRecord, pk=pk)
    context = {
        'scan': scan,
    }
    return render(request, 'reservations/qr_scan_detail.html', context)


@login_required
def conflict_list(request):
    """预约冲突列表"""
    conflicts = ReservationConflict.objects.all().order_by('-created_at')
    
    paginator = Paginator(conflicts, 20)
    page = request.GET.get('page')
    conflicts = paginator.get_page(page)
    
    context = {
        'conflicts': conflicts,
    }
    return render(request, 'reservations/conflict_list.html', context)
