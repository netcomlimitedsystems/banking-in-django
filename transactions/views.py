# transactions/views.py
from django.views.generic import ListView, CreateView, DeleteView, TemplateView, FormView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.urls import reverse_lazy
from django.db import transaction
from django.contrib import messages
from django.db.models import Q, Sum
from django.utils import timezone
from datetime import datetime, timedelta
from django.shortcuts import render, redirect
from .models import Transaction, ScheduledPayment
from .services import TransactionService
from .forms import TransferForm, ScheduledPaymentForm
from accounts.models import Account

class TransferView(LoginRequiredMixin, FormView):  # Changed from CreateView to FormView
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
                    description=form.cleaned_data.get('description', '')
                )
            messages.success(self.request, f'Successfully transferred ${form.cleaned_data["amount"]:.2f}')
            return super().form_valid(form)
        except ValueError as e:
            form.add_error(None, str(e))
            messages.error(self.request, f"Transfer failed: {str(e)}")
            return self.form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['accounts'] = Account.objects.filter(user=self.request.user, status='active')
        return context

# ... rest of your views remain the same ...
class DepositView(LoginRequiredMixin, TemplateView):
    template_name = 'transactions/deposit.html'
    
    def get(self, request, *args, **kwargs):
        accounts = Account.objects.filter(user=request.user, status='active')
        return render(request, self.template_name, {'accounts': accounts})
    
    def post(self, request, *args, **kwargs):
        account_id = request.POST.get('account')
        amount = request.POST.get('amount')
        description = request.POST.get('description', 'Deposit')
        
        try:
            account = Account.objects.get(id=account_id, user=request.user)
            amount = float(amount)
            
            if amount <= 0:
                messages.error(request, "Deposit amount must be positive.")
                return self.get(request, *args, **kwargs)
            
            with transaction.atomic():
                transaction_obj = TransactionService.deposit(
                    account=account,
                    amount=amount,
                    description=description
                )
            
            messages.success(request, f'Successfully deposited ${amount:.2f}')
            return redirect('accounts:account_list')
            
        except (Account.DoesNotExist, ValueError) as e:
            messages.error(request, f"Deposit failed: {str(e)}")
            return self.get(request, *args, **kwargs)

class WithdrawView(LoginRequiredMixin, TemplateView):
    template_name = 'transactions/withdraw.html'
    
    def get(self, request, *args, **kwargs):
        accounts = Account.objects.filter(user=request.user, status='active')
        return render(request, self.template_name, {'accounts': accounts})
    
    def post(self, request, *args, **kwargs):
        account_id = request.POST.get('account')
        amount = request.POST.get('amount')
        description = request.POST.get('description', 'Withdrawal')
        
        try:
            account = Account.objects.get(id=account_id, user=request.user)
            amount = float(amount)
            
            if amount <= 0:
                messages.error(request, "Withdrawal amount must be positive.")
                return self.get(request, *args, **kwargs)
            
            with transaction.atomic():
                transaction_obj = TransactionService.withdraw(
                    account=account,
                    amount=amount,
                    description=description
                )
            
            messages.success(request, f'Successfully withdrew ${amount:.2f}')
            return redirect('accounts:account_list')
            
        except (Account.DoesNotExist, ValueError) as e:
            messages.error(request, f"Withdrawal failed: {str(e)}")
            return self.get(request, *args, **kwargs)

class TransactionHistoryView(LoginRequiredMixin, ListView):
    model = Transaction
    template_name = 'transactions/history.html'
    paginate_by = 20
    context_object_name = 'transactions'
    
    def get_queryset(self):
        account_number = self.request.GET.get('account')
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        transaction_type = self.request.GET.get('type')
        
        user_accounts = Account.objects.filter(user=self.request.user)
        queryset = Transaction.objects.filter(
            Q(from_account__in=user_accounts) | Q(to_account__in=user_accounts)
        ).select_related('from_account', 'to_account').order_by('-created_at')
        
        # Apply filters
        if account_number:
            queryset = queryset.filter(
                Q(from_account__account_number=account_number) |
                Q(to_account__account_number=account_number)
            )
        
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        if transaction_type:
            queryset = queryset.filter(transaction_type=transaction_type)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['accounts'] = Account.objects.filter(user=self.request.user)
        return context

class TransactionAnalyticsView(LoginRequiredMixin, TemplateView):
    template_name = 'transactions/analytics.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_accounts = Account.objects.filter(user=self.request.user)
        
        # Date range - last 30 days
        end_date = timezone.now()
        start_date = end_date - timedelta(days=30)
        
        transactions = Transaction.objects.filter(
            (Q(from_account__in=user_accounts) | Q(to_account__in=user_accounts)),
            created_at__range=[start_date, end_date],
            status='completed'
        )
        
        # Spending by category
        expenses = transactions.filter(from_account__in=user_accounts)
        income = transactions.filter(to_account__in=user_accounts)
        
        context.update({
            'total_income': income.aggregate(total=Sum('amount'))['total'] or 0,
            'total_expenses': expenses.aggregate(total=Sum('amount'))['total'] or 0,
            'net_flow': (income.aggregate(total=Sum('amount'))['total'] or 0) - 
                       (expenses.aggregate(total=Sum('amount'))['total'] or 0),
            'recent_transactions': transactions.order_by('-created_at')[:10],
        })
        
        return context

class ScheduledPaymentListView(LoginRequiredMixin, ListView):
    model = ScheduledPayment
    template_name = 'transactions/scheduled_payments.html'
    context_object_name = 'scheduled_payments'
    
    def get_queryset(self):
        user_accounts = Account.objects.filter(user=self.request.user)
        return ScheduledPayment.objects.filter(from_account__in=user_accounts)

class ScheduledPaymentCreateView(LoginRequiredMixin, CreateView):
    model = ScheduledPayment
    form_class = ScheduledPaymentForm
    template_name = 'transactions/scheduled_payment_create.html'
    success_url = reverse_lazy('transactions:scheduled_payments')
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        messages.success(self.request, "Scheduled payment created successfully!")
        return super().form_valid(form)

class ScheduledPaymentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = ScheduledPayment
    template_name = 'transactions/scheduled_payment_confirm_delete.html'
    success_url = reverse_lazy('transactions:scheduled_payments')
    
    def test_func(self):
        scheduled_payment = self.get_object()
        return scheduled_payment.from_account.user == self.request.user
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, "Scheduled payment deleted successfully!")
        return super().delete(request, *args, **kwargs)

class GenerateStatementView(LoginRequiredMixin, TemplateView):
    template_name = 'transactions/generate_statement.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['accounts'] = Account.objects.filter(user=self.request.user)
        return context
    
    def post(self, request, *args, **kwargs):
        account_id = request.POST.get('account')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        
        # Here you would generate the statement (PDF, email, etc.)
        # For now, we'll just show a success message
        messages.success(request, "Statement generation request received. It will be sent to your email.")
        return redirect('transactions:history')