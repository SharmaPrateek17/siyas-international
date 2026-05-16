"""
Customers app — Customer records and contact information.
"""

from django.db import models
from core.models import TimeStampedModel


class Customer(TimeStampedModel):
    """Customer record — auto-created or matched on form submission."""

    full_name = models.CharField(max_length=200, db_index=True)
    email = models.EmailField(db_index=True)
    phone = models.CharField(max_length=20, db_index=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Customer'
        verbose_name_plural = 'Customers'

    def __str__(self):
        return f'{self.full_name} ({self.phone})'

    @property
    def total_repairs(self):
        return self.tickets.count()

    @property
    def active_repairs(self):
        return self.tickets.exclude(status__in=['resolved', 'rejected']).count()
