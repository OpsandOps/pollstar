from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.shortcuts import redirect, render

from payments.models import Payment

from .emails import send_welcome_email
from .forms import RegisterForm


def register_view(request):
    if request.user.is_authenticated:
        # If logged in but hasn't paid yet, send to checkout
        has_payment = Payment.objects.filter(user=request.user, status='completed').exists()
        if not has_payment:
            return redirect('payments:checkout')
        return redirect('accounts:profile')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # Deactivate until payment
            user.save()

            # Send welcome email with payment completion link
            send_welcome_email(user, request)

            # Force-login even though is_active=False
            user.backend = 'django.contrib.auth.backends.ModelBackend'
            login(request, user)
            return redirect('payments:checkout')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        has_payment = Payment.objects.filter(user=request.user, status='completed').exists()
        if not has_payment:
            return redirect('payments:checkout')
        return redirect('accounts:profile')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            # Check if user has paid
            has_payment = Payment.objects.filter(user=user, status='completed').exists()
            if not has_payment:
                return redirect('payments:checkout')
            next_url = request.GET.get('next', 'accounts:profile')
            return redirect(next_url)
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('accounts:login')


@login_required(login_url='accounts:login')
def profile_view(request):
    return render(request, 'accounts/profile.html')


@login_required(login_url='accounts:login')
def members_view(request):
    members = User.objects.filter(is_active=True).order_by('date_joined')
    return render(request, 'accounts/members.html', {'members': members})
