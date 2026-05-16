from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.template.loader import render_to_string
from decimal import Decimal, InvalidOperation

from .models import Invoice, InvoiceItem, Payment
from tickets.models import RepairTicket
from accounts.decorators import manager_required
from notifications.services import send_invoice_email


@login_required
def invoice_list(request):
    """Staff view — all invoices with search and filter."""
    queryset = Invoice.objects.select_related('customer', 'ticket')

    search = request.GET.get('q', '').strip()
    if search:
        queryset = queryset.filter(
            Q(invoice_number__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(ticket__ticket_id__icontains=search)
        )

    status = request.GET.get('status', '').strip()
    if status and status in dict(Invoice.PaymentStatus.choices):
        queryset = queryset.filter(payment_status=status)

    paginator = Paginator(queryset, 20)
    page = request.GET.get('page', 1)
    invoices = paginator.get_page(page)

    context = {
        'active_nav': 'invoices',
        'invoices': invoices,
        'search': search,
        'status_filter': status,
        'total_count': paginator.count,
        'statuses': Invoice.PaymentStatus.choices,
    }
    return render(request, 'billing/list.html', context)


@login_required
def invoice_create(request, ticket_pk):
    """Create a new invoice from a ticket."""
    ticket = get_object_or_404(RepairTicket, pk=ticket_pk)

    # Check if invoice already exists
    if hasattr(ticket, 'invoice'):
        messages.info(request, f'Invoice already exists for ticket {ticket.ticket_id}.')
        return redirect('billing:invoice_detail', pk=ticket.invoice.pk)

    if request.method == 'POST':
        invoice = Invoice.objects.create(
            ticket=ticket,
            customer=ticket.customer,
            created_by=request.user,
            notes=request.POST.get('notes', ''),
        )

        # Add line items
        descriptions = request.POST.getlist('item_description')
        quantities = request.POST.getlist('item_qty')
        prices = request.POST.getlist('item_price')

        for desc, qty, price in zip(descriptions, quantities, prices):
            if desc.strip() and price.strip():
                try:
                    q = int(qty) if qty else 1
                    p = Decimal(price)
                    InvoiceItem.objects.create(
                        invoice=invoice,
                        description=desc.strip(),
                        quantity=q,
                        unit_price=p,
                    )
                except (ValueError, InvalidOperation):
                    continue

        # Calculate totals
        invoice.calculate_totals()
        invoice.save()

        messages.success(request, f'Invoice {invoice.invoice_number} created successfully.')

        # Send invoice email to customer
        try:
            send_invoice_email(invoice)
        except Exception:
            pass

        return redirect('billing:invoice_detail', pk=invoice.pk)

    context = {
        'active_nav': 'invoices',
        'ticket': ticket,
    }
    return render(request, 'billing/create.html', context)


@login_required
def invoice_detail(request, pk):
    """View invoice details with line items and payments."""
    invoice = get_object_or_404(
        Invoice.objects.select_related('customer', 'ticket', 'created_by'),
        pk=pk,
    )
    items = invoice.items.all()
    payments = invoice.payments.select_related('recorded_by').all()

    context = {
        'active_nav': 'invoices',
        'invoice': invoice,
        'items': items,
        'payments': payments,
        'payment_methods': Payment.Method.choices,
    }
    return render(request, 'billing/detail.html', context)


@login_required
def record_payment(request, invoice_pk):
    """Record a payment against an invoice."""
    invoice = get_object_or_404(Invoice, pk=invoice_pk)

    if request.method == 'POST':
        try:
            amount = Decimal(request.POST.get('amount', '0'))
        except InvalidOperation:
            messages.error(request, 'Invalid payment amount.')
            return redirect('billing:invoice_detail', pk=invoice.pk)

        method = request.POST.get('method', 'cash')
        notes = request.POST.get('notes', '')

        if amount <= 0:
            messages.error(request, 'Payment amount must be positive.')
            return redirect('billing:invoice_detail', pk=invoice.pk)

        Payment.objects.create(
            invoice=invoice,
            amount=amount,
            method=method,
            recorded_by=request.user,
            notes=notes,
        )

        # Update amount paid and status
        total_paid = sum(p.amount for p in invoice.payments.all())
        invoice.amount_paid = total_paid

        if total_paid >= invoice.total:
            invoice.payment_status = Invoice.PaymentStatus.PAID
        elif total_paid > 0:
            invoice.payment_status = Invoice.PaymentStatus.PARTIAL
        else:
            invoice.payment_status = Invoice.PaymentStatus.PENDING

        invoice.save()
        messages.success(request, f'Payment of ₹{amount} recorded successfully.')

    return redirect('billing:invoice_detail', pk=invoice.pk)


@login_required
def invoice_pdf(request, pk):
    """Generate and download PDF invoice via WeasyPrint."""
    invoice = get_object_or_404(
        Invoice.objects.select_related('customer', 'ticket', 'created_by'),
        pk=pk,
    )
    items = invoice.items.all()

    html_string = render_to_string('billing/invoice_pdf.html', {
        'invoice': invoice,
        'items': items,
    })

    try:
        from weasyprint import HTML
        pdf = HTML(string=html_string).write_pdf()
        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="{invoice.invoice_number}.pdf"'
        return response
    except Exception as e:
        messages.error(request, f'PDF generation failed: {e}')
        return redirect('billing:invoice_detail', pk=invoice.pk)


@login_required
def billing_csv_export(request):
    """Export all invoices as CSV for reporting."""
    import csv

    invoices = Invoice.objects.select_related('customer', 'ticket').order_by('-created_at')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="invoices_export.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Invoice #', 'Date', 'Customer', 'Email', 'Phone',
        'Ticket ID', 'Device', 'Subtotal', 'Tax', 'Total',
        'Amount Paid', 'Balance Due', 'Status',
    ])

    for inv in invoices:
        writer.writerow([
            inv.invoice_number,
            inv.created_at.strftime('%Y-%m-%d'),
            inv.customer.full_name,
            inv.customer.email,
            inv.customer.phone,
            inv.ticket.ticket_id,
            inv.ticket.brand_model,
            inv.subtotal,
            inv.tax_amount,
            inv.total,
            inv.amount_paid,
            inv.balance_due,
            inv.get_payment_status_display(),
        ])

    return response
