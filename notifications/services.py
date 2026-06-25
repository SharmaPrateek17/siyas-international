"""
Notifications service — handles email sending and QR code generation.
"""

import qrcode
import io
import base64
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

from .models import EmailNotification


def generate_qr_code_base64(data):
    """Generate a QR code as a base64-encoded PNG string."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=8,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#1e293b", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def get_tracking_url(ticket):
    """Build the full public tracking URL for a ticket."""
    base = getattr(settings, 'SITE_URL', 'http://localhost:8000')
    return f"{base}/tickets/track/{ticket.tracking_uuid}/"


def send_ticket_created_email(ticket):
    """Send confirmation email when a ticket is created."""
    tracking_url = get_tracking_url(ticket)
    qr_base64 = generate_qr_code_base64(tracking_url)

    context = {
        'ticket': ticket,
        'customer': ticket.customer,
        'tracking_url': tracking_url,
        'qr_base64': qr_base64,
        'site_name': getattr(settings, 'SITE_NAME', "Siya's International"),
    }

    subject = f"Repair Request Received — {ticket.ticket_id}"
    text_content = render_to_string('notifications/emails/ticket_created.txt', context)
    html_content = render_to_string('notifications/emails/ticket_created.html', context)

    notification = EmailNotification.objects.create(
        ticket=ticket,
        notification_type=EmailNotification.NotificationType.TICKET_CREATED,
        recipient_email=ticket.customer.email,
        subject=subject,
        body=html_content,
    )

    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[ticket.customer.email],
        )
        msg.attach_alternative(html_content, "text/html")
        msg.send(fail_silently=False)
        notification.status = EmailNotification.Status.SENT
        notification.sent_at = timezone.now()
    except Exception as e:
        notification.status = EmailNotification.Status.FAILED
        notification.error_message = str(e)

    notification.save()
    return notification


def send_status_changed_email(ticket, old_status, new_status, note=''):
    """Send email when ticket status changes."""
    tracking_url = get_tracking_url(ticket)

    context = {
        'ticket': ticket,
        'customer': ticket.customer,
        'old_status': old_status,
        'new_status': new_status,
        'new_status_display': dict(ticket.Status.choices).get(new_status, new_status),
        'note': note,
        'tracking_url': tracking_url,
        'site_name': getattr(settings, 'SITE_NAME', "Siya's International"),
    }

    subject = f"Status Update — {ticket.ticket_id}: {context['new_status_display']}"
    text_content = render_to_string('notifications/emails/status_changed.txt', context)
    html_content = render_to_string('notifications/emails/status_changed.html', context)

    notification = EmailNotification.objects.create(
        ticket=ticket,
        notification_type=EmailNotification.NotificationType.STATUS_CHANGED,
        recipient_email=ticket.customer.email,
        subject=subject,
        body=html_content,
    )

    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[ticket.customer.email],
        )
        msg.attach_alternative(html_content, "text/html")
        msg.send(fail_silently=False)
        notification.status = EmailNotification.Status.SENT
        notification.sent_at = timezone.now()
    except Exception as e:
        notification.status = EmailNotification.Status.FAILED
        notification.error_message = str(e)

    notification.save()
    return notification


def send_invoice_email(invoice):
    """Send email when an invoice is created."""
    ticket = invoice.ticket
    tracking_url = get_tracking_url(ticket)

    context = {
        'invoice': invoice,
        'ticket': ticket,
        'customer': invoice.customer,
        'tracking_url': tracking_url,
        'site_name': getattr(settings, 'SITE_NAME', "Siya's International"),
    }

    site_name = getattr(settings, 'SITE_NAME', "Siya's International")
    subject = f"Invoice {invoice.invoice_number} - {site_name}"
    text_content = render_to_string('notifications/emails/invoice_sent.txt', context)
    html_content = render_to_string('notifications/emails/invoice_sent.html', context)

    notification = EmailNotification.objects.create(
        ticket=ticket,
        notification_type=EmailNotification.NotificationType.INVOICE_SENT,
        recipient_email=invoice.customer.email,
        subject=subject,
        body=html_content,
    )

    try:
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[invoice.customer.email],
        )
        msg.attach_alternative(html_content, "text/html")
        msg.send(fail_silently=False)
        notification.status = EmailNotification.Status.SENT
        notification.sent_at = timezone.now()
    except Exception as e:
        notification.status = EmailNotification.Status.FAILED
        notification.error_message = str(e)

    notification.save()
    return notification
