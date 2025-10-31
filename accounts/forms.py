from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.validators import MinValueValidator
from decimal import Decimal
from .models import User, Account, Beneficiary
from transactions.models import ScheduledPayment

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=15, required=True)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'phone_number', 'first_name', 'last_name', 'password1', 'password2')
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

class AccountCreationForm(forms.ModelForm):
    initial_deposit = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        required=False,
        initial=0.00
    )
    
    class Meta:
        model = Account
        fields = ('account_type',)
        widgets = {
            'account_type': forms.Select(attrs={'class': 'form-select'})
        }

class TransferForm(forms.Form):
    from_account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        empty_label=None,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    to_account_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter account number'
        })
    )
    amount = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0.00'
        })
    )
    description = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Optional description'
        })
    )
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            self.fields['from_account'].queryset = Account.objects.filter(
                user=self.user, 
                status='active'
            )
    
    def clean(self):
        cleaned_data = super().clean()
        from_account = cleaned_data.get('from_account')
        amount = cleaned_data.get('amount')
        
        if from_account and amount:
            if from_account.balance < amount:
                raise forms.ValidationError("Insufficient funds for this transfer.")
            
            # Check daily limits
            from transactions.advanced_services import AdvancedTransactionService
            within_limits, message = AdvancedTransactionService.check_transaction_limits(
                from_account, amount
            )
            if not within_limits:
                raise forms.ValidationError(message)
        
        return cleaned_data

class BeneficiaryForm(forms.ModelForm):
    class Meta:
        model = Beneficiary
        fields = ('beneficiary_name', 'beneficiary_account_number', 'bank_name', 'nickname')
        widgets = {
            'beneficiary_name': forms.TextInput(attrs={'class': 'form-control'}),
            'beneficiary_account_number': forms.TextInput(attrs={'class': 'form-control'}),
            'bank_name': forms.TextInput(attrs={'class': 'form-control'}),
            'nickname': forms.TextInput(attrs={'class': 'form-control'}),
        }

class ScheduledPaymentForm(forms.ModelForm):
    class Meta:
        model = ScheduledPayment
        fields = ('from_account', 'to_account_number', 'to_account_name', 'amount', 'description', 'frequency', 'next_payment_date')
        widgets = {
            'from_account': forms.Select(attrs={'class': 'form-select'}),
            'to_account_number': forms.TextInput(attrs={'class': 'form-control'}),
            'to_account_name': forms.TextInput(attrs={'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control'}),
            'description': forms.TextInput(attrs={'class': 'form-control'}),
            'frequency': forms.Select(attrs={'class': 'form-select'}),
            'next_payment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            self.fields['from_account'].queryset = Account.objects.filter(
                user=self.user, 
                status='active'
            )