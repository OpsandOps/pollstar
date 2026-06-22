from django.urls import path

from . import views

app_name = "payments"
urlpatterns = [
    path("checkout/", views.CheckoutView.as_view(), name="checkout"),
    path("success/<uuid:payment_id>/", views.PaymentSuccessView.as_view(), name="success"),
    path("failure/", views.PaymentFailureView.as_view(), name="failure"),
]
