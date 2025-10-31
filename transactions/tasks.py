from celery import shared_task
from celery.exceptions import MaxRetriesExceededError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from datetime import datetime, timedelta
import logging
from .models import Account, Transaction, ScheduledPayment
from .advanced_services import ScheduledPaymentProcessor

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def calculate_daily_interest(self):
    """Calculate daily interest with retry mechanism"""
    try:
        with transaction.atomic():
            savings_accounts = Account.objects.filter(
                account_type='savings',
                status='active',
                balance__gt=0
            ).select_for_update()
            
            processed_count = 0
            for account in savings_accounts:
                if account.interest_rate > 0:
                    daily_rate = account.interest_rate / 36500
                    interest_amount = account.balance * daily_rate
                    
                    if interest_amount > 0:
                        account.balance = F('balance') + interest_amount
                        account.save()
                        
                        Transaction.objects.create(
                            transaction_id=f"INT_{timezone.now().strftime('%Y%m%d')}_{account.id}",
                            to_account=account,
                            amount=interest_amount,
                            transaction_type='interest',
                            description=f"Daily interest at {account.interest_rate}% APR",
                            status='completed'
                        )
                        processed_count += 1
            
            logger.info(f"Successfully processed interest for {processed_count} accounts")
            return f"Processed interest for {processed_count} accounts"
            
    except Exception as exc:
        logger.error(f"Interest calculation failed: {exc}")
        try:
            raise self.retry(countdown=60, exc=exc)  # Retry after 60 seconds
        except MaxRetriesExceededError:
            logger.critical("Max retries exceeded for interest calculation")
            return "Failed to calculate interest after max retries"

@shared_task(bind=True)
def process_scheduled_payments(self):
    """Process scheduled payments with comprehensive error handling"""
    try:
        results = ScheduledPaymentProcessor.process_due_payments()
        
        logger.info(
            f"Scheduled payments processed: {results['processed']} successful, "
            f"{results['failed']} failed"
        )
        
        # Send notification if there were failures
        if results['failed'] > 0:
            notify_failed_payments.delay(results['errors'])
        
        return results
        
    except Exception as exc:
        logger.error(f"Scheduled payments processing failed: {exc}")
        raise

@shared_task
def generate_account_statement(account_id, start_date, end_date, user_email):
    """Generate and email account statement"""
    try:
        from django.core.mail import EmailMessage
        from django.template.loader import render_to_string
        import pdfkit
        
        account = Account.objects.get(id=account_id)
        transactions = Transaction.objects.filter(
            (Q(from_account=account) | Q(to_account=account)),
            created_at__date__range=[start_date, end_date],
            status='completed'
        ).order_by('-created_at')
        
        # Generate PDF
        context = {
            'account': account,
            'transactions': transactions,
            'start_date': start_date,
            'end_date': end_date,
            'generated_at': timezone.now()
        }
        
        html_string = render_to_string('transactions/statement_pdf.html', context)
        pdf = pdfkit.from_string(html_string, False)
        
        # Email the statement
        email = EmailMessage(
            subject=f"Account Statement - {account.account_number}",
            body="Please find your account statement attached.",
            to=[user_email]
        )
        email.attach(
            f"statement_{account.account_number}_{start_date}_{end_date}.pdf",
            pdf,
            'application/pdf'
        )
        email.send()
        
        logger.info(f"Statement generated and sent to {user_email}")
        
    except Exception as e:
        logger.error(f"Failed to generate statement: {e}")
        raise

@shared_task
def notify_failed_payments(failed_payments):
    """Notify administrators of failed scheduled payments"""
    # Implementation for sending notifications
    # This could be email, Slack, etc.
    logger.warning(f"Failed payments that need attention: {failed_payments}")