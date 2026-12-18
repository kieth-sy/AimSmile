"""A tiny generic-CRUD registry so admins can manage models from a custom,
branded panel (NOT the default Django admin)."""
from decimal import Decimal

from django import forms
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.forms import modelform_factory

from accounts.validators import reject_long_words
from clinic.forms import CTRL, INVENTORY_CATEGORIES
from clinic.models import InventoryItem, Review, Service


def _styled_form(model, fields):
    form = modelform_factory(model, fields=fields)
    if model is InventoryItem:
        form.base_fields['name'].max_length = 100
        form.base_fields['category'] = forms.ChoiceField(
            choices=tuple(
                (category, category) for category in INVENTORY_CATEGORIES
            ),
        )

    class Styled(form):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            if model is InventoryItem:
                instance = kwargs.get('instance')
                if (
                    instance
                    and instance.pk
                    and instance.category not in INVENTORY_CATEGORIES
                ):
                    self.fields['category'].choices = (
                        *self.fields['category'].choices,
                        (instance.category, f'{instance.category} (existing)'),
                    )
            if model is Review and 'comment' in self.fields:
                self.fields['comment'].required = True
            for f in self.fields.values():
                w = f.widget
                cls = w.attrs.get('class', '')
                w.attrs['class'] = (cls + ' ' + CTRL).strip()
            for name, field in self.fields.items():
                if not isinstance(field.widget, forms.NumberInput):
                    continue
                model_field = model._meta.get_field(name)
                for validator in model_field.validators:
                    if isinstance(validator, MinValueValidator):
                        field.widget.attrs['min'] = validator.limit_value
                    elif isinstance(validator, MaxValueValidator):
                        field.widget.attrs['max'] = validator.limit_value
                if isinstance(model_field, models.DecimalField):
                    field.widget.attrs.setdefault(
                        'step',
                        '0.' + '0' * (model_field.decimal_places - 1) + '1',
                    )
                    maximum = (
                        Decimal(10) ** (model_field.max_digits - model_field.decimal_places)
                        - Decimal(1).scaleb(-model_field.decimal_places)
                    )
                    field.widget.attrs.setdefault('max', format(maximum, 'f'))
                else:
                    field.widget.attrs.setdefault('step', 1)

        def clean(self):
            return reject_long_words(self, super().clean())
    return Styled


class Resource:
    def __init__(self, slug, model, label, label_plural, icon,
                 list_display, form_fields, search_fields=None):
        self.slug = slug
        self.model = model
        self.label = label
        self.label_plural = label_plural
        self.icon = icon
        self.list_display = list_display  # list of (header, attr)
        self.form_fields = form_fields
        self.search_fields = search_fields or []

    def form_class(self):
        return _styled_form(self.model, self.form_fields)

    def value(self, obj, attr):
        val = getattr(obj, attr, '')
        if callable(val):
            val = val()
        return val

    def count(self):
        return self.model.objects.count()


RESOURCES = {
    'services': Resource(
        'services', Service, 'Service', 'Services', 'bi-clipboard2-pulse',
        list_display=[('Name', 'name'), ('Price', 'price'),
                      ('Duration (min)', 'duration_minutes'), ('Active', 'is_active')],
        form_fields=['name', 'description', 'price', 'duration_minutes', 'icon',
                     'image', 'is_active'],
        search_fields=['name'],
    ),
    'inventory': Resource(
        'inventory', InventoryItem, 'Inventory Item', 'Inventory', 'bi-box-seam',
        list_display=[('Name', 'name'), ('Category', 'category'),
                      ('Qty', 'quantity'), ('Reorder', 'reorder_level'),
                      ('Unit Price', 'unit_price')],
        form_fields=['name', 'category', 'quantity', 'unit', 'reorder_level',
                     'unit_price', 'supplier', 'icon'],
        search_fields=['name', 'category'],
    ),
    'reviews': Resource(
        'reviews', Review, 'Review', 'Reviews', 'bi-star',
        list_display=[('Patient', 'patient'), ('Dentist', 'dentist'),
                      ('Rating', 'rating'), ('Public', 'is_public')],
        form_fields=['patient', 'dentist', 'rating', 'comment', 'is_public'],
    ),
}


def get_resource(slug):
    return RESOURCES.get(slug)
