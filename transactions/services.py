from django.db import transaction as db_transaction
from django.db.models import F
from decimal import Decimal
import uuid
import logging
from .models import Transaction
from accounts.models import Account
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from django.db import models

# Set up logger
logger = logging.getLogger(__name__)

class TransactionService:
    @staticmethod
    @db_transaction.atomic
    def deposit(account, amount, description=""):
        """Atomic deposit operation"""
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        
        # Select for update to lock the account row
        account = Account.objects.select_for_update().get(pk=account.pk)
        
        # Update balance
        account.balance = F('balance') + Decimal(amount)
        account.save()
        
        # Refresh to get updated balance
        account.refresh_from_db()
        
        # Create transaction record
        transaction = Transaction.objects.create(
            transaction_id=f"DEP_{uuid.uuid4().hex[:10].upper()}",
            to_account=account,
            amount=amount,
            transaction_type='deposit',
            description=description,
            status='completed',
            balance_after=account.balance
        )
        
        return transaction

    @staticmethod
    @db_transaction.atomic
    def withdraw(account, amount, description=""):
        """Atomic withdrawal operation"""
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        
        if not account.can_withdraw(amount):
            raise ValueError("Insufficient funds or account inactive")
        
        # Select for update to lock the account row
        account = Account.objects.select_for_update().get(pk=account.pk)
        
        # Update balance
        account.balance = F('balance') - Decimal(amount)
        account.save()
        
        # Refresh to get updated balance
        account.refresh_from_db()
        
        # Create transaction record
        transaction = Transaction.objects.create(
            transaction_id=f"WD_{uuid.uuid4().hex[:10].upper()}",
            from_account=account,
            amount=amount,
            transaction_type='withdrawal',
            description=description,
            status='completed',
            balance_after=account.balance
        )
        
        return transaction

    @staticmethod
    @db_transaction.atomic
    def transfer(from_account, to_account_number, amount, description=""):
        """Atomic transfer between accounts"""
        if amount <= 0:
            raise ValueError("Transfer amount must be positive")
        
        if not from_account.can_withdraw(amount):
            raise ValueError("Insufficient funds or account inactive")
        
        try:
            to_account = Account.objects.get(account_number=to_account_number)
        except Account.DoesNotExist:
            raise ValueError("Destination account not found")
        
        if to_account.status != 'active':
            raise ValueError("Destination account is not active")
        
        # Lock both accounts to prevent race conditions
        accounts = Account.objects.select_for_update().filter(
            pk__in=[from_account.pk, to_account.pk]
        )
        locked_from_account = [acc for acc in accounts if acc.pk == from_account.pk][0]
        locked_to_account = [acc for acc in accounts if acc.pk == to_account.pk][0]
        
        # Update balances
        locked_from_account.balance = F('balance') - Decimal(amount)
        locked_to_account.balance = F('balance') + Decimal(amount)
        
        locked_from_account.save()
        locked_to_account.save()
        
        # Refresh to get updated balances
        locked_from_account.refresh_from_db()
        locked_to_account.refresh_from_db()
        
        # Create transaction record
        transaction = Transaction.objects.create(
            transaction_id=f"TRF_{uuid.uuid4().hex[:10].upper()}",
            from_account=locked_from_account,
            to_account=locked_to_account,
            amount=amount,
            transaction_type='transfer',
            description=description,
            status='completed',
            balance_after=locked_from_account.balance
        )

        # Send WebSocket notifications with error handling
        TransactionService._send_transfer_notifications(transaction, from_account, to_account, amount)
        
        return transaction

    @staticmethod
    def _send_transfer_notifications(transaction, from_account, to_account, amount):
        """Send WebSocket notifications for transfer with proper error handling"""
        try:
            channel_layer = get_channel_layer()
            
            # Check if channel layer is available
            if channel_layer is None:
                logger.warning("Channel layer is not available. WebSocket notifications skipped.")
                return
            
            # Notify sender
            try:
                async_to_sync(channel_layer.group_send)(
                    f'user_{from_account.user.id}',
                    {
                        'type': 'send_notification',
                        'message': {
                            'type': 'transfer_sent',
                            'amount': str(amount),
                            'to_account': to_account.account_number,
                            'transaction_id': transaction.transaction_id,
                            'balance_after': str(transaction.balance_after)
                        }
                    }
                )
                logger.info(f"Transfer notification sent to sender: user_{from_account.user.id}")
            except Exception as e:
                logger.error(f"Failed to send notification to sender {from_account.user.id}: {str(e)}")
            
            # Notify receiver
            try:
                async_to_sync(channel_layer.group_send)(
                    f'user_{to_account.user.id}',
                    {
                        'type': 'send_notification',
                        'message': {
                            'type': 'transfer_received',
                            'amount': str(amount),
                            'from_account': from_account.account_number,
                            'transaction_id': transaction.transaction_id,
                            'balance_after': str(to_account.balance)
                        }
                    }
                )
                logger.info(f"Transfer notification sent to receiver: user_{to_account.user.id}")
            except Exception as e:
                logger.error(f"Failed to send notification to receiver {to_account.user.id}: {str(e)}")
                
        except Exception as e:
            logger.error(f"Error in WebSocket notification system: {str(e)}")
            # Don't raise the exception - the transaction should complete even if notifications fail

    @staticmethod
    def get_account_transactions(account, limit=10, offset=0):
        """Get transactions for an account with pagination"""
        transactions = Transaction.objects.filter(
            models.Q(from_account=account) | models.Q(to_account=account)
        ).select_related('from_account', 'to_account').order_by('-created_at')
        
        total = transactions.count()
        transactions = transactions[offset:offset + limit]
        
        return {
            'transactions': transactions,
            'total': total,
            'has_next': (offset + limit) < total
        }

    @staticmethod
    def get_transaction_history(account, days=30):
        """Get transaction history for the last N days"""
        from django.utils import timezone
        from datetime import timedelta
        
        start_date = timezone.now() - timedelta(days=days)
        
        return Transaction.objects.filter(
            models.Q(from_account=account) | models.Q(to_account=account),
            created_at__gte=start_date
        ).select_related('from_account', 'to_account').order_by('-created_at')