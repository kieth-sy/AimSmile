from copy import copy

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm as DjangoPasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.utils import timezone
from django.utils.html import format_html

from .age import is_adult_on
from .validators import (
    normalize_ph_phone,
    reject_long_words,
    validate_person_name,
)
from clinic.models import PatientProfile

from .models import Role

User = get_user_model()

INPUT = 'form-control-app'


class PhilippinesPhoneWidget(forms.TextInput):
    def render(self, name, value, attrs=None, renderer=None):
        return format_html(
            '<div class="d-flex align-items-center gap-2">'
            '<span class="badge-app badge-info" style="height:38px;display:inline-flex;align-items:center;font-size:.95rem;">+63</span>'
            '{}'
            '</div>',
            super().render(name, value, attrs, renderer),
        )


class BootstrapMixin:
    """Adds consistent CSS classes + placeholders to every field."""

    def _style(self):
        for name, field in self.fields.items():
            widget = field.widget
            css = INPUT
            if isinstance(widget, forms.CheckboxInput):
                css = 'form-check-input-app'
            elif isinstance(widget, forms.Select):
                css = INPUT + ' select-app'
            existing = widget.attrs.get('class', '')
            widget.attrs['class'] = (existing + ' ' + css).strip()
            if not widget.attrs.get('placeholder') and not isinstance(widget, (forms.Select, forms.CheckboxInput)):
                widget.attrs['placeholder'] = field.label or name.replace('_', ' ').title()

    def clean(self):
        cleaned_data = super().clean()
        return reject_long_words(self, cleaned_data)


class SignUpForm(BootstrapMixin, UserCreationForm):
    username = forms.CharField(max_length=30)
    first_name = forms.CharField(
        max_length=50,
        help_text='Check the scanned name against your ID and correct it if needed.',
    )
    last_name = forms.CharField(max_length=50, required=True)
    email = forms.EmailField(max_length=100)
    date_of_birth = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    address = forms.CharField(
        max_length=255,
        required=False,
        help_text='Review the scanned address; enter it manually if the scan was unclear.',
    )
    phone = forms.CharField(
        max_length=20,
        required=True,
        widget=PhilippinesPhoneWidget(attrs={
            'autocomplete': 'tel',
            'inputmode': 'numeric',
            'placeholder': '917 123 4567',
        })
    )
    class Meta:
        model = User
        fields = (
            'username', 'first_name', 'last_name', 'email', 'date_of_birth',
            'address', 'phone', 'password1', 'password2',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['email'].required = True
        self.fields['date_of_birth'].required = True
        self.fields['password1'].widget.attrs['minlength'] = '8'
        self.fields['password2'].widget.attrs['minlength'] = '8'
        self.fields['phone'].required = True
        self.fields['phone'].initial = ''
        self.fields['phone'].widget.attrs['placeholder'] = '917 123 4567'
        self.fields['phone'].widget.attrs['inputmode'] = 'numeric'
        self.fields['phone'].widget.attrs['pattern'] = r'[0-9]{10}'
        self.fields['phone'].help_text = 'Philippines mobile number'
        autocomplete = {
            'username': 'username',
            'first_name': 'given-name',
            'last_name': 'family-name',
            'email': 'email',
        }
        for name, value in autocomplete.items():
            self.fields[name].widget.attrs['autocomplete'] = value
        self._style()

    def clean_phone(self):
        return normalize_ph_phone(
            self.cleaned_data['phone'],
            allow_local=True,
        )

    def clean_first_name(self):
        value = self.cleaned_data['first_name'].strip()
        validate_person_name(value)
        return value

    def clean_last_name(self):
        value = self.cleaned_data['last_name'].strip()
        validate_person_name(value)
        return value

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean(self):
        cleaned_data = super().clean()
        first_name = cleaned_data.get('first_name', '')
        last_name = cleaned_data.get('last_name', '')
        if first_name and last_name and len(f'{first_name} {last_name}') > 60:
            self.add_error('last_name', 'First and last name must total 60 characters or fewer.')
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = Role.PATIENT  # public sign-ups are always patients
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data.get('last_name', '')
        user.phone = self.cleaned_data.get('phone') or '0000000000'
        user.date_of_birth = self.cleaned_data['date_of_birth']
        user.address = self.cleaned_data.get('address', '')
        if commit:
            user.save()
        return user


class DependentPatientForm(BootstrapMixin, forms.Form):
    first_name = forms.CharField(max_length=50, label="Child's first name")
    last_name = forms.CharField(
        max_length=50,
        required=False,
        label="Child's last name",
    )
    date_of_birth = forms.DateField(
        label="Child's date of birth",
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    address = forms.CharField(max_length=255, required=False)
    guardian_relationship = forms.ChoiceField(
        choices=PatientProfile.GuardianRelationship.choices,
        label='Your relationship to the child',
    )
    guardian_consent = forms.BooleanField(
        required=True,
        label="I am the child's parent/legal guardian or an authorized adult, and I consent to creating and managing this patient record.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()

    def clean_date_of_birth(self):
        date_of_birth = self.cleaned_data['date_of_birth']
        today = timezone.localdate()
        if date_of_birth > today:
            raise forms.ValidationError('The date of birth cannot be in the future.')
        if is_adult_on(date_of_birth, today):
            raise forms.ValidationError('A dependent patient must be under 18.')
        return date_of_birth

    def clean_first_name(self):
        value = self.cleaned_data['first_name'].strip()
        validate_person_name(value)
        return value

    def clean_last_name(self):
        value = self.cleaned_data['last_name'].strip()
        if value:
            validate_person_name(value)
        return value

    def clean(self):
        cleaned_data = super().clean()
        first_name = cleaned_data.get('first_name', '')
        last_name = cleaned_data.get('last_name', '')
        if first_name and last_name and len(f'{first_name} {last_name}') > 60:
            self.add_error('last_name', 'First and last name must total 60 characters or fewer.')
        return cleaned_data


class LoginForm(BootstrapMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()
        self.fields['username'].widget.attrs['placeholder'] = 'Username'
        self.fields['password'].widget.attrs['placeholder'] = 'Password'
        self.fields['username'].widget.attrs['autocomplete'] = 'off'
        self.fields['username'].widget.attrs.pop('autofocus', None)
        self.fields['password'].widget.attrs['autocomplete'] = 'new-password'


class PasswordResetForm(BootstrapMixin, DjangoPasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].max_length = 100
        self.fields['email'].widget.attrs['maxlength'] = 100
        self._style()
        self.fields['email'].label = 'Email'
        self.fields['email'].widget.attrs['autocomplete'] = 'email'


class ProfileForm(BootstrapMixin, forms.ModelForm):
    first_name = forms.CharField(max_length=50, required=False)
    last_name = forms.CharField(max_length=50, required=False)
    email = forms.EmailField(max_length=100, required=False)
    bio = forms.CharField(
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={
            'maxlength': 500,
            'rows': 3,
            'data-character-counter': 'profile-bio-counter',
        }),
    )
    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'gender',
                  'date_of_birth', 'address', 'bio', 'avatar')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()

    def clean_first_name(self):
        value = self.cleaned_data['first_name'].strip()
        if value:
            validate_person_name(value)
        return value

    def clean_last_name(self):
        value = self.cleaned_data['last_name'].strip()
        if value:
            validate_person_name(value)
        return value

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email and User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk,
        ).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        if self.instance.pk and phone == self.instance.phone:
            return phone
        if phone:
            return normalize_ph_phone(phone)
        return phone

    def clean(self):
        cleaned_data = super().clean()
        first_name = cleaned_data.get('first_name', '')
        last_name = cleaned_data.get('last_name', '')
        if first_name and last_name and len(f'{first_name} {last_name}') > 60:
            self.add_error('last_name', 'First and last name must total 60 characters or fewer.')
        return cleaned_data


class StaffUserForm(BootstrapMixin, forms.ModelForm):
    """Used by admins to create/edit any user (any role)."""
    username = forms.CharField(max_length=30)
    first_name = forms.CharField(max_length=50, required=False)
    last_name = forms.CharField(max_length=50, required=False)
    email = forms.EmailField(max_length=100, required=False)
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(),
        help_text='Leave blank to keep the current password when editing.'
    )
    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone',
                  'role', 'gender', 'date_of_birth', 'address', 'avatar',
                  'is_active')

    def __init__(self, *args, require_email=False, require_password=False,
                 **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = require_email
        self.fields['password'].required = require_password
        if require_password:
            self.fields['password'].help_text = (
                'Set the initial password for this account.')
        self._style()

    def save(self, commit=True):
        user = super().save(commit=False)
        pwd = self.cleaned_data.get('password')
        if pwd:
            user.set_password(pwd)
        if commit:
            user.save()
        return user

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if password:
            user = copy(self.instance)
            for field in ('username', 'email', 'first_name', 'last_name'):
                if field in self.cleaned_data:
                    setattr(user, field, self.cleaned_data[field])
            validate_password(password, user)
        return password

    def clean_first_name(self):
        value = self.cleaned_data['first_name'].strip()
        if value:
            validate_person_name(value)
        return value

    def clean_last_name(self):
        value = self.cleaned_data['last_name'].strip()
        if value:
            validate_person_name(value)
        return value

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if email and User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk,
        ).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()
        if self.instance.pk and phone == self.instance.phone:
            return phone
        if phone:
            return normalize_ph_phone(phone)
        return phone

    def clean(self):
        cleaned_data = super().clean()
        first_name = cleaned_data.get('first_name', '')
        last_name = cleaned_data.get('last_name', '')
        if first_name and last_name and len(f'{first_name} {last_name}') > 60:
            self.add_error('last_name', 'First and last name must total 60 characters or fewer.')
        return cleaned_data


class PasswordSetupForm(BootstrapMixin, SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class PhoneVerificationForm(BootstrapMixin, forms.Form):
    code = forms.RegexField(
        regex=r'^\d{6}$',
        max_length=6,
        min_length=6,
        label='SMS verification code',
        widget=forms.TextInput(attrs={
            'autocomplete': 'one-time-code',
            'inputmode': 'numeric',
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()


class TOTPCodeForm(BootstrapMixin, forms.Form):
    code = forms.RegexField(
        regex=r'^\d{6}$',
        max_length=6,
        min_length=6,
        label='Authenticator code',
        widget=forms.TextInput(attrs={
            'autocomplete': 'one-time-code',
            'inputmode': 'numeric',
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._style()
