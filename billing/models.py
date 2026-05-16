"""
Billing app — Invoices, line items, and payment tracking.
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from core.models import TimeStampedModel


class Invoice(TimeStampedModel):
    """Digital invoice generated from a resolved repair ticket."""

    class PaymentStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PAID = 'paid', 'Paid'
        PARTIAL = 'partial', 'Partial'

    # Invoice identification
    invoice_number = models.CharField(
        max_length=20, unique=True, db_index=True,
        help_text='Auto-generated: INV-YYYYMMDD-XXXX'
    )

    # Linked ticket and customer
    ticket = models.OneToOneField(
        'tickets.RepairTicket', on_delete=models.CASCADE,
        related_name='invoice'
    )
    customer = models.ForeignKey(
        'customers.Customer', on_delete=models.CASCADE,
        related_name='invoices'
    )

    # Amounts
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=18.00,
        help_text='GST rate percentage'
    )
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Payment
    payment_status = models.CharField(
        max_length=20, choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING, db_index=True
    )
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # PDF
    pdf_file = models.FileField(upload_to='invoices/%Y/%m/', blank=True)

    # Metadata
    notes = models.TextField(blank=True, default='')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='created_invoices'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Invoice'
        verbose_name_plural = 'Invoices'

    def __str__(self):
        return f'{self.invoice_number} — {self.customer.full_name} (₹{self.total})'

    @classmethod
    def generate_invoice_number(cls):
        """Generate unique invoice number: INV-YYYYMMDD-XXXX"""
        today = timezone.now().strftime('%Y%m%d')
        prefix = f'INV-{today}-'
        last_invoice = cls.objects.filter(
            invoice_number__startswith=prefix
        ).order_by('-invoice_number').first()

        if last_invoice:
            last_number = int(last_invoice.invoice_number.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1

        return f'{prefix}{new_number:04d}'

    def calculate_totals(self):
        """Recalculate subtotal, tax, and total from line items."""
        from decimal import Decimal
        items = self.items.all()
        self.subtotal = sum((item.amount for item in items), Decimal('0.00'))
        tax_rate = Decimal(str(self.tax_rate))
        self.tax_amount = (self.subtotal * tax_rate) / Decimal('100')
        self.total = self.subtotal + self.tax_amount

    @property
    def balance_due(self):
        """Remaining amount to be paid."""
        from decimal import Decimal
        return max(self.total - self.amount_paid, Decimal('0.00'))

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = self.generate_invoice_number()
        super().save(*args, **kwargs)


class InvoiceItem(models.Model):
    """Line item on an invoice (parts, labor, etc.)."""

    invoice = models.ForeignKey(
        Invoice, on_delete=models.CASCADE,
        related_name='items'
    )
    description = models.CharField(max_length=300)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ['id']
        verbose_name = 'Invoice Item'
        verbose_name_plural = 'Invoice Items'

    def __str__(self):
        return f'{self.description} — ₹{self.amount}'

    def save(self, *args, **kwargs):
        self.amount = self.quantity * self.unit_price
        super().save(*args, **kwargs)


class Payment(TimeStampedModel):
    """Payment record with audit trail."""

    class Method(models.TextChoices):
        CASH = 'cash', 'Cash'
        ONLINE = 'online', 'Online (UPI/Card)'

    invoice = models.ForeignKey(
        Invoice, on_delete=models.CASCADE,
        related_name='payments'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=Method.choices)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='recorded_payments'
    )
    date = models.DateField(default=timezone.now)
    notes = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'

    def __str__(self):
        return f'₹{self.amount} ({self.get_method_display()}) for {self.invoice.invoice_number}'
