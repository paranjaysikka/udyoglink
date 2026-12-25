from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LoginForm, RegisterForm
from .models import Role


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
        next_url = request.GET.get('next')
        if next_url:
            return redirect(next_url)
        return redirect('dashboard:home')
    return render(request, 'accounts/login.html', {'form': form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')
    preselected = request.GET.get('role', '')
    initial = {}
    if preselected:
        role_obj = Role.objects.filter(code=preselected).first()
        if role_obj:
            initial['roles'] = [role_obj.pk]
    form = RegisterForm(request.POST or None, initial=initial)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Your UdyogLink account is ready! Welcome to your 24/7 Industrial Expo.')
        return redirect('dashboard:home')
    return render(request, 'accounts/register.html', {'form': form, 'roles': Role.objects.exclude(code=Role.ADMIN)})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('marketplace:landing')


@login_required
def select_role_view(request):
    available = list(request.user.roles.all())
    if request.user.is_superuser or request.user.is_staff:
        admin_role = Role.objects.filter(code=Role.ADMIN).first()
        if admin_role and admin_role not in available:
            available.append(admin_role)
    if request.method == 'POST':
        code = request.POST.get('role')
        role = get_object_or_404(Role, code=code)
        if request.user.has_role(code):
            request.user.active_role = role
            request.user.save(update_fields=['active_role'])
            messages.success(request, f'Switched active dashboard to {role.name}.')
            return redirect('dashboard:home')
        messages.error(request, 'You do not have access to that role.')
    return render(request, 'accounts/select_role.html', {'available_roles': available})


@login_required
def add_role_view(request):
    if request.method == 'POST':
        code = request.POST.get('role')
        role = Role.objects.filter(code=code).exclude(code=Role.ADMIN).first()
        if role:
            request.user.roles.add(role)
            request.user.active_role = role
            request.user.save(update_fields=['active_role'])
            messages.success(request, f'Added role: {role.name}.')
    return redirect('dashboard:home')
