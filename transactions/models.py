from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from accounts.models import Account

class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('deposit', 'Deposit'),
        ('withdrawal', 'Withdrawal'),
        ('transfer', 'Transfer'),
        ('interest', 'Interest'),
        ('fee', 'Fee'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    )
    
    transaction_id = models.CharField(max_length=50, unique=True)
    from_account = models.ForeignKey(
        Account, 
        on_delete=models.CASCADE, 
        related_name='sent_transactions',
        null=True,
        blank=True
    )
    to_account = models.ForeignKey(
        Account, 
        on_delete=models.CASCADE, 
        related_name='received_transactions',
        null=True,
        blank=True
    )
    amount = models.DecimalField(
        max_digits=15, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    balance_after = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['from_account', 'created_at']),
            models.Index(fields=['to_account', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.transaction_id} - {self.transaction_type} - ${self.amount}"

class ScheduledPayment(models.Model):
    FREQUENCY_CHOICES = (
        ('once', 'One Time'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
    )
    
    from_account = models.ForeignKey(Account, on_delete=models.CASCADE)
    to_account_number = models.CharField(max_length=20)
    to_account_name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    description = models.CharField(max_length=255)
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES, default='once')
    next_payment_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Scheduled payment from {self.from_account.account_number}"