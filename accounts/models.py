
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from decimal import Decimal

class User(AbstractUser):
    USER_TYPES = (
        ('customer', 'Customer'),
        ('teller', 'Teller'),
        ('manager', 'Manager'),
    )
    
    user_type = models.CharField(max_length=20, choices=USER_TYPES, default='customer')
    phone_number = models.CharField(max_length=15, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    id_document = models.FileField(upload_to='kyc_documents/', null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.username} - {self.get_user_type_display()}"

class Account(models.Model):
    ACCOUNT_TYPES = (
        ('savings', 'Savings Account'),
        ('checking', 'Checking Account'),
        ('business', 'Business Account'),
        ('fixed_deposit', 'Fixed Deposit'),
    )
    
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('frozen', 'Frozen'),
        ('closed', 'Closed'),
    )
    
    account_number = models.CharField(max_length=20, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='accounts')
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES)
    balance = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=0.00,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.account_number} - {self.user.username}"
    
    def can_withdraw(self, amount):
        """Check if account can withdraw the specified amount"""
        return self.status == 'active' and self.balance >= Decimal(amount)

class Beneficiary(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='beneficiaries')
    beneficiary_name = models.CharField(max_length=100)
    beneficiary_account_number = models.CharField(max_length=20)
    bank_name = models.CharField(max_length=100)
    nickname = models.CharField(max_length=50, blank=True)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.beneficiary_name} - {self.beneficiary_account_number}"
    
class CEOProfile(models.Model):
    name = models.CharField(max_length=100)
    title = models.CharField(max_length=100)
    bio = models.TextField()
    image = models.ImageField(upload_to='ceo_images/')
    linkedin_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    quote = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} - {self.title}"
    
    class Meta:
        verbose_name = "CEO Profile"
        verbose_name_plural = "CEO Profile"