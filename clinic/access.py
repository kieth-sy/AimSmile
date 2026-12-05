from django.contrib.auth import get_user_model
from django.db.models import Q


def patient_scope(user):
    User = get_user_model()
    if not user.is_patient():
        return User.objects.none()
    return User.objects.filter(role='patient').filter(
        Q(pk=user.pk) | Q(patient_profile__guardian_id=user.pk)
    )


def can_access_patient(user, patient_id):
    return patient_scope(user).filter(pk=patient_id).exists()
