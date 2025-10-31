from rest_framework import serializers
from accounts.models import Account, User, Beneficiary
from transactions.models import Transaction, ScheduledPayment
from django.contrib.auth import authenticate

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 
                 'phone_number', 'user_type', 'is_verified')
        read_only_fields = ('id', 'is_verified')

class AccountSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    formatted_balance = serializers.SerializerMethodField()
    
    class Meta:
        model = Account
        fields = ('id', 'account_number', 'user', 'account_type', 
                 'balance', 'formatted_balance', 'interest_rate', 
                 'status', 'created_at')
        read_only_fields = ('id', 'account_number', 'created_at')
    
    def get_formatted_balance(self, obj):
        return f"${obj.balance:,.2f}"

class TransactionSerializer(serializers.ModelSerializer):
    from_account_number = serializers.CharField(source='from_account.account_number', read_only=True)
    to_account_number = serializers.CharField(source='to_account.account_number', read_only=True)
    formatted_amount = serializers.SerializerMethodField()
    formatted_date = serializers.SerializerMethodField()
    
    class Meta:
        model = Transaction
        fields = ('id', 'transaction_id', 'from_account', 'to_account',
                 'from_account_number', 'to_account_number', 'amount',
                 'formatted_amount', 'transaction_type', 'description',
                 'status', 'balance_after', 'formatted_date', 'created_at')
        read_only_fields = ('id', 'transaction_id', 'created_at')
    
    def get_formatted_amount(self, obj):
        return f"${obj.amount:,.2f}"
    
    def get_formatted_date(self, obj):
        return obj.created_at.strftime("%b %d, %Y %H:%M")

class TransferSerializer(serializers.Serializer):
    from_account = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.all()
    )
    to_account_number = serializers.CharField(max_length=20)
    amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    description = serializers.CharField(max_length=255, required=False)
    
    def validate(self, data):
        from_account = data['from_account']
        amount = data['amount']
        
        # Check if user owns the from_account
        if self.context['request'].user != from_account.user:
            raise serializers.ValidationError("You can only transfer from your own accounts")
        
        # Check sufficient balance
        if from_account.balance < amount:
            raise serializers.ValidationError("Insufficient funds")
        
        # Check transaction limits
        from transactions.advanced_services import AdvancedTransactionService
        within_limits, message = AdvancedTransactionService.check_transaction_limits(
            from_account, amount
        )
        if not within_limits:
            raise serializers.ValidationError(message)
        
        return data

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()
    
    def validate(self, data):
        username = data.get('username')
        password = data.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if user:
                if user.is_active:
                    data['user'] = user
                else:
                    raise serializers.ValidationError("User account is disabled")
            else:
                raise serializers.ValidationError("Invalid credentials")
        else:
            raise serializers.ValidationError("Must include username and password")
        
        return data