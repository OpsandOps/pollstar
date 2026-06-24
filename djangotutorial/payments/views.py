import uuid

from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib.auth import login
from django.shortcuts import redirect
from django.views import View

from .emails import send_payment_receipt
from .forms import PaymentForm
from .models import Payment

# Plan pricing lookup
PLAN_PRICES = {
    'basic': 9.99,
    'pro': 19.99,
    'premium': 29.99,
}


def _get_user(request):  # leading underscore = private/internal module helper
    """Resolve request.user inside a sync thread.

    request.user is a SimpleLazyObject — the DB lookup only fires when
    an attribute is accessed. Returning it from a lambda does NOT trigger
    resolution, so the first attribute access (e.g. is_authenticated)
    would still happen in the async context and raise
    SynchronousOnlyOperation.

    Touching .is_authenticated here forces _setup() to run inside the
    thread, so the returned user is fully resolved and safe to use async.
    """
    user = request.user
    _ = user.is_authenticated  # '_' denotes a throwaway variable; accessing it forces lazy resolution
    return user


class CheckoutView(View):
    """Payment checkout page with plan selection and card details.

    GET  → render the payment form with plan pricing.
    POST → process payment, activate user, send receipt email, redirect.

    Uses async handlers: database writes are wrapped in sync_to_async,
    and the email is sent via the async send_payment_receipt() function.
    Unauthenticated users are redirected to LOGIN_URL manually to avoid
    LoginRequiredMixin's sync HttpResponseRedirect conflicting with await.
    """
    template_name = 'payments/checkout.html'

    async def get(self, request):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        # Redirect if user already has a completed payment
        existing = await sync_to_async(
            lambda: Payment.objects.filter(
                user=user, status='completed'
            ).first()
        )()
        if existing:
            return redirect('payments:success', payment_id=existing.id)

        form = PaymentForm()
        return await sync_to_async(self._render)(
            request, form, PLAN_PRICES
        )

    async def post(self, request):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        form = PaymentForm(request.POST)

        if not await sync_to_async(form.is_valid)():
            return await sync_to_async(self._render)(
                request, form, PLAN_PRICES
            )

        plan = form.cleaned_data['plan']
        amount = PLAN_PRICES[plan]
        card_number = form.cleaned_data['card_number']

        # Create payment record (DB write → sync_to_async)
        payment = await sync_to_async(Payment.objects.create)(
            user=user,
            plan=plan,
            amount=amount,
            status='completed',
            card_last4=card_number[-4:],
            transaction_id=f'TXN-{uuid.uuid4().hex[:12].upper()}',
        )

        # Activate the user account (DB write → sync_to_async)
        user.is_active = True
        await sync_to_async(user.save)()

        # Send receipt email asynchronously
        site_url = request.build_absolute_uri("/polls/")
        await send_payment_receipt(user, payment, site_url)

        # Re-login the user (session write → sync_to_async)
        await sync_to_async(login)(request, user)

        return redirect('payments:success', payment_id=payment.id)

    def _render(self, request, form, plan_prices):
        """Sync helper to render template (called via sync_to_async)."""
        from django.shortcuts import render
        return render(request, self.template_name, {
            'form': form,
            'plan_prices': plan_prices,
        })


class PaymentSuccessView(View):
    """Payment success confirmation page.

    GET → display the receipt for the completed payment.
    Uses sync_to_async(Payment.objects.get) to fetch without blocking.
    """
    template_name = 'payments/success.html'

    async def get(self, request, payment_id):
        user = await sync_to_async(_get_user)(request)
        if not user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        from django.http import Http404
        try:
            payment = await sync_to_async(Payment.objects.get)(
                id=payment_id, user=user
            )
        except Payment.DoesNotExist:
            raise Http404("Payment not found")

        return await sync_to_async(self._render)(request, payment)

    def _render(self, request, payment):
        """Sync helper to render template (called via sync_to_async)."""
        from django.shortcuts import render
        return render(request, self.template_name, {'payment': payment})


class PaymentFailureView(View):
    """Payment failure page.

    GET → display the failure message.
    No authentication required (informational page only).
    """
    template_name = 'payments/failure.html'

    async def get(self, request):
        from django.shortcuts import render
        return await sync_to_async(render)(
            request, self.template_name
        )
