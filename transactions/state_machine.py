from django.db import transaction as db_transaction
from django_fsm import FSMField, transition
from django.db import models
import uuid

class TransactionStateMachine(models.Model):
    STATE_CHOICES = (
        ('draft', 'Draft'),
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('reversed', 'Reversed'),
    )
    
    state = FSMField(default='draft', protected=True, choices=STATE_CHOICES)
    
    class Meta:
        abstract = True

    @transition(field=state, source='draft', target='pending')
    def submit(self):
        """Submit transaction for processing"""
        pass

    @transition(field=state, source='pending', target='processing')
    def process(self):
        """Start processing transaction"""
        pass

    @transition(field=state, source='processing', target='completed')
    def complete(self):
        """Complete transaction successfully"""
        pass

    @transition(field=state, source=['pending', 'processing'], target='failed')
    def fail(self, reason=""):
        """Mark transaction as failed"""
        self.failure_reason = reason

    @transition(field=state, source=['pending', 'processing'], target='cancelled')
    def cancel(self, reason=""):
        """Cancel transaction"""
        self.cancellation_reason = reason

    @transition(field=state, source='completed', target='reversed')
    def reverse(self):
        """Reverse a completed transaction"""
        pass