# banking-in-django
website: https://netcomlimitedsystems.pythonanywhere.com
A modern, secure, and feature-rich online banking system built with Django that provides a seamless banking experience with advanced security features and intuitive user interface.

🌟 Features
🛡️ Security Features
256-bit SSL Encryption for all data transmission

Multi-factor Authentication and biometric login support

Real-time Fraud Detection and prevention systems

FDIC Insurance up to $250,000 per account

Regular Security Audits and penetration testing

💼 Account Management
Create and manage multiple bank accounts

Account status monitoring (active, inactive, frozen)

High-yield savings accounts

Account statements and transaction history

💸 Transaction Services
Instant Transfers between accounts

Deposit & Withdrawal operations

Scheduled Payments (one-time, daily, weekly, monthly)

Transaction Analytics and spending insights

Real-time balance updates

📱 User Experience
Responsive design with Bootstrap 5

Mobile-first approach

Intuitive dashboard and navigation

Real-time notifications

Dark/Light mode support

🔧 Technical Features
Django Channels for WebSocket support

REST API endpoints

Real-time transaction notifications

Advanced search and filtering

PDF statement generation

🚀 Quick Start
Prerequisites
Python 3.13+

Django 4.2.7

Redis (for WebSocket support)

MySQL/SQLite database

Installation
Clone the repository

bash
git clone https://github.com/yourusername/securebank.git
cd securebank
Create virtual environment

bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
Install dependencies

bash
pip install -r requirements.txt
Configure environment variables

bash
cp .env.example .env
# Edit .env with your configuration
Run migrations

bash
python manage.py makemigrations
python manage.py migrate
Create superuser

bash
python manage.py createsuperuser
Collect static files

bash
python manage.py collectstatic
Run development server

bash
python manage.py runserver
Visit http://localhost:8000 to access the application.

⚙️ Configuration
Environment Variables
Create a .env file in the project root:

env
DEBUG=False
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1,yourdomain.com

# Database
DB_ENGINE=django.db.backends.sqlite3
DB_NAME=db.sqlite3

# For MySQL
# DB_ENGINE=django.db.backends.mysql
# DB_NAME=your_db_name
# DB_USER=your_db_user
# DB_PASSWORD=your_db_password
# DB_HOST=localhost
# DB_PORT=3306

# Email Configuration
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
Django Settings
Key settings in bank_project/settings.py:

python
# Security
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Static files
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Authentication
LOGIN_REDIRECT_URL = 'accounts:account_list'
LOGOUT_REDIRECT_URL = 'accounts:login'
LOGIN_URL = 'accounts:login'
📁 Project Structure
text
bank_project/
├── accounts/                 # User authentication & account management
│   ├── models.py            # User, Account models
│   ├── views.py             # Authentication views
│   ├── forms.py             # User registration & login forms
│   └── urls.py              # Account-related URLs
├── transactions/            # Financial transactions
│   ├── models.py            # Transaction, ScheduledPayment models
│   ├── views.py             # Transaction views
│   ├── services.py          # Business logic services
│   ├── forms.py             # Transaction forms
│   └── urls.py              # Transaction URLs
├── bank_project/            # Project configuration
│   ├── settings.py          # Django settings
│   ├── urls.py              # Main URL configuration
│   └── wsgi.py              # WSGI configuration
├── static/                  # Static files (CSS, JS, images)
│   ├── css/
│   ├── js/
│   └── images/
├── media/                   # User-uploaded files
│   └── ceo_images/          # CEO profile images
├── templates/               # Django templates
│   ├── base.html            # Base template
│   ├── accounts/            # Account templates
│   └── transactions/        # Transaction templates
└── requirements.txt         # Python dependencies
🗄️ Database Models
Core Models
User Model
Custom user model with extended fields

Profile information and preferences

Authentication and authorization

Account Model
python
class Account(models.Model):
    ACCOUNT_TYPES = (
        ('checking', 'Checking'),
        ('savings', 'Savings'),
        ('business', 'Business'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    account_number = models.CharField(max_length=20, unique=True)
    account_type = models.CharField(max_length=10, choices=ACCOUNT_TYPES)
    balance = models.DecimalField(max_digits=15, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
Transaction Model
python
class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('deposit', 'Deposit'),
        ('withdrawal', 'Withdrawal'),
        ('transfer', 'Transfer'),
    )
    transaction_id = models.CharField(max_length=50, unique=True)
    from_account = models.ForeignKey(Account, related_name='sent_transactions')
    to_account = models.ForeignKey(Account, related_name='received_transactions')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
🔒 Security Implementation
Transaction Security
python
class TransactionService:
    @staticmethod
    @db_transaction.atomic
    def transfer(from_account, to_account_number, amount, description=""):
        """
        Atomic transfer operation with proper locking
        to prevent race conditions
        """
        # Account locking to prevent concurrent modifications
        accounts = Account.objects.select_for_update().filter(
            pk__in=[from_account.pk, to_account.pk]
        )
        # Balance validation and updates
        # WebSocket notifications
Authentication Security
Password hashing with PBKDF2

Session management with secure cookies

CSRF protection

XSS prevention

SQL injection protection

🌐 API Endpoints
Authentication
POST /api/auth/login/ - User login

POST /api/auth/register/ - User registration

POST /api/auth/logout/ - User logout

Accounts
GET /api/accounts/ - List user accounts

POST /api/accounts/create/ - Create new account

GET /api/accounts/{id}/ - Account details

Transactions
GET /api/transactions/ - Transaction history

POST /api/transactions/transfer/ - Transfer funds

POST /api/transactions/deposit/ - Deposit funds

POST /api/transactions/withdraw/ - Withdraw funds

🚀 Deployment
PythonAnywhere Deployment
Upload your code to PythonAnywhere

Configure virtual environment

Set up MySQL database (or use SQLite)

Configure WSGI file

Update settings for production

Run migrations and collect static files

Production WSGI Configuration
python
# /var/www/yourdomain_com_wsgi.py
import os
import sys

path = '/home/yourusername/bank_project'
if path not in sys.path:
    sys.path.append(path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'bank_project.settings'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
Production Checklist
Set DEBUG = False

Configure ALLOWED_HOSTS

Set up production database

Configure static and media files

Set up SSL certificate

Configure email backend

Set up monitoring and logging

🧪 Testing
Run the test suite:

bash
python manage.py test accounts transactions
Test coverage includes:

User authentication and registration

Account creation and management

Transaction operations (transfer, deposit, withdrawal)

Security features and validations

🐛 Troubleshooting
Common Issues
Media files not loading in production

Configure web server to serve media files

Check file permissions

Verify MEDIA_ROOT and MEDIA_URL settings

Static files not loading

Run python manage.py collectstatic

Check STATIC_ROOT configuration

Verify web server static file configuration

Database connection issues

Verify database credentials

Check database server status

Ensure proper migrations

WebSocket connections failing

Verify Redis server is running

Check Django Channels configuration

Verify ASGI setup

🤝 Contributing
Fork the repository

Create a feature branch (git checkout -b feature/amazing-feature)

Commit your changes (git commit -m 'Add some amazing feature')

Push to the branch (git push origin feature/amazing-feature)

Open a Pull Request

Development Setup
bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
python manage.py test

# Check code style
flake8 .

# Run security checks
python manage.py check --deploy
📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

🙏 Acknowledgments
Django framework and community

Bootstrap for frontend components

Font Awesome for icons

PythonAnywhere for hosting support

All contributors and testers

📞 Support
For support and questions:

Create an issue on GitHub

Email: support@securebank.com

Documentation: docs.securebank.com

Built with ❤️ using Django and modern web technologies
