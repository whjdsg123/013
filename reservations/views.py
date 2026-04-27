from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from .models import (
    VehicleReservation, ReservationPriorityRule,
    QRCodeScanRecord, ReservationLog, ReservationConflict
)
from .forms import (
    VehicleReservationForm, ReservationReviewForm,
    QRCodePickupForm, QRCodeReturnForm,
    ReservationCancelForm, ReservationConfirmForm
)
from .services import (
    ReservationService, QRCodeService, MileageService
)
from vehicles.models import Vehicle
from core.models import User


def is_vehicle_manager_or_admin(user):
    """检查用户是否是车管员或管理员"""
    return user.is_authenticated and (user.is_vehicle_manager or user.is_admin)


@login_required
def reservation_list(request):
    """预约列表"""
    status_filter = request.GET.get('status', '')
    vehicle_filter = request.GET.get('vehicle', '')
    
    reservations = VehicleReservation.objects.all().order_by('-created_at')
    
    if status_filter:
        reservations = reservations.filter(status=status_filter)
    if vehicle_filter:
        reservations = reservations.filter(vehicle_id=vehicle_filter)
    
    paginator = Paginator(reservations, 20)
    page = request.GET.get('page')
    reservations = paginator.get_page(page)
    
    vehicles = Vehicle.objects.filter(status=Vehicle.Status.AVAILABLE)
    
    context = {
        'reservations': reservations,
        'vehicles': vehicles,
        'status_choices': VehicleReservation.Status.choices,
        'current_status': status_filter,
        'current_vehicle': vehicle_filter,
    }
    return render(request, 'reservations/reservation_list.html', context)


@login_required
def reservation_detail(request, pk):
    """预约详情"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    qr_scans = QRCodeScanRecord.objects.filter(reservation=reservation).order_by('scanned_at')
    logs = ReservationLog.objects.filter(reservation=reservation).order_by('-created_at')
    
    can_pickup = False
    can_return = False
    
    if reservation.status in [VehicleReservation.Status.CONFIRMED, VehicleReservation.Status.APPROVED]:
        validate_result = QRCodeService.validate_scan(reservation, request.user)
        can_pickup = validate_result.get('valid', False)
    
    if reservation.status == VehicleReservation.Status.IN_PROGRESS:
        validate_result = QRCodeService.validate_scan(reservation, request.user)
        can_return = validate_result.get('valid', False)
    
    context = {
        'reservation': reservation,
        'qr_scans': qr_scans,
        'logs': logs,
        'can_pickup': can_pickup,
        'can_return': can_return,
    }
    return render(request, 'reservations/reservation_detail.html', context)


@login_required
def reservation_create(request):
    """创建预约"""
    if request.method == 'POST':
        form = VehicleReservationForm(request.POST, user=request.user)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.requester = request.user
            
            if request.user.department:
                reservation.department = request.user.department
            if request.user.position_level:
                reservation.position_level = request.user.position_level
                reservation.priority = request.user.position_level.priority
            
            reservation.status = VehicleReservation.Status.DRAFT
            reservation.save()
            
            messages.success(request, _('预约创建成功'))
            return redirect('reservations:reservation_detail', pk=reservation.pk)
    else:
        form = VehicleReservationForm(user=request.user)
    
    context = {
        'form': form,
        'title': _('新增预约'),
    }
    return render(request, 'reservations/reservation_form.html', context)


@login_required
def reservation_edit(request, pk):
    """编辑预约"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    if reservation.status not in [VehicleReservation.Status.DRAFT, VehicleReservation.Status.PENDING]:
        messages.error(request, _('只能编辑草稿或待审核状态的预约'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if reservation.requester != request.user and not request.user.is_admin:
        messages.error(request, _('只能编辑自己创建的预约'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if request.method == 'POST':
        form = VehicleReservationForm(request.POST, user=request.user, instance=reservation)
        if form.is_valid():
            reservation = form.save()
            messages.success(request, _('预约更新成功'))
            return redirect('reservations:reservation_detail', pk=reservation.pk)
    else:
        form = VehicleReservationForm(user=request.user, instance=reservation)
    
    context = {
        'form': form,
        'reservation': reservation,
        'title': _('编辑预约'),
    }
    return render(request, 'reservations/reservation_form.html', context)


@login_required
@transaction.atomic
def reservation_submit(request, pk):
    """提交预约申请"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    if reservation.status != VehicleReservation.Status.DRAFT:
        messages.error(request, _('只能提交草稿状态的预约'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if reservation.requester != request.user and not request.user.is_admin:
        messages.error(request, _('只能提交自己创建的预约'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    try:
        ReservationService.submit_reservation(reservation, submitter=request.user)
        messages.success(request, _('预约申请提交成功'))
    except ValueError as e:
        messages.error(request, str(e))
    
    return redirect('reservations:reservation_detail', pk=pk)


@login_required
@user_passes_test(is_vehicle_manager_or_admin)
def reservation_approve(request, pk):
    """审批预约"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    if reservation.status != VehicleReservation.Status.PENDING:
        messages.error(request, _('只能审批待审核状态的预约'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if request.method == 'POST':
        form = ReservationReviewForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            remarks = form.cleaned_data['remarks']
            
            try:
                if action == ReservationReviewForm.APPROVE:
                    ReservationService.approve_reservation(
                        reservation,
                        approver=request.user,
                        remarks=remarks
                    )
                    messages.success(request, _('预约已批准'))
                else:
                    ReservationService.reject_reservation(
                        reservation,
                        approver=request.user,
                        remarks=remarks
                    )
                    messages.success(request, _('预约已驳回'))
            except ValueError as e:
                messages.error(request, str(e))
            
            return redirect('reservations:reservation_detail', pk=pk)
    else:
        form = ReservationReviewForm()
    
    context = {
        'form': form,
        'reservation': reservation,
        'title': _('审批预约'),
    }
    return render(request, 'reservations/reservation_approve.html', context)


@login_required
def reservation_confirm(request, pk):
    """确认预约（用户确认用车）"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    if reservation.status != VehicleReservation.Status.APPROVED:
        messages.error(request, _('只能确认已批准状态的预约'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if reservation.requester != request.user and request.user != reservation.driver:
        messages.error(request, _('只能确认自己的预约'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if request.method == 'POST':
        form = ReservationConfirmForm(request.POST)
        if form.is_valid():
            try:
                ReservationService.confirm_reservation(reservation, confirmer=request.user)
                messages.success(request, _('预约已确认'))
            except ValueError as e:
                messages.error(request, str(e))
            
            return redirect('reservations:reservation_detail', pk=pk)
    else:
        form = ReservationConfirmForm()
    
    context = {
        'form': form,
        'reservation': reservation,
        'title': _('确认预约'),
    }
    return render(request, 'reservations/reservation_confirm.html', context)


@login_required
def reservation_cancel(request, pk):
    """取消预约"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    if reservation.status in [VehicleReservation.Status.IN_PROGRESS, VehicleReservation.Status.COMPLETED]:
        messages.error(request, _('使用中或已完成的预约不能取消'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if reservation.requester != request.user and not request.user.is_admin:
        messages.error(request, _('只能取消自己创建的预约'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if request.method == 'POST':
        form = ReservationCancelForm(request.POST)
        if form.is_valid():
            try:
                ReservationService.cancel_reservation(
                    reservation,
                    canceller=request.user,
                    reason=form.cleaned_data['reason']
                )
                messages.success(request, _('预约已取消'))
            except ValueError as e:
                messages.error(request, str(e))
            
            return redirect('reservations:my_reservations')
    else:
        form = ReservationCancelForm()
    
    context = {
        'form': form,
        'reservation': reservation,
        'title': _('取消预约'),
    }
    return render(request, 'reservations/reservation_cancel.html', context)


@login_required
def my_reservations(request):
    """我的预约"""
    status_filter = request.GET.get('status', '')
    
    reservations = VehicleReservation.objects.filter(requester=request.user).order_by('-created_at')
    
    if status_filter:
        reservations = reservations.filter(status=status_filter)
    
    paginator = Paginator(reservations, 20)
    page = request.GET.get('page')
    reservations = paginator.get_page(page)
    
    context = {
        'reservations': reservations,
        'status_choices': VehicleReservation.Status.choices,
        'current_status': status_filter,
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
@transaction.atomic
def qr_pickup(request, pk):
    """扫码取车"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    if reservation.status not in [VehicleReservation.Status.CONFIRMED, VehicleReservation.Status.APPROVED]:
        messages.error(request, _('预约状态不允许取车'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    validate_result = QRCodeService.validate_scan(reservation, request.user)
    if not validate_result.get('valid', False):
        messages.error(request, validate_result.get('reason', _('您没有权限取车')))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if request.method == 'POST':
        form = QRCodePickupForm(request.POST)
        if form.is_valid():
            try:
                vehicle = reservation.vehicle
                
                mileage = form.cleaned_data['mileage']
                fuel_level = form.cleaned_data.get('fuel_level')
                location = form.cleaned_data.get('location', '')
                
                validate_mileage = MileageService.validate_mileage(vehicle, mileage)
                if not validate_mileage.get('valid', True):
                    messages.error(request, validate_mileage.get('reason', _('里程数据无效')))
                    return redirect('reservations:qr_pickup', pk=pk)
                
                QRCodeService.scan_pickup(
                    reservation,
                    user=request.user,
                    mileage=mileage,
                    fuel_level=fuel_level,
                    location=location
                )
                
                messages.success(request, _('取车成功'))
                return redirect('reservations:reservation_detail', pk=pk)
            except ValueError as e:
                messages.error(request, str(e))
    else:
        form = QRCodePickupForm()
        if reservation.vehicle:
            form.initial['mileage'] = reservation.vehicle.current_mileage
    
    context = {
        'form': form,
        'reservation': reservation,
        'vehicle': reservation.vehicle,
        'title': _('扫码取车'),
    }
    return render(request, 'reservations/qr_pickup.html', context)


@login_required
@transaction.atomic
def qr_return(request, pk):
    """扫码还车"""
    reservation = get_object_or_404(VehicleReservation, pk=pk)
    
    if reservation.status != VehicleReservation.Status.IN_PROGRESS:
        messages.error(request, _('预约不在使用中，不能还车'))
        return redirect('reservations:reservation_detail', pk=pk)
    
    validate_result = QRCodeService.validate_scan(reservation, request.user)
    if not validate_result.get('valid', False):
        messages.error(request, validate_result.get('reason', _('您没有权限还车')))
        return redirect('reservations:reservation_detail', pk=pk)
    
    if request.method == 'POST':
        form = QRCodeReturnForm(request.POST)
        if form.is_valid():
            try:
                end_mileage = form.cleaned_data['end_mileage']
                end_fuel = form.cleaned_data.get('end_fuel')
                location = form.cleaned_data.get('location', '')
                remarks = form.cleaned_data.get('remarks', '')
                
                if reservation.start_mileage:
                    validate_mileage = MileageService.validate_mileage(reservation.vehicle, end_mileage)
                    if not validate_mileage.get('valid', True):
                        if end_mileage < reservation.start_mileage:
                            messages.error(request, _('结束里程不能小于开始里程'))
                            return redirect('reservations:qr_return', pk=pk)
                
                QRCodeService.scan_return(
                    reservation,
                    user=request.user,
                    end_mileage=end_mileage,
                    end_fuel=end_fuel,
                    location=location,
                    remarks=remarks
                )
                
                messages.success(request, _('还车成功'))
                return redirect('reservations:reservation_detail', pk=pk)
            except ValueError as e:
                messages.error(request, str(e))
    else:
        form = QRCodeReturnForm()
    
    context = {
        'form': form,
        'reservation': reservation,
        'vehicle': reservation.vehicle,
        'title': _('扫码还车'),
    }
    return render(request, 'reservations/qr_return.html', context)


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
@user_passes_test(is_vehicle_manager_or_admin)
def conflict_list(request):
    """预约冲突列表"""
    resolved_filter = request.GET.get('resolved', '')
    
    conflicts = ReservationConflict.objects.all().order_by('-created_at')
    
    if resolved_filter == 'resolved':
        conflicts = conflicts.filter(resolved=True)
    elif resolved_filter == 'unresolved':
        conflicts = conflicts.filter(resolved=False)
    
    paginator = Paginator(conflicts, 20)
    page = request.GET.get('page')
    conflicts = paginator.get_page(page)
    
    context = {
        'conflicts': conflicts,
        'current_resolved': resolved_filter,
    }
    return render(request, 'reservations/conflict_list.html', context)


@login_required
def check_availability(request):
    """检查车辆可用性（AJAX接口）"""
    vehicle_id = request.GET.get('vehicle')
    start_time = request.GET.get('start_time')
    end_time = request.GET.get('end_time')
    
    from datetime import datetime
    from django.utils.dateparse import parse_datetime
    
    try:
        vehicle = Vehicle.objects.get(id=vehicle_id)
        start = parse_datetime(start_time)
        end = parse_datetime(end_time)
    except (Vehicle.DoesNotExist, ValueError, TypeError):
        return JsonResponse({
            'available': False,
            'reason': _('无效的参数')
        }, status=400)
    
    conflict_check = ReservationService.check_time_conflict(vehicle, start, end)
    
    return JsonResponse({
        'available': not conflict_check.get('has_conflict', False),
        'reason': conflict_check.get('reason', ''),
        'conflicting_reservation': {
            'id': conflict_check['conflicting_reservation'].id,
            'start_time': conflict_check['conflicting_reservation'].start_time.isoformat(),
            'end_time': conflict_check['conflicting_reservation'].end_time.isoformat(),
        } if conflict_check.get('conflicting_reservation') else None
    })
