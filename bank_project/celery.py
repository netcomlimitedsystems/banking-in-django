import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bank_project.settings')

app = Celery('bank_project')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'calculate-daily-interest': {
        'task': 'accounts.tasks.calculate_daily_interest',
        'schedule': crontab(hour=0, minute=0),  # Run daily at midnight
    },
    'process-scheduled-payments': {
        'task': 'transactions.tasks.process_scheduled_payments',
        'schedule': crontab(hour=6, minute=0),  # Run daily at 6 AM
    },
    'generate-monthly-statements': {
        'task': 'accounts.tasks.generate_monthly_statements',
        'schedule': crontab(0, 0, day_of_month='1'),  # Run on 1st of every month
    },
}