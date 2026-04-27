from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import (
    Violation, ViolationType, ViolationReview,
    Accident, AccidentReview, Responsibility
)
from .forms import (
    ViolationForm, ViolationReviewForm,
    AccidentForm, AccidentReviewForm,
    ResponsibilityForm, AccidentResolveForm,
    DuplicateCheckForm
)
from .services import ViolationService, AccidentService
from vehicles.models import Vehicle
from core.models import User


@login_required
def violation_list(request):
    """违章记录列表"""
    status_filter = request.GET.get('status', '')
    vehicle_filter = request.GET.get('vehicle', '')
    is_duplicate = request.GET.get('is_duplicate', '')
    
    violations = Violation.objects.all().order_by('-violation_date')
    
    if status_filter:
        violations = violations.filter(status=status_filter)
    if vehicle_filter:
        violations = violations.filter(vehicle_id=vehicle_filter)
    if is_duplicate == 'true':
        violations = violations.filter(is_duplicate=True)
    elif is_duplicate == 'false':
        violations = violations.filter(is_duplicate=False)
    
    paginator = Paginator(violations, 20)
    page = request.GET.get('page')
    violations = paginator.get_page(page)
    
    vehicles = Vehicle.objects.filter(is_active=True)
    status_choices = Violation.Status.choices
    
    context = {
        'violations': violations,
        'vehicles': vehicles,
        'status_choices': status_choices,
        'selected_status': status_filter,
        'selected_vehicle': vehicle_filter,
        'selected_is_duplicate': is_duplicate,
    }
    return render(request, 'violations/violation_list.html', context)


@login_required
def violation_detail(request, pk):
    """违章记录详情"""
    violation = get_object_or_404(Violation, pk=pk)
    reviews = violation.reviews.all().order_by('-created_at')
    duplicates = []
    
    if violation.is_duplicate and violation.duplicate_of:
        duplicates = [violation.duplicate_of]
        duplicates.extend(violation.duplicate_of.duplicates.all())
    else:
        duplicates = violation.duplicates.all()
    
    can_submit = violation.status == Violation.Status.DRAFT
    can_review = violation.status == Violation.Status.PENDING and (request.user.is_staff or request.user.has_perm('violations.can_review'))
    can_mark_paid = violation.status == Violation.Status.APPROVED
    
    context = {
        'violation': violation,
        'reviews': reviews,
        'duplicates': duplicates,
        'can_submit': can_submit,
        'can_review': can_review,
        'can_mark_paid': can_mark_paid,
    }
    return render(request, 'violations/violation_detail.html', context)


@login_required
def violation_create(request):
    """创建违章记录"""
    if request.method == 'POST':
        form = ViolationForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                violation = ViolationService.create_violation(
                    vehicle=form.cleaned_data['vehicle'],
                    violation_date=form.cleaned_data['violation_date'],
                    violation_location=form.cleaned_data['violation_location'],
                    violation_description=form.cleaned_data['violation_description'],
                    driver=form.cleaned_data.get('driver'),
                    submitter=request.user,
                    violation_type=form.cleaned_data.get('violation_type'),
                    fine_amount=form.cleaned_data['fine_amount'] or 0,
                    points=form.cleaned_data['points'] or 0,
                    evidence_image=form.cleaned_data.get('evidence_image'),
                    ticket_image=form.cleaned_data.get('ticket_image')
                )
                
                messages.success(request, _('违章记录创建成功！'))
                return redirect('violations:violation_detail', pk=violation.pk)
            except Exception as e:
                messages.error(request, _('创建失败：{}').format(str(e)))
    else:
        form = ViolationForm()
    
    context = {
        'form': form,
        'title': _('新增违章记录'),
    }
    return render(request, 'violations/violation_form.html', context)


@login_required
@require_POST
def violation_submit(request, pk):
    """提交违章记录供审核"""
    violation = get_object_or_404(Violation, pk=pk)
    
    if violation.status != Violation.Status.DRAFT:
        messages.error(request, _('只能提交草稿状态的违章记录'))
        return redirect('violations:violation_detail', pk=pk)
    
    try:
        ViolationService.submit_violation(violation, submitter=request.user)
        
        if violation.is_duplicate:
            messages.warning(request, _('违章记录已提交，但检测到可能存在重复记录'))
        else:
            messages.success(request, _('违章记录已提交审核'))
        
        return redirect('violations:violation_detail', pk=pk)
    except Exception as e:
        messages.error(request, _('提交失败：{}').format(str(e)))
        return redirect('violations:violation_detail', pk=pk)


@login_required
def violation_review(request, pk):
    """审核违章记录"""
    violation = get_object_or_404(Violation, pk=pk)
    
    if violation.status != Violation.Status.PENDING:
        messages.error(request, _('只能审核待审核状态的违章记录'))
        return redirect('violations:violation_detail', pk=pk)
    
    if request.method == 'POST':
        form = ViolationReviewForm(request.POST)
        if form.is_valid():
            try:
                action = form.cleaned_data['action']
                remarks = form.cleaned_data['remarks']
                
                if action == ViolationReviewForm.APPROVE:
                    ViolationService.approve_violation(violation, reviewer=request.user, remarks=remarks)
                    messages.success(request, _('违章记录审核通过'))
                else:
                    ViolationService.reject_violation(violation, reviewer=request.user, remarks=remarks)
                    messages.success(request, _('违章记录已驳回'))
                
                return redirect('violations:violation_detail', pk=pk)
            except Exception as e:
                messages.error(request, _('审核失败：{}').format(str(e)))
    else:
        form = ViolationReviewForm()
    
    context = {
        'form': form,
        'violation': violation,
    }
    return render(request, 'violations/violation_review.html', context)


@login_required
@require_POST
def violation_mark_paid(request, pk):
    """标记违章已处理"""
    violation = get_object_or_404(Violation, pk=pk)
    
    if violation.status != Violation.Status.APPROVED:
        messages.error(request, _('只能将已通过的违章标记为已处理'))
        return redirect('violations:violation_detail', pk=pk)
    
    try:
        ViolationService.mark_violation_paid(violation, paid_by=request.user)
        messages.success(request, _('违章已标记为已处理'))
    except Exception as e:
        messages.error(request, _('操作失败：{}').format(str(e)))
    
    return redirect('violations:violation_detail', pk=pk)


@login_required
def check_duplicate_ajax(request):
    """AJAX查重接口"""
    if request.method == 'POST':
        form = DuplicateCheckForm(request.POST)
        if form.is_valid():
            duplicates = ViolationService.find_duplicates(
                vehicle=form.cleaned_data['vehicle'],
                violation_date=form.cleaned_data['violation_date'],
                violation_location=form.cleaned_data['violation_location'],
                violation_description=form.cleaned_data['violation_description']
            )
            
            result = {
                'has_duplicate': len(duplicates) > 0,
                'duplicates': [
                    {
                        'id': dup.id,
                        'violation_date': dup.violation_date.strftime('%Y-%m-%d %H:%M'),
                        'violation_location': dup.violation_location,
                        'violation_description': dup.violation_description,
                        'status': dup.get_status_display(),
                    }
                    for dup in duplicates
                ]
            }
            return JsonResponse(result)
    
    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def accident_list(request):
    """事故记录列表"""
    status_filter = request.GET.get('status', '')
    vehicle_filter = request.GET.get('vehicle', '')
    severity_filter = request.GET.get('severity', '')
    
    accidents = Accident.objects.all().order_by('-accident_date')
    
    if status_filter:
        accidents = accidents.filter(status=status_filter)
    if vehicle_filter:
        accidents = accidents.filter(vehicle_id=vehicle_filter)
    if severity_filter:
        accidents = accidents.filter(severity=severity_filter)
    
    paginator = Paginator(accidents, 20)
    page = request.GET.get('page')
    accidents = paginator.get_page(page)
    
    vehicles = Vehicle.objects.filter(is_active=True)
    status_choices = Accident.Status.choices
    severity_choices = Accident.Severity.choices
    
    context = {
        'accidents': accidents,
        'vehicles': vehicles,
        'status_choices': status_choices,
        'severity_choices': severity_choices,
        'selected_status': status_filter,
        'selected_vehicle': vehicle_filter,
        'selected_severity': severity_filter,
    }
    return render(request, 'violations/accident_list.html', context)


@login_required
def accident_detail(request, pk):
    """事故记录详情"""
    accident = get_object_or_404(Accident, pk=pk)
    reviews = accident.reviews.all().order_by('-created_at')
    responsibilities = accident.responsibilities.all()
    
    can_submit = accident.status == Accident.Status.DRAFT
    can_review = accident.status == Accident.Status.PENDING and (request.user.is_staff or request.user.has_perm('violations.can_review'))
    can_resolve = accident.status == Accident.Status.APPROVED
    
    context = {
        'accident': accident,
        'reviews': reviews,
        'responsibilities': responsibilities,
        'can_submit': can_submit,
        'can_review': can_review,
        'can_resolve': can_resolve,
    }
    return render(request, 'violations/accident_detail.html', context)


@login_required
def accident_create(request):
    """创建事故记录"""
    if request.method == 'POST':
        form = AccidentForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                accident = AccidentService.create_accident(
                    vehicle=form.cleaned_data['vehicle'],
                    accident_date=form.cleaned_data['accident_date'],
                    accident_location=form.cleaned_data['accident_location'],
                    accident_description=form.cleaned_data['accident_description'],
                    severity=form.cleaned_data['severity'],
                    driver=form.cleaned_data.get('driver'),
                    submitter=request.user,
                    other_party_info=form.cleaned_data.get('other_party_info', ''),
                    witness_info=form.cleaned_data.get('witness_info', ''),
                    vehicle_damage=form.cleaned_data.get('vehicle_damage', ''),
                    personal_injury=form.cleaned_data.get('personal_injury', ''),
                    property_damage=form.cleaned_data.get('property_damage', ''),
                    estimated_loss=form.cleaned_data['estimated_loss'] or 0,
                    police_report_no=form.cleaned_data.get('police_report_no', ''),
                    insurance_claim_no=form.cleaned_data.get('insurance_claim_no', '')
                )
                
                messages.success(request, _('事故记录创建成功！'))
                return redirect('violations:accident_detail', pk=accident.pk)
            except Exception as e:
                messages.error(request, _('创建失败：{}').format(str(e)))
    else:
        form = AccidentForm()
    
    context = {
        'form': form,
        'title': _('新增事故记录'),
    }
    return render(request, 'violations/accident_form.html', context)


@login_required
@require_POST
def accident_submit(request, pk):
    """提交事故记录供审核"""
    accident = get_object_or_404(Accident, pk=pk)
    
    if accident.status != Accident.Status.DRAFT:
        messages.error(request, _('只能提交草稿状态的事故记录'))
        return redirect('violations:accident_detail', pk=pk)
    
    try:
        AccidentService.submit_accident(accident, submitter=request.user)
        messages.success(request, _('事故记录已提交审核'))
        return redirect('violations:accident_detail', pk=pk)
    except Exception as e:
        messages.error(request, _('提交失败：{}').format(str(e)))
        return redirect('violations:accident_detail', pk=pk)


@login_required
def accident_review(request, pk):
    """审核事故记录"""
    accident = get_object_or_404(Accident, pk=pk)
    
    if accident.status != Accident.Status.PENDING:
        messages.error(request, _('只能审核待审核状态的事故记录'))
        return redirect('violations:accident_detail', pk=pk)
    
    if request.method == 'POST':
        form = AccidentReviewForm(request.POST)
        if form.is_valid():
            try:
                action = form.cleaned_data['action']
                remarks = form.cleaned_data['remarks']
                
                if action == AccidentReviewForm.APPROVE:
                    AccidentService.approve_accident(accident, reviewer=request.user, remarks=remarks)
                    messages.success(request, _('事故记录审核通过'))
                else:
                    AccidentService.reject_accident(accident, reviewer=request.user, remarks=remarks)
                    messages.success(request, _('事故记录已驳回'))
                
                return redirect('violations:accident_detail', pk=pk)
            except Exception as e:
                messages.error(request, _('审核失败：{}').format(str(e)))
    else:
        form = AccidentReviewForm()
    
    context = {
        'form': form,
        'accident': accident,
    }
    return render(request, 'violations/accident_review.html', context)


@login_required
def accident_resolve(request, pk):
    """标记事故已处理"""
    accident = get_object_or_404(Accident, pk=pk)
    
    if accident.status != Accident.Status.APPROVED:
        messages.error(request, _('只能将已通过的事故标记为已处理'))
        return redirect('violations:accident_detail', pk=pk)
    
    if request.method == 'POST':
        form = AccidentResolveForm(request.POST)
        if form.is_valid():
            try:
                AccidentService.mark_accident_resolved(
                    accident,
                    resolved_by=request.user,
                    actual_loss=form.cleaned_data['actual_loss'],
                    insurance_claim=form.cleaned_data.get('insurance_claim', 0),
                    remarks=form.cleaned_data.get('remarks', '')
                )
                messages.success(request, _('事故已标记为已处理'))
                return redirect('violations:accident_detail', pk=pk)
            except Exception as e:
                messages.error(request, _('操作失败：{}').format(str(e)))
    else:
        form = AccidentResolveForm(initial={
            'actual_loss': accident.estimated_loss,
            'insurance_claim': accident.insurance_claim,
        })
    
    context = {
        'form': form,
        'accident': accident,
    }
    return render(request, 'violations/accident_resolve.html', context)


@login_required
def responsibility_create(request, accident_pk):
    """添加责任认定"""
    accident = get_object_or_404(Accident, pk=accident_pk)
    
    if request.method == 'POST':
        form = ResponsibilityForm(request.POST)
        if form.is_valid():
            try:
                responsibility = AccidentService.add_responsibility(
                    accident=accident,
                    party_type=form.cleaned_data['party_type'],
                    party_name=form.cleaned_data['party_name'],
                    responsibility_level=form.cleaned_data['responsibility_level'],
                    responsibility_percentage=form.cleaned_data.get('responsibility_percentage', 0),
                    amount=form.cleaned_data.get('amount', 0),
                    remarks=form.cleaned_data.get('remarks', '')
                )
                messages.success(request, _('责任认定添加成功'))
                return redirect('violations:accident_detail', pk=accident.pk)
            except Exception as e:
                messages.error(request, _('添加失败：{}').format(str(e)))
    else:
        form = ResponsibilityForm()
    
    context = {
        'form': form,
        'accident': accident,
    }
    return render(request, 'violations/responsibility_form.html', context)


@login_required
def responsibility_edit(request, pk):
    """编辑责任认定"""
    responsibility = get_object_or_404(Responsibility, pk=pk)
    accident = responsibility.accident
    
    if request.method == 'POST':
        form = ResponsibilityForm(request.POST, instance=responsibility)
        if form.is_valid():
            form.save()
            messages.success(request, _('责任认定更新成功'))
            return redirect('violations:accident_detail', pk=accident.pk)
    else:
        form = ResponsibilityForm(instance=responsibility)
    
    context = {
        'form': form,
        'accident': accident,
        'responsibility': responsibility,
    }
    return render(request, 'violations/responsibility_form.html', context)


@login_required
@require_POST
def responsibility_delete(request, pk):
    """删除责任认定"""
    responsibility = get_object_or_404(Responsibility, pk=pk)
    accident_pk = responsibility.accident.pk
    
    responsibility.delete()
    messages.success(request, _('责任认定已删除'))
    
    return redirect('violations:accident_detail', pk=accident_pk)
