from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.db import transaction
from django.contrib import messages
from .models import Account, Beneficiary, User
from transactions.models import Transaction
from transactions.services import TransactionService
from .forms import AccountCreationForm, BeneficiaryForm, TransferForm, CustomUserCreationForm
from django_otp import login as otp_login
from django_otp.plugins.otp_totp.models import TOTPDevice
import qrcode
import qrcode.image.svg
from io import BytesIO
import base64
from django.db import models
from django.views import View
from django.contrib.auth.views import LoginView as AuthView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect, render
from django import template
from django.views.generic import TemplateView
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.contrib.auth import authenticate, login


class LandingView(TemplateView):
    template_name = 'landing.html'
    
    def dispatch(self, request, *args, **kwargs):
        # If user is already authenticated, redirect to dashboard
        if request.user.is_authenticated:
            return redirect('accounts:account_list')
        return super().dispatch(request, *args, **kwargs)


class SetupTOTPView(LoginRequiredMixin, View):
    def get(self, request):
        # Delete existing device for demo purposes, or allow multiple?
        device, created = TOTPDevice.objects.get_or_create(user=request.user, name='default')
        if created:
            device.save()
        
        # Generate QR code
        img = qrcode.make(device.config_url)
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        qr_code = base64.b64encode(buffer.getvalue()).decode()
        
        return render(request, 'accounts/setup_totp.html', {'qr_code': qr_code})

class LoginView(AuthView):
    model = User
    success_url = reverse_lazy('accounts:account_list')
    template_name = 'accounts/login.html'
    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.request.user
        # if user.is_authenticated and user.totpdevice_set.exists():
        if user.is_authenticated:
            # User has TOTP device, so we require OTP
            # return redirect('accounts:verify_otp')
            success_url = reverse_lazy('accounts:account_list')
            return response
    
class RegisterView(CreateView):
    model = User
    form_class = CustomUserCreationForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('accounts:account_list')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        user = form.save()
        login(self.request, user)
        messages.success(self.request, "Account created successfully! Welcome to SecureBank.")
        return response

class VerifyOTPView(View):
    def get(self, request):
        return render(request, 'accounts/verify_otp.html')
    
    def post(self, request):
        otp = request.POST.get('otp')
        user = request.user
        device = TOTPDevice.objects.get(user=user)
        if device.verify_token(otp):
            otp_login(request, device)
            return redirect('accounts:account_list')
        else:
            messages.error(request, 'Invalid OTP')
            return redirect('accounts:verify_otp')

class AccountListView(LoginRequiredMixin, ListView):
    model = Account
    template_name = 'accounts/account_list.html'
    context_object_name = 'accounts'
    
    def get_queryset(self):
        return Account.objects.filter(user=self.request.user)

class AccountDetailView(LoginRequiredMixin, UserPassesTestMixin, DetailView):
    model = Account
    template_name = 'accounts/account_detail.html'
    context_object_name = 'account'
    
    def test_func(self):
        account = self.get_object()
        return account.user == self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        account = self.get_object()
        context['transactions'] = Transaction.objects.filter(
            models.Q(from_account=account) | models.Q(to_account=account)
        ).order_by('-created_at')[:50]
        return context

class TransferView(LoginRequiredMixin, CreateView):
    model = Transaction
    form_class = TransferForm
    template_name = 'transactions/transfer.html'
    success_url = reverse_lazy('accounts:account_list')
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        try:
            with transaction.atomic():
                transaction_obj = TransactionService.transfer(
                    from_account=form.cleaned_data['from_account'],
                    to_account_number=form.cleaned_data['to_account_number'],
                    amount=form.cleaned_data['amount'],
                    description=form.cleaned_data['description']
                )
            messages.success(self.request, f'Successfully transferred ${form.cleaned_data["amount"]}')
            return super().form_valid(form)
        except ValueError as e:
            form.add_error(None, str(e))
            return self.form_invalid(form)

class TransactionHistoryView(LoginRequiredMixin, ListView):
    model = Transaction
    template_name = 'transactions/history.html'
    paginate_by = 20
    
    def get_queryset(self):
        account_number = self.request.GET.get('account')
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        
        queryset = Transaction.objects.filter(
            models.Q(from_account__user=self.request.user) | 
            models.Q(to_account__user=self.request.user)
        ).select_related('from_account', 'to_account').order_by('-created_at')
        
        if account_number:
            queryset = queryset.filter(
                models.Q(from_account__account_number=account_number) |
                models.Q(to_account__account_number=account_number)
            )
        
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['accounts'] = Account.objects.filter(user=self.request.user)
        return context

class AccountCreateView(LoginRequiredMixin, CreateView):
    model = Account
    form_class = AccountCreationForm
    template_name = 'accounts/account_create.html'
    success_url = reverse_lazy('accounts:account_list')
    
    def form_valid(self, form):
        # Generate unique account number
        import random
        from datetime import datetime
        account_number = f"{datetime.now().strftime('%y%m%d')}{random.randint(1000, 9999)}"
        
        # Create account with the current user
        account = form.save(commit=False)
        account.user = self.request.user
        account.account_number = account_number
        
        # Set interest rate based on account type
        if account.account_type == 'savings':
            account.interest_rate = 1.5
        elif account.account_type == 'fixed_deposit':
            account.interest_rate = 3.0
        else:
            account.interest_rate = 0.0
        
        account.save()
        
        # Process initial deposit if any
        initial_deposit = form.cleaned_data.get('initial_deposit', 0)
        if initial_deposit and initial_deposit > 0:
            try:
                TransactionService.deposit(
                    account=account,
                    amount=initial_deposit,
                    description="Initial deposit"
                )
                messages.success(self.request, f"Account created successfully with initial deposit of ${initial_deposit:.2f}!")
            except ValueError as e:
                messages.warning(self.request, f"Account created but deposit failed: {str(e)}")
        else:
            messages.success(self.request, "Account created successfully!")
        
        return super().form_valid(form)

class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    fields = ['first_name', 'last_name', 'email', 'phone_number', 'address']
    template_name = 'accounts/profile_update.html'
    success_url = reverse_lazy('accounts:account_list')
    
    def get_object(self):
        return self.request.user
    
    def form_valid(self, form):
        messages.success(self.request, "Profile updated successfully!")
        return super().form_valid(form)

class BeneficiaryListView(LoginRequiredMixin, ListView):
    model = Beneficiary
    template_name = 'accounts/beneficiary_list.html'
    context_object_name = 'beneficiaries'
    
    def get_queryset(self):
        user_accounts = Account.objects.filter(user=self.request.user)
        return Beneficiary.objects.filter(account__in=user_accounts).select_related('account')

class BeneficiaryCreateView(LoginRequiredMixin, CreateView):
    model = Beneficiary
    form_class = BeneficiaryForm
    template_name = 'accounts/beneficiary_create.html'
    success_url = reverse_lazy('accounts:beneficiary_list')
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        return kwargs
    
    def form_valid(self, form):
        # Get the first active account for the user
        account = Account.objects.filter(user=self.request.user, status='active').first()
        if not account:
            messages.error(self.request, "You need an active account to add beneficiaries.")
            return self.form_invalid(form)
        
        beneficiary = form.save(commit=False)
        beneficiary.account = account
        beneficiary.save()
        
        messages.success(self.request, "Beneficiary added successfully!")
        return super().form_valid(form)

class BeneficiaryDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Beneficiary
    template_name = 'accounts/beneficiary_confirm_delete.html'
    success_url = reverse_lazy('accounts:beneficiary_list')
    
    def test_func(self):
        beneficiary = self.get_object()
        return beneficiary.account.user == self.request.user
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, "Beneficiary deleted successfully!")
        return super().delete(request, *args, **kwargs)

# Simple function-based views for deposit and withdraw since we're having issues with class-based views
def deposit_view(request):
    if request.method == 'POST':
        account_id = request.POST.get('account')
        amount = request.POST.get('amount')
        description = request.POST.get('description', 'Deposit')
        
        try:
            account = Account.objects.get(id=account_id, user=request.user)
            amount = float(amount)
            
            if amount <= 0:
                messages.error(request, "Deposit amount must be positive.")
                return redirect('accounts:account_list')
            
            transaction_obj = TransactionService.deposit(
                account=account,
                amount=amount,
                description=description
            )
            
            messages.success(request, f'Successfully deposited ${amount:.2f}')
            return redirect('accounts:account_list')
            
        except (Account.DoesNotExist, ValueError) as e:
            messages.error(request, f"Deposit failed: {str(e)}")
            return redirect('accounts:account_list')
    
    accounts = Account.objects.filter(user=request.user, status='active')
    return render(request, 'transactions/deposit.html', {'accounts': accounts})

def withdraw_view(request):
    if request.method == 'POST':
        account_id = request.POST.get('account')
        amount = request.POST.get('amount')
        description = request.POST.get('description', 'Withdrawal')
        
        try:
            account = Account.objects.get(id=account_id, user=request.user)
            amount = float(amount)
            
            if amount <= 0:
                messages.error(request, "Withdrawal amount must be positive.")
                return redirect('accounts:account_list')
            
            transaction_obj = TransactionService.withdraw(
                account=account,
                amount=amount,
                description=description
            )
            
            messages.success(request, f'Successfully withdrew ${amount:.2f}')
            return redirect('accounts:account_list')
            
        except (Account.DoesNotExist, ValueError) as e:
            messages.error(request, f"Withdrawal failed: {str(e)}")
            return redirect('accounts:account_list')
    
    accounts = Account.objects.filter(user=request.user, status='active')
    return render(request, 'transactions/withdraw.html', {'accounts': accounts})