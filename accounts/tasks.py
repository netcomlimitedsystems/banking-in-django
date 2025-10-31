from celery import shared_task
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from .models import Account
from transactions.models import Transaction
import uuid

@shared_task
def calculate_daily_interest():
    """Calculate daily interest for savings accounts"""
    with transaction.atomic():
        # Get all active savings accounts with positive balance
        savings_accounts = Account.objects.filter(
            account_type='savings',
            status='active',
            balance__gt=0
        ).select_for_update()
        
        for account in savings_accounts:
            if account.interest_rate > 0:
                daily_rate = account.interest_rate / 36500  # Convert APR to daily rate
                interest_amount = account.balance * daily_rate
                
                if interest_amount > 0:
                    # Update account balance
                    account.balance = F('balance') + interest_amount
                    account.save()
                    
                    # Create interest transaction
                    Transaction.objects.create(
                        transaction_id=f"INT_{uuid.uuid4().hex[:10].upper()}",
                        to_account=account,
                        amount=interest_amount,
                        transaction_type='interest',
                        description=f"Daily interest at {account.interest_rate}% APR",
                        status='completed'
                    )
    
    return f"Processed interest for {savings_accounts.count()} accounts"

@shared_task
def generate_monthly_statements():
    """Generate monthly statements for all accounts"""
    # Implementation for generating PDF statements
    # This would typically use a library like ReportLab or WeasyPrint
    pass