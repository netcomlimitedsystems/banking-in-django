from django.urls import path
from . import views

app_name = 'transactions'

urlpatterns = [
    # Transaction operations
    path('transfer/', views.TransferView.as_view(), name='transfer'),
    path('deposit/', views.DepositView.as_view(), name='deposit'),
    path('withdraw/', views.WithdrawView.as_view(), name='withdraw'),
    
    # History and analytics
    path('history/', views.TransactionHistoryView.as_view(), name='history'),
    path('analytics/', views.TransactionAnalyticsView.as_view(), name='analytics'),
    
    # Scheduled payments
    path('scheduled/', views.ScheduledPaymentListView.as_view(), name='scheduled_payments'),
    path('scheduled/create/', views.ScheduledPaymentCreateView.as_view(), name='scheduled_payment_create'),
    path('scheduled/<int:pk>/delete/', views.ScheduledPaymentDeleteView.as_view(), name='scheduled_payment_delete'),
    
    # Statements
    path('statement/generate/', views.GenerateStatementView.as_view(), name='generate_statement'),
]