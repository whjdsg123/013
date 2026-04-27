from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.core.paginator import Paginator
from .models import Violation, Accident


@login_required
def violation_list(request):
    """违章记录列表"""
    violations = Violation.objects.all().order_by('-violation_date')
    
    paginator = Paginator(violations, 20)
    page = request.GET.get('page')
    violations = paginator.get_page(page)
    
    context = {
        'violations': violations,
    }
    return render(request, 'violations/violation_list.html', context)


@login_required
def violation_detail(request, pk):
    """违章记录详情"""
    violation = get_object_or_404(Violation, pk=pk)
    context = {
        'violation': violation,
    }
    return render(request, 'violations/violation_detail.html', context)


@login_required
def violation_create(request):
    """创建违章记录"""
    if request.method == 'POST':
        pass
    return render(request, 'violations/violation_form.html')


@login_required
def violation_review(request, pk):
    """审核违章记录"""
    violation = get_object_or_404(Violation, pk=pk)
    if request.method == 'POST':
        pass
    context = {
        'violation': violation,
    }
    return render(request, 'violations/violation_review.html', context)


@login_required
def accident_list(request):
    """事故记录列表"""
    accidents = Accident.objects.all().order_by('-accident_date')
    
    paginator = Paginator(accidents, 20)
    page = request.GET.get('page')
    accidents = paginator.get_page(page)
    
    context = {
        'accidents': accidents,
    }
    return render(request, 'violations/accident_list.html', context)


@login_required
def accident_detail(request, pk):
    """事故记录详情"""
    accident = get_object_or_404(Accident, pk=pk)
    context = {
        'accident': accident,
    }
    return render(request, 'violations/accident_detail.html', context)


@login_required
def accident_create(request):
    """创建事故记录"""
    if request.method == 'POST':
        pass
    return render(request, 'violations/accident_form.html')


@login_required
def accident_review(request, pk):
    """审核事故记录"""
    accident = get_object_or_404(Accident, pk=pk)
    if request.method == 'POST':
        pass
    context = {
        'accident': accident,
    }
    return render(request, 'violations/accident_review.html', context)
