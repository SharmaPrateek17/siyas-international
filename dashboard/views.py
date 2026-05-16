import csv
import json
from datetime import timedelta
from django.shortcuts import render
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

    # Ticket stats
    total_tickets = RepairTicket.objects.count()
    open_tickets = RepairTicket.objects.filter(
        status__in=[RepairTicket.Status.ON_REVIEW, RepairTicket.Status.IN_PROGRESS]
    ).count()
    resolved_today = RepairTicket.objects.filter(
        status=RepairTicket.Status.RESOLVED,
        updated_at__date=today,
    ).count()
    total_customers = Customer.objects.count()

    # Revenue
    total_revenue = Payment.objects.aggregate(
        total=Sum('amount')
    )['total'] or 0
    pending_payments = Invoice.objects.filter(
        payment_status__in=[Invoice.PaymentStatus.PENDING, Invoice.PaymentStatus.PARTIAL]
    ).aggregate(total=Sum('total'))['total'] or 0

    # Ticket volume chart data (last 30 days)
    ticket_dates = (
        RepairTicket.objects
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
    revenue_dates = (
        Payment.objects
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

    # Status breakdown for donut chart
    status_counts = (
        RepairTicket.objects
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

    # Recent tickets
    recent_tickets = RepairTicket.objects.select_related(
        'customer', 'assigned_to'
    ).order_by('-created_at')[:5]

    context = {
        'active_nav': 'dashboard',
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
