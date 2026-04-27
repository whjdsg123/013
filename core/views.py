from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from .models import User, Department, PositionLevel
from .forms import UserProfileForm


def home(request):
    """首页"""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    return render(request, 'core/home.html')


@login_required
def dashboard(request):
    """仪表板"""
    context = {
        'user': request.user,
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
