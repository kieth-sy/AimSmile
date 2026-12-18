import re

from django import forms
from django.core.exceptions import ValidationError


_NAME_PATTERN = re.compile(r"^[^\W\d_]+(?:[ '-.][^\W\d_]+)*$", re.UNICODE)


def validate_person_name(value):
    value = value.strip()
    if not 1 <= len(value) <= 60 or not _NAME_PATTERN.fullmatch(value):
        raise ValidationError(
            'Use letters, spaces, apostrophes, hyphens, or periods only.'
        )


def validate_no_long_words(value):
    if any(len(word) > 30 for word in value.split()):
        raise ValidationError('A word cannot be longer than 30 characters.')


def normalize_ph_phone(value, allow_local=False):
    value = value.strip()
    pattern = r'(?:09\d{9}|\+639\d{9})'
    if allow_local:
        pattern = rf'(?:{pattern}|9\d{{9}})'
    if not re.fullmatch(pattern, value):
        raise ValidationError(
            'Enter a Philippine mobile number in 09XXXXXXXXX or +639XXXXXXXXX format.'
        )
    return '+63' + value[-10:]


def reject_long_words(form, cleaned_data):
    for name, value in list(cleaned_data.items()):
        field = form.fields.get(name)
        if (
            isinstance(value, str)
            and field
            and isinstance(field.widget, (forms.TextInput, forms.Textarea))
            and not isinstance(field, forms.EmailField)
            and name not in {'email', 'phone', 'username', 'icon'}
        ):
            try:
                validate_no_long_words(value)
            except ValidationError as exc:
                form.add_error(name, exc)
    return cleaned_data
