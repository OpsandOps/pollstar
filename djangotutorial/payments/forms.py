from django import forms

from .models import Payment


class PaymentForm(forms.Form):
    """Simulated payment form for checkout."""

    plan = forms.ChoiceField(
        choices=Payment.PLAN_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'plan-radio'}),
        initial='basic',
        label='Select a plan',
    )
    card_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'John Doe',
        }),
        label='Name on card',
    )
    card_number = forms.CharField(
        max_length=16,
        min_length=16,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': '1234 5678 9012 3456',
            'maxlength': '16',
        }),
        label='Card number',
    )
    card_expiry = forms.CharField(
        max_length=5,
        min_length=5,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'MM/YY',
            'maxlength': '5',
        }),
        label='Expiry date',
    )
    card_cvc = forms.CharField(
        max_length=4,
        min_length=3,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': '123',
            'maxlength': '4',
        }),
        label='CVC',
    )

    def clean_card_number(self):
        number = self.cleaned_data['card_number'].replace(' ', '')
        if not number.isdigit():
            raise forms.ValidationError('Card number must contain only digits.')
        return number

    def clean_card_expiry(self):
        expiry = self.cleaned_data['card_expiry']
        if '/' not in expiry:
            raise forms.ValidationError('Enter expiry as MM/YY.')
        month, year = expiry.split('/')
        if not (month.isdigit() and year.isdigit()):
            raise forms.ValidationError('Invalid expiry format.')
        if int(month) < 1 or int(month) > 12:
            raise forms.ValidationError('Invalid month.')
        return expiry
