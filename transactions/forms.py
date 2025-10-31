# transactions/forms.py
from django import forms
from django.core.validators import MinValueValidator
from decimal import Decimal
from accounts.models import Account
from .models import ScheduledPayment

class TransferForm(forms.Form):
    from_account = forms.ModelChoiceField(
        queryset=Account.objects.none(),  # Will be set in __init__
        label="From Account",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    to_account_number = forms.CharField(
        max_length=20,
        label="Destination Account Number",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter account number'
        })
    )
    amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0.00',
            'step': '0.01'
        })
    )
    description = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Optional transfer description',
            'rows': 3
        })
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            # Set the queryset for from_account to user's active accounts
            self.fields['from_account'].queryset = Account.objects.filter(
                user=self.user, 
                status='active'
            )

    def clean_to_account_number(self):
        to_account_number = self.cleaned_data['to_account_number']
        # Check if destination account exists and is active
        try:
            to_account = Account.objects.get(
                account_number=to_account_number, 
                status='active'
            )
            if to_account == self.cleaned_data.get('from_account'):
                raise forms.ValidationError("Cannot transfer to the same account.")
        except Account.DoesNotExist:
            raise forms.ValidationError("Destination account not found or inactive.")
        return to_account_number

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount <= 0:
            raise forms.ValidationError("Transfer amount must be positive.")
        return amount

    def clean(self):
        cleaned_data = super().clean()
        from_account = cleaned_data.get('from_account')
        amount = cleaned_data.get('amount')
        
        if from_account and amount:
            if not from_account.can_withdraw(amount):
                raise forms.ValidationError("Insufficient funds for this transfer.")
        
        return cleaned_data

class ScheduledPaymentForm(forms.ModelForm):
    class Meta:
        model = ScheduledPayment
        fields = ['from_account', 'to_account_number', 'to_account_name', 'amount', 
                 'description', 'frequency', 'next_payment_date']
        widgets = {
            'from_account': forms.Select(attrs={'class': 'form-control'}),
            'to_account_number': forms.TextInput(attrs={'class': 'form-control'}),
            'to_account_name': forms.TextInput(attrs={'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'description': forms.TextInput(attrs={'class': 'form-control'}),
            'frequency': forms.Select(attrs={'class': 'form-control'}),
            'next_payment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            # Limit from_account to user's active accounts
            self.fields['from_account'].queryset = Account.objects.filter(
                user=self.user, 
                status='active'
            )