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
            return redirect('payments:checkout') # redirect to payment checkout if the user has not payed
        return redirect('accounts:profile') # redirect to profile if the user has payed and is loggedin
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            # commit=False indicates that the model instance is created in memory 
            # but not saved to the database yet. This allows you to modify the object 
            # (e.g., set the password) before manually saving it.
            
            user = form.save(commit=False)
            user.is_active = False  # Deactivate until payment
            user.save()

            # Send welcome email with payment completion link
            send_welcome_email(user, request)

            # Force-login even though is_active=False
             # force-login even though is_active=False
            # Since the user was created directly via form.save() and not returned by authenticate(),
            # the user object lacks the 'backend' attribute required for session authentication.
            # We must manually assign the backend path so Django knows how to serialize this user
            # into the session.
            user.backend = 'django.contrib.auth.backends.ModelBackend'
             # Log the user in by attaching their ID to the session.
            # Calling login() directly bypasses the standard authentication flow (e.g., password checks
            # and is_active checks). This allows us to log the user in even though we explicitly
            # set is_active to False above, enabling them to access the site (e.g., for payment)
            # before activating their account.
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


# The @login_required decorator restricts access to the profile view, ensuring that only
# authenticated users can access it. If an unauthenticated user attempts to visit,
# Django automatically redirects them to a login page instead of returning an HTTP 403 error.
# We pass `login_url='accounts:login'` to explicitly specify the named URL route for our
# custom login view. This overrides Django's default `LOGIN_URL` setting and ensures users
# are redirected to the correct login page defined in the 'accounts' app.
@login_required(login_url='accounts:login')
def profile_view(request):
    return render(request, 'accounts/profile.html')


@login_required(login_url='accounts:login')
def members_view(request):
    members = User.objects.filter(is_active=True).order_by('date_joined')
    return render(request, 'accounts/members.html', {'members': members})
