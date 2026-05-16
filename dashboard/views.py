from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Q
from django.utils import timezone

from tickets.models import RepairTicket
from billing.models import Invoice, Payment
from customers.models import Customer


@login_required
def dashboard_index(request):
    today = timezone.now().date()

    # Ticket stats
    total_tickets = RepairTicket.objects.count()
    open_tickets = RepairTicket.objects.filter(
        status__in=[RepairTicket.Status.ON_REVIEW, RepairTicket.Status.IN_PROGRESS]
    ).count()
    resolved_today = RepairTicket.objects.filter(
        status=RepairTicket.Status.RESOLVED,
        updated_at__date=today,
    ).count()

    # Revenue
    total_revenue = Payment.objects.aggregate(
        total=Sum('amount')
    )['total'] or 0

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
        'recent_tickets': recent_tickets,
    }
    return render(request, 'dashboard/index.html', context)
