from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.db.models import Q, Sum
from django.utils import timezone
from datetime import timedelta
from .serializers import *
from accounts.models import Account
from transactions.models import Transaction
from transactions.services import TransactionService
from django.shortcuts import redirect, render


class AccountViewSet(viewsets.ModelViewSet):
    serializer_class = AccountSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Account.objects.filter(user=self.request.user)
    
    @action(detail=True, methods=['get'])
    def transactions(self, request, pk=None):
        account = self.get_object()
        transactions = Transaction.objects.filter(
            Q(from_account=account) | Q(to_account=account)
        ).order_by('-created_at')[:50]
        serializer = TransactionSerializer(transactions, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        accounts = self.get_queryset()
        total_balance = accounts.aggregate(total=Sum('balance'))['total'] or 0
        
        # Recent transactions across all accounts
        recent_transactions = Transaction.objects.filter(
            Q(from_account__in=accounts) | Q(to_account__in=accounts)
        ).order_by('-created_at')[:10]
        
        return Response({
            'total_balance': total_balance,
            'account_count': accounts.count(),
            'recent_transactions': TransactionSerializer(recent_transactions, many=True).data
        })

class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user_accounts = Account.objects.filter(user=self.request.user)
        return Transaction.objects.filter(
            Q(from_account__in=user_accounts) | Q(to_account__in=user_accounts)
        ).order_by('-created_at')
    
    @action(detail=False, methods=['post'])
    def transfer(self, request):
        serializer = TransferSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            try:
                transaction = TransactionService.transfer(
                    from_account=serializer.validated_data['from_account'],
                    to_account_number=serializer.validated_data['to_account_number'],
                    amount=serializer.validated_data['amount'],
                    description=serializer.validated_data.get('description', '')
                )
                return Response(
                    TransactionSerializer(transaction).data,
                    status=status.HTTP_201_CREATED
                )
            except ValueError as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def analytics(self, request):
        """Transaction analytics for dashboard"""
        thirty_days_ago = timezone.now() - timedelta(days=30)
        user_accounts = Account.objects.filter(user=self.request.user)
        
        transactions = Transaction.objects.filter(
            Q(from_account__in=user_accounts) | Q(to_account__in=user_accounts),
            created_at__gte=thirty_days_ago,
            status='completed'
        )
        
        # Spending by category/type
        spending_by_type = transactions.filter(
            from_account__in=user_accounts
        ).values('transaction_type').annotate(
            total=Sum('amount')
        )
        
        # Monthly income vs expenses
        monthly_summary = transactions.extra({
            'month': "strftime('%%Y-%%m', created_at)"
        }).values('month').annotate(
            income=Sum('amount', filter=Q(to_account__in=user_accounts)),
            expenses=Sum('amount', filter=Q(from_account__in=user_accounts))
        )
        
        return Response({
            'spending_by_type': list(spending_by_type),
            'monthly_summary': list(monthly_summary)
        })

class AuthViewSet(viewsets.ViewSet):
    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def login(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            refresh = RefreshToken.for_user(user)
            
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': UserSerializer(user).data
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)