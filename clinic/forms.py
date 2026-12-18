from datetime import date, timedelta
from decimal import Decimal

from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.forms import inlineformset_factory
from django.utils import timezone

from accounts.validators import reject_long_words
from .access import patient_scope
from .models import (Appointment, AppointmentStatus, DoctorProfile,
                     InventoryItem, Invoice, InvoiceItem, Payment,
                     PaymentMethod, Prescription, PrescriptionItem, Review,
                     Service, ToothRecord, TreatmentRecord)

User = get_user_model()

CTRL = 'form-control-app'
CLINIC_OPEN_MINUTES = 9 * 60
CLINIC_CLOSE_MINUTES = 20 * 60
APPOINTMENT_DAYS_AHEAD = 365
INVENTORY_CATEGORIES = (
    'Consumables',
    'Equipment',
    'Instruments',
    'Materials',
    'Medicines',
    'Other',
)


def _style(form):
    for _, field in form.fields.items():
        w = field.widget
        if isinstance(w, forms.CheckboxInput):
            w.attrs['class'] = (w.attrs.get('class', '') + ' form-check-input-app').strip()
        elif isinstance(w, forms.CheckboxSelectMultiple):
            w.attrs['class'] = (w.attrs.get('class', '') + ' form-check-input-app').strip()
        elif isinstance(w, forms.Select):
            w.attrs['class'] = (w.attrs.get('class', '') + f' {CTRL} select-app').strip()
        else:
            w.attrs['class'] = (w.attrs.get('class', '') + f' {CTRL}').strip()


class StyledModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)

    def clean(self):
        return reject_long_words(self, super().clean())


class AppointmentForm(StyledModelForm):
    class Meta:
        model = Appointment
        fields = ['patient', 'dentist', 'service', 'date', 'time', 'status', 'reason', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'time': forms.TimeInput(attrs={
                'type': 'time',
                'min': '09:00',
                'max': '19:30',
                'step': 1800,
            }),
            'reason': forms.TextInput(),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, patient_mode=False, guardian=None, **kwargs):
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        if not self.instance.pk or self.instance.date >= today:
            self.fields['date'].widget.attrs['min'] = max(
                today,
                date(2000, 1, 1),
            ).isoformat()
            self.fields['date'].widget.attrs['max'] = (
                today + timedelta(days=APPOINTMENT_DAYS_AHEAD)
            ).isoformat()
        self.fields['patient'].queryset = User.objects.filter(role='patient')
        self.fields['dentist'].queryset = User.objects.filter(role='dentist')
        self.fields['service'].queryset = Service.objects.filter(is_active=True)
        if self.instance.pk and self.instance.service_id:
            self.fields['service'].queryset = Service.objects.filter(
                Q(is_active=True) | Q(pk=self.instance.service_id)
            )
        if patient_mode:
            self.fields['dentist'].queryset = User.objects.filter(
                role='dentist',
                doctor_profile__is_available=True,
            )
            self.fields['dentist'].required = True
            if guardian is None:
                self.fields.pop('patient')
            else:
                self.fields['patient'].queryset = patient_scope(guardian)
                self.fields['patient'].label = 'Book appointment for'
                self.fields['patient'].initial = guardian.pk
            self.fields.pop('status')
            self.fields.pop('notes')

    def clean_date(self):
        return self.cleaned_data['date']

    def clean(self):
        cleaned_data = super().clean()
        dentist = cleaned_data.get('dentist')
        appointment_date = cleaned_data.get('date')
        appointment_time = cleaned_data.get('time')
        service = cleaned_data.get('service')
        status = cleaned_data.get('status', AppointmentStatus.PENDING)
        dentist_id = dentist.pk if dentist else None
        schedule_changed = (
            not self.instance.pk
            or dentist_id != self.instance.dentist_id
            or appointment_date != self.instance.date
            or appointment_time != self.instance.time
            or (service.pk if service else None) != self.instance.service_id
        )
        becomes_active = (
            status in (AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED)
            and status != self.instance.status
        )
        if not schedule_changed and not becomes_active:
            return cleaned_data

        if not appointment_date:
            return cleaned_data
        today = timezone.localdate()
        if appointment_date < date(2000, 1, 1):
            self.add_error('date', 'Choose a date on or after January 1, 2000.')
        if appointment_date < today:
            self.add_error('date', 'Choose today or a future date.')
        if appointment_date > today + timedelta(days=APPOINTMENT_DAYS_AHEAD):
            self.add_error(
                'date',
                'Appointments can be booked at most one year ahead.',
            )
        if not appointment_time:
            return cleaned_data

        if appointment_date.weekday() > 5:
            self.add_error('date', 'Appointments are available Monday through Saturday.')
        start = appointment_time.hour * 60 + appointment_time.minute
        if appointment_time.minute % 30 or appointment_time.second:
            self.add_error('time', 'Choose a start time on a 30-minute interval.')
        duration = service.duration_minutes if service else 30
        if (
            start < CLINIC_OPEN_MINUTES
            or start + duration > CLINIC_CLOSE_MINUTES
        ):
            self.add_error('time', 'Choose a time within clinic hours (9:00 AM–8:00 PM).')

        if dentist:
            profile = DoctorProfile.objects.filter(user=dentist).first()
            if not profile or not profile.is_available:
                self.add_error('dentist', 'This dentist is not accepting new bookings.')
            elif not profile.is_available_on(appointment_date):
                self.add_error(
                    'date',
                    'This dentist is not available on the selected day.',
                )

        if dentist and status in (
            AppointmentStatus.PENDING,
            AppointmentStatus.CONFIRMED,
        ):
            existing_appointments = Appointment.objects.filter(
                dentist=dentist,
                date=appointment_date,
                status__in=[
                    AppointmentStatus.PENDING,
                    AppointmentStatus.CONFIRMED,
                ],
            ).exclude(pk=self.instance.pk).select_related('service')
            end = start + duration
            for existing in existing_appointments:
                existing_start = (
                    existing.time.hour * 60 + existing.time.minute
                )
                existing_duration = (
                    existing.service.duration_minutes if existing.service else 30
                )
                if (
                    start < existing_start + existing_duration
                    and end > existing_start
                ):
                    self.add_error(
                        'time',
                        'That time is unavailable for this dentist. Choose another time.',
                    )
                    break
        return cleaned_data


class DoctorAvailabilityForm(StyledModelForm):
    available_days = forms.MultipleChoiceField(
        choices=(
            ('Mon', 'Monday'),
            ('Tue', 'Tuesday'),
            ('Wed', 'Wednesday'),
            ('Thu', 'Thursday'),
            ('Fri', 'Friday'),
            ('Sat', 'Saturday'),
        ),
        widget=forms.CheckboxSelectMultiple,
        help_text='Clinic appointments run Monday–Saturday, 9:00 AM–8:00 PM, in 30-minute start slots.',
    )

    class Meta:
        model = DoctorProfile
        fields = ['available_days', 'is_available']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound and self.instance:
            self.initial['available_days'] = [
                day.strip()
                for day in self.instance.available_days.split(',')
                if day.strip()
            ]

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.available_days = ', '.join(self.cleaned_data['available_days'])
        if commit:
            profile.save()
        return profile


class PatientBookingForm(AppointmentForm):
    def __init__(self, *args, guardian=None, **kwargs):
        kwargs['patient_mode'] = True
        kwargs['guardian'] = guardian
        super().__init__(*args, **kwargs)

    def clean(self):
        return super().clean()


class ToothRecordForm(StyledModelForm):
    class Meta:
        model = ToothRecord
        fields = ['tooth_number', 'condition', 'note']


class TreatmentRecordForm(StyledModelForm):
    cost = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        min_value=Decimal('0.01'),
        max_value=Decimal('500000.00'),
    )

    class Meta:
        model = TreatmentRecord
        fields = ['patient', 'dentist', 'service', 'tooth_number', 'description',
                  'cost', 'date', 'is_completed']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = User.objects.filter(role='patient')
        self.fields['dentist'].queryset = User.objects.filter(role='dentist')

    def clean(self):
        cleaned_data = super().clean()
        if (
            cleaned_data.get('is_completed')
            and cleaned_data.get('date')
            and cleaned_data['date'] > timezone.localdate()
        ):
            self.add_error('date', 'A completed treatment date cannot be in the future.')
        return cleaned_data


class PrescriptionForm(StyledModelForm):
    class Meta:
        model = Prescription
        fields = ['patient', 'dentist', 'date', 'diagnosis', 'notes']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = User.objects.filter(role='patient')
        self.fields['dentist'].queryset = User.objects.filter(role='dentist')


class PrescriptionItemForm(StyledModelForm):
    class Meta:
        model = PrescriptionItem
        fields = ['medicine', 'dosage', 'frequency', 'duration', 'instructions']


PrescriptionItemFormSet = inlineformset_factory(
    Prescription, PrescriptionItem,
    fields=['medicine', 'dosage', 'frequency', 'duration', 'instructions'],
    form=PrescriptionItemForm,
    extra=3, can_delete=True,
    widgets={
        'medicine': forms.TextInput(attrs={'class': CTRL, 'placeholder': 'Medicine'}),
        'dosage': forms.TextInput(attrs={'class': CTRL, 'placeholder': 'Dosage'}),
        'frequency': forms.TextInput(attrs={'class': CTRL, 'placeholder': 'Frequency'}),
        'duration': forms.TextInput(attrs={'class': CTRL, 'placeholder': 'Duration'}),
        'instructions': forms.TextInput(attrs={'class': CTRL, 'placeholder': 'Instructions'}),
    })


class InvoiceForm(StyledModelForm):
    class Meta:
        model = Invoice
        fields = ['patient', 'appointment', 'issued_date', 'due_date',
                  'tax_percent', 'discount', 'notes']
        widgets = {
            'issued_date': forms.DateInput(attrs={'type': 'date'}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['patient'].queryset = User.objects.filter(role='patient')
        self.fields['appointment'].required = False


class InvoiceItemForm(StyledModelForm):
    class Meta:
        model = InvoiceItem
        fields = ['description', 'quantity', 'unit_price']


InvoiceItemFormSet = inlineformset_factory(
    Invoice, InvoiceItem,
    fields=['description', 'quantity', 'unit_price'],
    form=InvoiceItemForm,
    extra=3, can_delete=True, max_num=20, validate_max=True, absolute_max=20,
    widgets={
        'description': forms.TextInput(attrs={'class': CTRL, 'placeholder': 'Description'}),
        'quantity': forms.NumberInput(attrs={
            'class': CTRL, 'min': 1, 'max': 10000, 'step': 1,
        }),
        'unit_price': forms.NumberInput(attrs={
            'class': CTRL, 'min': 0, 'max': '999999.99', 'step': '0.01',
        }),
    })


class PaymentForm(StyledModelForm):
    amount = forms.DecimalField(max_digits=9, decimal_places=2, min_value=Decimal('0.01'))

    class Meta:
        model = Payment
        fields = ['amount', 'method', 'paid_on', 'reference']
        widgets = {'paid_on': forms.DateInput(attrs={'type': 'date'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['paid_on'].initial = timezone.localdate()
        self.fields['paid_on'].required = False

    def clean_paid_on(self):
        return self.cleaned_data.get('paid_on') or timezone.localdate()


class PatientDownpaymentForm(forms.Form):
    method = forms.ChoiceField(choices=PaymentMethod.choices, label='Payment method')
    reference = forms.CharField(max_length=60, required=False, label='Payment reference')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['method'].choices = [
            choice for choice in PaymentMethod.choices
            if choice[0] != PaymentMethod.XENDIT
        ]
        _style(self)

    def clean(self):
        return reject_long_words(self, super().clean())


class ReviewForm(StyledModelForm):
    rating = forms.IntegerField(min_value=1, max_value=5)
    comment = forms.CharField(
        min_length=10,
        max_length=500,
        widget=forms.Textarea({
            'rows': 3,
            'maxlength': 500,
            'placeholder': 'Tell us about your experience at AimSmile...',
        }),
    )

    class Meta:
        model = Review
        fields = ['dentist', 'rating', 'comment']
        widgets = {
            'rating': forms.NumberInput(attrs={'min': 1, 'max': 5, 'step': 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['dentist'].queryset = User.objects.filter(role='dentist')
        self.fields['dentist'].required = False
        self.fields['comment'].required = True
        self.fields['comment'].label = 'Your review'
        self.fields['comment'].help_text = (
            'Your written feedback may appear on the public homepage.'
        )


class ServiceForm(StyledModelForm):
    class Meta:
        model = Service
        fields = ['name', 'description', 'price', 'duration_minutes', 'icon', 'image', 'is_active']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class InventoryItemForm(StyledModelForm):
    name = forms.CharField(min_length=2, max_length=100)
    category = forms.ChoiceField(choices=tuple(
        (category, category) for category in INVENTORY_CATEGORIES
    ))
    unit_price = forms.DecimalField(
        max_digits=8,
        decimal_places=2,
        min_value=Decimal('0.01'),
        max_value=Decimal('100000.00'),
    )

    class Meta:
        model = InventoryItem
        fields = ['name', 'category', 'quantity', 'unit', 'reorder_level',
                  'unit_price', 'supplier', 'icon']
        widgets = {
            'quantity': forms.NumberInput(attrs={'min': 0, 'max': 100000, 'step': 1}),
            'reorder_level': forms.NumberInput(attrs={'min': 0, 'max': 100000, 'step': 1}),
            'unit_price': forms.NumberInput(attrs={
                'min': '0.01', 'max': '100000.00', 'step': '0.01',
            }),
        }

    def __init__(self, *args, **kwargs):
        instance = kwargs.get('instance')
        super().__init__(*args, **kwargs)
        if instance and instance.pk and instance.category not in INVENTORY_CATEGORIES:
            self.fields['category'].choices = (
                *self.fields['category'].choices,
                (instance.category, f'{instance.category} (existing)'),
            )
