from django.db import transaction as db_transaction
from django.db.models import F, Sum
from decimal import Decimal
import uuid
from datetime import datetime, timedelta
from .models import Transaction, ScheduledPayment
from .state_machine import TransactionStateMachine

class AdvancedTransactionService(TransactionStateMachine):
    """Advanced transaction service with state management"""
    
    DAILY_LIMIT = Decimal('5000.00')
    SINGLE_TRANSACTION_LIMIT = Decimal('2000.00')
    
    @classmethod
    def check_transaction_limits(cls, account, amount):
        """Check if transaction exceeds limits"""
        today = datetime.now().date()
        
        # Check single transaction limit
        if amount > cls.SINGLE_TRANSACTION_LIMIT:
            return False, f"Single transaction limit exceeded. Max: ${cls.SINGLE_TRANSACTION_LIMIT}"
        
        # Check daily limit
        today_transactions = Transaction.objects.filter(
            from_account=account,
            created_at__date=today,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        
        if today_transactions + amount > cls.DAILY_LIMIT:
            return False, f"Daily transaction limit exceeded. Remaining: ${cls.DAILY_LIMIT - today_transactions}"
        
        return True, "Within limits"

    @db_transaction.atomic
    def process_transaction_workflow(self, from_account, to_account_number, amount, description=""):
        """Complete transaction workflow with state management"""
        
        # Validate limits
        within_limits, limit_message = self.check_transaction_limits(from_account, amount)
        if not within_limits:
            self.fail(reason=limit_message)
            raise ValueError(limit_message)
        
        try:
            # Start state transitions
            self.submit()
            self.process()
            
            # Perform the actual transfer
            from transactions.services import TransactionService
            transaction = TransactionService.transfer(
                from_account, to_account_number, amount, description
            )
            
            # Complete the transaction
            self.complete()
            return transaction
            
        except Exception as e:
            # Handle failures
            self.fail(reason=str(e))
            raise

class ScheduledPaymentProcessor:
    """Process scheduled payments with error handling and retries"""
    
    @classmethod
    def process_due_payments(cls):
        """Process all due scheduled payments"""
        today = datetime.now().date()
        due_payments = ScheduledPayment.objects.filter(
            next_payment_date=today,
            is_active=True
        )
        
        results = {
            'processed': 0,
            'failed': 0,
            'errors': []
        }
        
        for payment in due_payments:
            try:
                cls.process_single_payment(payment)
                results['processed'] += 1
                
                # Update next payment date based on frequency
                cls.update_next_payment_date(payment)
                
            except Exception as e:
                results['failed'] += 1
                results['errors'].append({
                    'payment_id': payment.id,
                    'error': str(e)
                })
                # Log the error but continue processing other payments
        
        return results

    @classmethod
    @db_transaction.atomic
    def process_single_payment(cls, payment):
        """Process a single scheduled payment"""
        from transactions.services import TransactionService
        
        try:
            TransactionService.transfer(
                payment.from_account,
                payment.to_account_number,
                payment.amount,
                f"Scheduled: {payment.description}"
            )
        except Exception as e:
            # Implement retry logic or notification
            raise

    @classmethod
    def update_next_payment_date(cls, payment):
        """Update next payment date based on frequency"""
        if payment.frequency == 'once':
            payment.is_active = False
        elif payment.frequency == 'daily':
            payment.next_payment_date += timedelta(days=1)
        elif payment.frequency == 'weekly':
            payment.next_payment_date += timedelta(weeks=1)
        elif payment.frequency == 'monthly':
            # Simple monthly increment - for production, use more sophisticated logic
            next_month = payment.next_payment_date.month % 12 + 1
            year = payment.next_payment_date.year + (payment.next_payment_date.month // 12)
            payment.next_payment_date = payment.next_payment_date.replace(
                year=year, month=next_month
            )
        
        payment.save()