from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone

from .models import Role


def theme_context(request):
    """Expose the active theme (based on the logged-in user's role) to templates."""
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated:
        theme = user.theme
    else:
        theme = {
            'name': 'theme-public',
            'label': 'AimSmile',
            'primary': '#2563eb',
            'accent': '#06b6d4',
            'gradient': 'linear-gradient(135deg, #2563eb 0%, #06b6d4 100%)',
            'icon': 'bi-hospital',
        }
    notifications = []
    if user is not None and user.is_authenticated:
        from clinic.models import (
            Appointment,
            AppointmentStatus,
            InventoryItem,
            Invoice,
            Payment,
            PaymentStatus,
        )
        today = timezone.localdate()
        if user.is_admin():
            pending_signups = get_user_model().objects.filter(
                signup_status='pending',
                is_active=False,
            ).count()
            if pending_signups:
                notifications.append({
                    'icon': 'bi-person-plus',
                    'text': f'{pending_signups} account registration(s) awaiting review',
                    'url': '/manage/users/',
                })
            pending_payments = Payment.objects.filter(
                status=PaymentStatus.PENDING
            ).count()
            if pending_payments:
                notifications.append({
                    'icon': 'bi-credit-card',
                    'text': f'{pending_payments} payment(s) awaiting verification',
                    'url': '/app/invoices/',
                })
            low_stock = InventoryItem.objects.filter(
                quantity__lte=models.F('reorder_level')
            ).count()
            if low_stock:
                notifications.append({
                    'icon': 'bi-box-seam',
                    'text': f'{low_stock} inventory item(s) at reorder level',
                    'url': '/manage/inventory/',
                })
        if user.is_receptionist() or user.is_admin():
            today_count = Appointment.objects.filter(
                date=today,
                status__in=[
                    AppointmentStatus.PENDING,
                    AppointmentStatus.CONFIRMED,
                ],
            ).count()
            if today_count:
                notifications.append({
                    'icon': 'bi-calendar2-check',
                    'text': f'{today_count} active appointment(s) scheduled today',
                    'url': '/app/appointments/',
                })
        if user.is_patient():
            upcoming_count = Appointment.objects.filter(
                patient=user,
                date__gte=today,
                status__in=[
                    AppointmentStatus.PENDING,
                    AppointmentStatus.CONFIRMED,
                ],
            ).count()
            if upcoming_count:
                notifications.append({
                    'icon': 'bi-calendar2-heart',
                    'text': f'{upcoming_count} upcoming appointment(s)',
                    'url': '/app/appointments/',
                })
            unpaid_count = Invoice.objects.filter(
                patient=user,
                status__in=['unpaid', 'partial'],
            ).count()
            if unpaid_count:
                notifications.append({
                    'icon': 'bi-receipt',
                    'text': f'{unpaid_count} outstanding bill(s)',
                    'url': '/app/invoices/',
                })
    return {
        'active_theme': theme,
        'all_roles': Role,
        'brand_name': 'AimSmile',
        'app_notifications': notifications,
    }
