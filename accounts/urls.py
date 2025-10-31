from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from django.shortcuts import render
from django.views.generic import TemplateView


app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('', TemplateView.as_view(template_name='landing.html'), name='landing'),
    
    # Account management
    path('dashboard/', views.AccountListView.as_view(), name='account_list'),
    path('account/<int:pk>/', views.AccountDetailView.as_view(), name='account_detail'),
    path('account/create/', views.AccountCreateView.as_view(), name='account_create'),
    path('profile/', views.ProfileUpdateView.as_view(), name='profile_update'),
    
    # Beneficiary management
    path('beneficiaries/', views.BeneficiaryListView.as_view(), name='beneficiary_list'),
    path('beneficiaries/add/', views.BeneficiaryCreateView.as_view(), name='beneficiary_create'),
    path('beneficiaries/<int:pk>/delete/', views.BeneficiaryDeleteView.as_view(), name='beneficiary_delete'),
    
    # Simple transaction views
    path('deposit/', views.deposit_view, name='deposit'),
    path('withdraw/', views.withdraw_view, name='withdraw'),
]

# Password reset URLs
urlpatterns += [
    path('password-reset/', 
         auth_views.PasswordResetView.as_view(
             template_name='accounts/password_reset.html'
         ),
         name='password_reset'),
    path('password-reset/done/', 
         auth_views.PasswordResetDoneView.as_view(
             template_name='accounts/password_reset_done.html'
         ),
         name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/', 
         auth_views.PasswordResetConfirmView.as_view(
             template_name='accounts/password_reset_confirm.html'
         ),
         name='password_reset_confirm'),
    path('password-reset-complete/', 
         auth_views.PasswordResetCompleteView.as_view(
             template_name='accounts/password_reset_complete.html'
         ),
         name='password_reset_complete'),
]