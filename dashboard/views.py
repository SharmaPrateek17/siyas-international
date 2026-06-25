import csv
import json
from datetime import timedelta
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone

from tickets.models import RepairTicket
from billing.models import Invoice, Payment
from customers.models import Customer


@login_required
def dashboard_index(request):
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)
    is_technician = request.user.is_technician

    # Base querysets — technicians scoped to their own tickets only
    if is_technician:
        ticket_qs = RepairTicket.objects.filter(assigned_to=request.user)
    else:
        ticket_qs = RepairTicket.objects.all()

    # Ticket stats
    total_tickets = ticket_qs.count()
    open_tickets = ticket_qs.filter(
        status__in=[RepairTicket.Status.ON_REVIEW, RepairTicket.Status.IN_PROGRESS]
    ).count()
    resolved_today = ticket_qs.filter(
        status=RepairTicket.Status.RESOLVED,
        updated_at__date=today,
    ).count()

    # Managers see global customer / revenue stats; technicians see their own
    if is_technician:
        total_customers = ticket_qs.values('customer').distinct().count()
        # Revenue from invoices linked to their tickets
        ticket_ids = ticket_qs.values_list('id', flat=True)
        total_revenue = Payment.objects.filter(
            invoice__ticket_id__in=ticket_ids
        ).aggregate(total=Sum('amount'))['total'] or 0
        pending_payments = Invoice.objects.filter(
            ticket_id__in=ticket_ids,
            payment_status__in=[Invoice.PaymentStatus.PENDING, Invoice.PaymentStatus.PARTIAL]
        ).aggregate(total=Sum('total'))['total'] or 0
    else:
        total_customers = Customer.objects.count()
        total_revenue = Payment.objects.aggregate(total=Sum('amount'))['total'] or 0
        pending_payments = Invoice.objects.filter(
            payment_status__in=[Invoice.PaymentStatus.PENDING, Invoice.PaymentStatus.PARTIAL]
        ).aggregate(total=Sum('total'))['total'] or 0

    # Ticket volume chart data (last 30 days)
    ticket_dates = (
        ticket_qs
        .filter(created_at__date__gte=thirty_days_ago)
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(count=Count('id'))
        .order_by('day')
    )
    chart_labels = []
    chart_data = []
    for entry in ticket_dates:
        chart_labels.append(entry['day'].strftime('%d %b'))
        chart_data.append(entry['count'])

    # Revenue chart (last 30 days by payment date)
    if is_technician:
        rev_qs = Payment.objects.filter(invoice__ticket_id__in=ticket_ids)
    else:
        rev_qs = Payment.objects
    revenue_dates = (
        rev_qs
        .filter(created_at__date__gte=thirty_days_ago)
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(total=Sum('amount'))
        .order_by('day')
    )
    revenue_labels = []
    revenue_data = []
    for entry in revenue_dates:
        revenue_labels.append(entry['day'].strftime('%d %b'))
        revenue_data.append(float(entry['total']))

    # Status breakdown for donut chart (scoped)
    status_counts = (
        ticket_qs
        .values('status')
        .annotate(count=Count('id'))
        .order_by('status')
    )
    status_labels = []
    status_data = []
    status_colors = {
        'on_review': '#f59e0b',
        'in_progress': '#3b82f6',
        'resolved': '#10b981',
        'rejected': '#ef4444',
    }
    status_bg = []
    for entry in status_counts:
        status_labels.append(dict(RepairTicket.Status.choices).get(entry['status'], entry['status']))
        status_data.append(entry['count'])
        status_bg.append(status_colors.get(entry['status'], '#94a3b8'))

    # Recent tickets (scoped)
    recent_tickets = ticket_qs.select_related(
        'customer', 'assigned_to'
    ).order_by('-created_at')[:5]

    context = {
        'active_nav': 'dashboard',
        'is_technician': is_technician,
        'total_tickets': total_tickets,
        'open_tickets': open_tickets,
        'resolved_today': resolved_today,
        'total_revenue': total_revenue,
        'total_customers': total_customers,
        'pending_payments': pending_payments,
        'recent_tickets': recent_tickets,
        # Chart data (JSON-safe)
        'chart_labels': json.dumps(chart_labels),
        'chart_data': json.dumps(chart_data),
        'revenue_labels': json.dumps(revenue_labels),
        'revenue_data': json.dumps(revenue_data),
        'status_labels': json.dumps(status_labels),
        'status_data': json.dumps(status_data),
        'status_bg': json.dumps(status_bg),
    }
    return render(request, 'dashboard/index.html', context)


@login_required
def tickets_csv_export(request):
    """Export all tickets as CSV."""
    tickets = RepairTicket.objects.select_related('customer', 'assigned_to').order_by('-created_at')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="tickets_export.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Ticket ID', 'Date', 'Customer', 'Email', 'Phone',
        'Device Type', 'Brand/Model', 'Status', 'Assigned To',
        'Estimated Cost', 'Problem Description',
    ])

    for t in tickets:
        writer.writerow([
            t.ticket_id,
            t.created_at.strftime('%Y-%m-%d'),
            t.customer.full_name,
            t.customer.email,
            t.customer.phone,
            t.get_device_type_display(),
            t.brand_model,
            t.get_status_display(),
            t.assigned_to.get_full_name() if t.assigned_to else '',
            t.estimated_cost or '',
            t.problem_description[:100],
        ])

    return response


@login_required
def dashboard_pdf_report(request):
    """Generate a PDF summary report of the shop's current performance."""
    today = timezone.now().date()
    thirty_days_ago = today - timedelta(days=30)

    total_tickets = RepairTicket.objects.count()
    open_tickets = RepairTicket.objects.filter(
        status__in=[RepairTicket.Status.ON_REVIEW, RepairTicket.Status.IN_PROGRESS]
    ).count()
    resolved_today = RepairTicket.objects.filter(
        status=RepairTicket.Status.RESOLVED,
        updated_at__date=today,
    ).count()
    total_customers = Customer.objects.count()
    total_revenue = Payment.objects.aggregate(total=Sum('amount'))['total'] or 0
    pending_payments = Invoice.objects.filter(
        payment_status__in=[Invoice.PaymentStatus.PENDING, Invoice.PaymentStatus.PARTIAL]
    ).aggregate(total=Sum('total'))['total'] or 0

    # Status breakdown
    status_counts = (
        RepairTicket.objects
        .values('status')
        .annotate(count=Count('id'))
        .order_by('status')
    )
    status_breakdown = [
        {
            'label': dict(RepairTicket.Status.choices).get(s['status'], s['status']),
            'count': s['count'],
        }
        for s in status_counts
    ]

    # Recent invoices
    recent_invoices = Invoice.objects.select_related('customer', 'ticket').order_by('-created_at')[:10]

    # Recent tickets
    recent_tickets = RepairTicket.objects.select_related('customer', 'assigned_to').order_by('-created_at')[:10]

    html_string = render_to_string('dashboard/report_pdf.html', {
        'today': today,
        'total_tickets': total_tickets,
        'open_tickets': open_tickets,
        'resolved_today': resolved_today,
        'total_customers': total_customers,
        'total_revenue': total_revenue,
        'pending_payments': pending_payments,
        'status_breakdown': status_breakdown,
        'recent_invoices': recent_invoices,
        'recent_tickets': recent_tickets,
        'thirty_days_ago': thirty_days_ago,
    })

    try:
        from weasyprint import HTML
        pdf = HTML(string=html_string).write_pdf()
        response = HttpResponse(pdf, content_type='application/pdf')
        filename = f"siya_report_{today.strftime('%Y%m%d')}.pdf"
        response['Content-Disposition'] = f'inline; filename="{filename}"'
        return response
    except Exception as e:
        from django.contrib import messages
        messages.error(request, f'PDF report generation failed: {e}')
        return redirect('dashboard:index')
