from django.utils import timezone


def is_adult_on(date_of_birth, today=None):
    if not date_of_birth:
        return False
    today = today or timezone.localdate()
    age = today.year - date_of_birth.year
    if (today.month, today.day) < (date_of_birth.month, date_of_birth.day):
        age -= 1
    return age >= 18
