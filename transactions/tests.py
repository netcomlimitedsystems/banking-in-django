from django.test import TestCase
from django.contrib.auth import get_user_model
from accounts.models import Account
from transactions.services import TransactionService
from decimal import Decimal

User = get_user_model()

class TransactionServiceTest(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user('user1', 'user1@example.com', 'password')
        self.user2 = User.objects.create_user('user2', 'user2@example.com', 'password')
        self.account1 = Account.objects.create(
            account_number='123456',
            user=self.user1,
            account_type='savings',
            balance=1000.00
        )
        self.account2 = Account.objects.create(
            account_number='654321',
            user=self.user2,
            account_type='savings',
            balance=500.00
        )
    
    def test_transfer_success(self):
        TransactionService.transfer(self.account1, self.account2.account_number, 100.00)
        
        self.account1.refresh_from_db()
        self.account2.refresh_from_db()
        
        self.assertEqual(self.account1.balance, Decimal('900.00'))
        self.assertEqual(self.account2.balance, Decimal('600.00'))
    
    def test_transfer_insufficient_funds(self):
        with self.assertRaises(ValueError):
            TransactionService.transfer(self.account1, self.account2.account_number, 2000.00)