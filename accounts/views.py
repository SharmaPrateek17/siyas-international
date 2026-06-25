from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib import messages

from .models import StaffUser
from .decorators import manager_required


def staff_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard:index')

    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next', 'dashboard:index')
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')


def staff_logout(request):
    logout(request)
    messages.success(request, 'You have been signed out.')
    return redirect('accounts:login')


def password_change(request):
    """Allow any logged-in staff to change their own password."""
    if not request.user.is_authenticated:
        return redirect('accounts:login')

    if request.method == 'POST':
        old_password = request.POST.get('old_password', '')
        new_password1 = request.POST.get('new_password1', '')
        new_password2 = request.POST.get('new_password2', '')

        if not request.user.check_password(old_password):
            messages.error(request, 'Your current password is incorrect.')
        elif not new_password1:
            messages.error(request, 'New password cannot be empty.')
        elif new_password1 != new_password2:
            messages.error(request, 'New passwords do not match.')
        elif len(new_password1) < 8:
            messages.error(request, 'New password must be at least 8 characters.')
        else:
            request.user.set_password(new_password1)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, 'Password changed successfully.')
            return redirect('dashboard:index')

    return render(request, 'accounts/password_change.html')


@manager_required
def staff_list(request):
    """Manager-only — list all staff users."""
    staff = StaffUser.objects.order_by('role', 'first_name', 'username')
    return render(request, 'accounts/staff_list.html', {
        'active_nav': 'staff',
        'staff': staff,
    })


@manager_required
def staff_create(request):
    """Manager-only — create a new staff account."""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        role = request.POST.get('role', StaffUser.Role.TECHNICIAN)
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        errors = []
        if not username:
            errors.append('Username is required.')
        elif StaffUser.objects.filter(username=username).exists():
            errors.append(f'Username "{username}" is already taken.')
        if not password1:
            errors.append('Password is required.')
        elif password1 != password2:
            errors.append('Passwords do not match.')
        elif len(password1) < 8:
            errors.append('Password must be at least 8 characters.')
        if role not in dict(StaffUser.Role.choices):
            errors.append('Invalid role selected.')

        if errors:
            for err in errors:
                messages.error(request, err)
        else:
            user = StaffUser.objects.create_user(
                username=username,
                password=password1,
                first_name=first_name,
                last_name=last_name,
                email=email,
                phone=phone,
                role=role,
            )
            messages.success(request, f'Staff account "{user.get_full_name() or user.username}" created successfully.')
            return redirect('accounts:staff_list')

    return render(request, 'accounts/staff_form.html', {
        'active_nav': 'staff',
        'roles': StaffUser.Role.choices,
        'action': 'Create',
    })


@manager_required
def staff_edit(request, pk):
    """Manager-only — edit a staff account (role, info, active status)."""
    staff_user = get_object_or_404(StaffUser, pk=pk)

    if request.method == 'POST':
        staff_user.first_name = request.POST.get('first_name', staff_user.first_name).strip()
        staff_user.last_name = request.POST.get('last_name', staff_user.last_name).strip()
        staff_user.email = request.POST.get('email', staff_user.email).strip()
        staff_user.phone = request.POST.get('phone', staff_user.phone).strip()
        role = request.POST.get('role', staff_user.role)
        is_active = request.POST.get('is_active') == 'on'

        if role in dict(StaffUser.Role.choices):
            staff_user.role = role
        staff_user.is_active = is_active

        # Optional password reset
        new_password = request.POST.get('new_password', '').strip()
        if new_password:
            if len(new_password) < 8:
                messages.error(request, 'New password must be at least 8 characters.')
                return render(request, 'accounts/staff_form.html', {
                    'active_nav': 'staff',
                    'roles': StaffUser.Role.choices,
                    'staff_user': staff_user,
                    'action': 'Edit',
                })
            staff_user.set_password(new_password)

        staff_user.save()
        messages.success(request, f'Staff account "{staff_user.get_full_name() or staff_user.username}" updated.')
        return redirect('accounts:staff_list')

    return render(request, 'accounts/staff_form.html', {
        'active_nav': 'staff',
        'roles': StaffUser.Role.choices,
        'staff_user': staff_user,
        'action': 'Edit',
    })
