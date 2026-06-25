from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from django.http import Http404

from .models import RepairTicket, DeviceImage, TicketStatusLog
from customers.models import Customer
from accounts.models import StaffUser
from notifications.services import (
    send_ticket_created_email,
    send_status_changed_email,
    generate_qr_code_base64,
    get_tracking_url,
)


def repair_intake(request):
    """Public-facing repair intake form — used on tablet or website."""
    if request.method == 'POST':
        # Customer fields
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        device_type = request.POST.get('device_type', '').strip()
        brand_model = request.POST.get('brand_model', '').strip()
        problem_description = request.POST.get('problem_description', '').strip()

        # Validation
        errors = []
        if not full_name:
            errors.append('Full name is required.')
        if not email:
            errors.append('Email is required.')
        if not phone:
            errors.append('Phone number is required.')
        if not device_type:
            errors.append('Device type is required.')
        if not brand_model:
            errors.append('Device brand/model is required.')
        if not problem_description:
            errors.append('Problem description is required.')

        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'tickets/intake.html', {
                'form_data': request.POST,
                'device_types': RepairTicket.DeviceType.choices,
            })

        # Find or create customer
        customer, created = Customer.objects.get_or_create(
            email=email,
            defaults={'full_name': full_name, 'phone': phone}
        )
        if not created:
            # Update name/phone if customer already exists
            customer.full_name = full_name
            customer.phone = phone
            customer.save()

        # Create ticket
        ticket = RepairTicket.objects.create(
            customer=customer,
            device_type=device_type,
            brand_model=brand_model,
            problem_description=problem_description,
        )

        # Handle uploaded images (up to 3)
        images = request.FILES.getlist('device_images')
        for img in images[:3]:
            if img.size <= 5 * 1024 * 1024:  # Max 5MB
                DeviceImage.objects.create(ticket=ticket, image=img)

        # Create initial status log
        TicketStatusLog.objects.create(
            ticket=ticket,
            old_status=RepairTicket.Status.ON_REVIEW,
            new_status=RepairTicket.Status.ON_REVIEW,
            note='Repair request submitted by customer.',
        )

        # Send confirmation email (non-blocking — failures logged)
        try:
            send_ticket_created_email(ticket)
        except Exception:
            pass  # Email failure shouldn't block form submission

        return redirect('tickets:intake_success', tracking_uuid=ticket.tracking_uuid)

    context = {
        'device_types': RepairTicket.DeviceType.choices,
    }
    return render(request, 'tickets/intake.html', context)


def intake_success(request, tracking_uuid):
    """Success page shown after form submission with tracking UUID."""
    ticket = get_object_or_404(RepairTicket, tracking_uuid=tracking_uuid)
    tracking_url = get_tracking_url(ticket)
    qr_base64 = generate_qr_code_base64(tracking_url)
    return render(request, 'tickets/intake_success.html', {
        'ticket': ticket,
        'qr_base64': qr_base64,
        'tracking_url': tracking_url,
    })


def public_tracking(request, tracking_uuid):
    """Public tracking page — customer views repair status (no login needed)."""
    ticket = get_object_or_404(
        RepairTicket.objects.select_related('customer', 'assigned_to'),
        tracking_uuid=tracking_uuid,
    )
    status_logs = ticket.status_logs.select_related('changed_by').order_by('timestamp')

    context = {
        'ticket': ticket,
        'status_logs': status_logs,
    }
    return render(request, 'tickets/public_tracking.html', context)


# ─── Staff views ──────────────────────────────────

@login_required
def ticket_list(request):
    """Staff view — tickets with search, filter by status. Technicians see only assigned tickets."""
    from datetime import datetime
    queryset = RepairTicket.objects.select_related('customer', 'assigned_to')

    # Technicians only see their own assigned tickets
    if request.user.is_technician:
        queryset = queryset.filter(assigned_to=request.user)

    # Search
    search = request.GET.get('q', '').strip()
    if search:
        queryset = queryset.filter(
            Q(ticket_id__icontains=search) |
            Q(customer__full_name__icontains=search) |
            Q(brand_model__icontains=search) |
            Q(customer__email__icontains=search) |
            Q(customer__phone__icontains=search)
        )

    # Status filter
    status = request.GET.get('status', '').strip()
    if status and status in dict(RepairTicket.Status.choices):
        queryset = queryset.filter(status=status)

    # Date range filter
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()
    if date_from:
        try:
            queryset = queryset.filter(created_at__date__gte=datetime.strptime(date_from, '%Y-%m-%d').date())
        except ValueError:
            date_from = ''
    if date_to:
        try:
            queryset = queryset.filter(created_at__date__lte=datetime.strptime(date_to, '%Y-%m-%d').date())
        except ValueError:
            date_to = ''

    # Technician filter (manager only)
    technician_filter = request.GET.get('technician', '').strip()
    if technician_filter and request.user.is_manager:
        if technician_filter == 'unassigned':
            queryset = queryset.filter(assigned_to__isnull=True)
        else:
            try:
                queryset = queryset.filter(assigned_to_id=int(technician_filter))
            except ValueError:
                technician_filter = ''

    # Payment status filter (via linked invoice)
    payment_status = request.GET.get('payment_status', '').strip()
    if payment_status:
        if payment_status == 'no_invoice':
            queryset = queryset.filter(invoice__isnull=True)
        else:
            from billing.models import Invoice as InvoiceModel
            if payment_status in dict(InvoiceModel.PaymentStatus.choices):
                queryset = queryset.filter(invoice__payment_status=payment_status)

    # Sort
    sort = request.GET.get('sort', '-created_at')
    if sort in ('created_at', '-created_at', 'status', '-status', 'estimated_cost', '-estimated_cost'):
        queryset = queryset.order_by(sort)

    # Pagination
    paginator = Paginator(queryset, 20)
    page = request.GET.get('page', 1)
    tickets = paginator.get_page(page)

    # Get technician list for filter dropdown (manager only)
    technicians = StaffUser.objects.filter(role='technician', is_active=True) if request.user.is_manager else []

    from billing.models import Invoice as InvoiceModel
    context = {
        'active_nav': 'tickets',
        'tickets': tickets,
        'search': search,
        'status_filter': status,
        'date_from': date_from,
        'date_to': date_to,
        'technician_filter': technician_filter,
        'payment_status_filter': payment_status,
        'sort': sort,
        'total_count': paginator.count,
        'statuses': RepairTicket.Status.choices,
        'technicians': technicians,
        'payment_statuses': list(InvoiceModel.PaymentStatus.choices) + [('no_invoice', 'No Invoice')],
    }
    return render(request, 'tickets/list.html', context)



@login_required
def ticket_detail(request, pk):
    """Staff view — individual ticket details with status update."""
    ticket = get_object_or_404(
        RepairTicket.objects.select_related('customer', 'assigned_to'),
        pk=pk,
    )
    images = ticket.images.all()
    status_logs = ticket.status_logs.select_related('changed_by').order_by('-timestamp')
    technicians = StaffUser.objects.filter(role='technician', is_active=True)

    context = {
        'active_nav': 'tickets',
        'ticket': ticket,
        'images': images,
        'status_logs': status_logs,
        'technicians': technicians,
        'statuses': RepairTicket.Status.choices,
    }
    return render(request, 'tickets/detail.html', context)


@login_required
def ticket_update(request, pk):
    """Staff action — update ticket status, assignment, cost, notes."""
    ticket = get_object_or_404(RepairTicket, pk=pk)

    if request.method == 'POST':
        new_status = request.POST.get('status', ticket.status)
        assigned_to_id = request.POST.get('assigned_to', '')
        estimated_cost = request.POST.get('estimated_cost', '')
        internal_notes = request.POST.get('internal_notes', '')
        status_note = request.POST.get('status_note', '').strip()

        # Log status change
        if new_status != ticket.status:
            # Validate note is provided when changing status
            if not status_note:
                messages.error(request, 'A note is required when changing the ticket status.')
                return redirect('tickets:detail', pk=ticket.pk)

            old_status = ticket.status
            TicketStatusLog.objects.create(
                ticket=ticket,
                old_status=old_status,
                new_status=new_status,
                changed_by=request.user,
                note=status_note,
            )
            ticket.status = new_status

            # Send status change email
            try:
                send_status_changed_email(ticket, old_status, new_status, status_note)
            except Exception:
                pass

        # Assign technician
        if assigned_to_id:
            try:
                ticket.assigned_to = StaffUser.objects.get(pk=int(assigned_to_id))
            except (StaffUser.DoesNotExist, ValueError):
                pass

        # Update cost
        if estimated_cost:
            try:
                ticket.estimated_cost = float(estimated_cost)
            except ValueError:
                pass

        # Update notes
        if internal_notes:
            ticket.internal_notes = internal_notes

        ticket.save()
        messages.success(request, f'Ticket {ticket.ticket_id} updated successfully.')
        return redirect('tickets:detail', pk=ticket.pk)

    return redirect('tickets:detail', pk=ticket.pk)
