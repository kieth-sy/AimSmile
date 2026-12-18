from datetime import date, datetime, time
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import ActivityLog, IdentityVerification, Role
from clinic.models import Appointment, Service, TreatmentRecord
from .registry import get_resource

User = get_user_model()


class ResourceDeleteModalTests(TestCase):
    def setUp(self):
        admin = User.objects.create_user(
            username='resource-delete-admin',
            password='admin-pass-928!',
            role='admin',
        )
        self.client.force_login(admin)
        self.service = Service.objects.create(name='Teeth Whitening')

    def test_service_delete_action_opens_modal_with_targeted_post_url(self):
        response = self.client.get(
            reverse('manage_panel:resource_list', args=['services']),
        )
        delete_url = reverse(
            'manage_panel:resource_delete',
            args=['services', self.service.pk],
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-bs-target="#resourceDeleteModal"')
        self.assertContains(response, 'data-bs-backdrop="false"')
        self.assertContains(response, f'data-delete-url="{delete_url}"')
        self.assertContains(response, 'data-object-name="Teeth Whitening"')
        self.assertContains(response, 'id="resourceDeleteForm"')
        self.assertContains(response, 'Yes, Delete')

    def test_inventory_resource_form_exposes_numeric_bounds(self):
        form = get_resource('inventory').form_class()()

        self.assertEqual(form['quantity'].field.widget.attrs['min'], 0)
        self.assertEqual(form['quantity'].field.widget.attrs['max'], 100000)
        self.assertEqual(form['unit_price'].field.widget.attrs['step'], '0.01')
        self.assertEqual(
            form['unit_price'].field.widget.attrs['max'],
            Decimal('100000.00'),
        )


class AdminAccountCreationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='clinic-admin',
            password='admin-pass-928!',
            role='admin',
        )
        self.client.force_login(self.admin)

    def account_payload(self, username='new-patient'):
        return {
            'username': username,
            'first_name': 'New',
            'last_name': 'Patient',
            'email': f'{username}@example.com',
            'role': 'patient',
            'password': 'Strong-Clinic-Password-928!',
            'is_active': 'on',
        }

    def test_dashboard_period_selector_shares_the_page_header_row(self):
        response = self.client.get(reverse('manage_panel:dashboard'))

        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        header = content.split('<header class="nm-header">', 1)[1].split(
            '</header>',
            1,
        )[0]
        self.assertIn('Admin Console', header)
        self.assertIn('class="nm-segmented"', header)

    def test_reports_print_action_shares_the_page_header_row(self):
        response = self.client.get(reverse('manage_panel:reports'))

        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        header = content.split('<header class="nm-header">', 1)[1].split(
            '</header>',
            1,
        )[0]
        self.assertIn('Reports & Analytics', header)
        self.assertIn('Print Report', header)

    def test_creation_sets_password_without_sending_email(self):
        response = self.client.post(
            reverse('manage_panel:user_create'),
            self.account_payload(),
        )

        self.assertRedirects(response, reverse('manage_panel:user_list'))
        user = User.objects.get(username='new-patient')
        self.assertTrue(user.check_password('Strong-Clinic-Password-928!'))
        self.assertEqual(mail.outbox, [])
        event = ActivityLog.objects.get(
            action=ActivityLog.Action.USER_CREATED,
            target_id=str(user.pk),
        )
        self.assertEqual(event.actor, self.admin)
        self.assertNotIn('Strong-Clinic-Password-928!', event.summary)

    def test_activity_log_page_is_available_to_admins(self):
        response = self.client.get(reverse('manage_panel:activity_log_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            '<h1 class="nm-title">Activity Logs</h1>',
            html=True,
        )
        self.assertContains(
            response,
            '<p class="nm-subtitle mb-0">Sign-ins and important account and clinic changes</p>',
            html=True,
        )

        filtered_response = self.client.get(
            reverse('manage_panel:activity_log_list'),
            {'q': 'not-an-ip', 'action': ActivityLog.Action.LOGIN_SUCCESS},
        )
        self.assertEqual(filtered_response.status_code, 200)

    def test_activity_log_page_is_limited_to_seven_entries(self):
        for index in range(8):
            ActivityLog.objects.create(
                actor=self.admin,
                actor_username=self.admin.username,
                action=ActivityLog.Action.LOGIN_SUCCESS,
                summary=f'Pagination entry {index}',
            )

        response = self.client.get(reverse('manage_panel:activity_log_list'))

        self.assertEqual(response.status_code, 200)
        page_obj = response.context['page_obj']
        self.assertEqual(page_obj.paginator.per_page, 7)
        self.assertEqual(len(page_obj.object_list), 7)
        self.assertTrue(page_obj.has_next())

    def test_activity_log_can_be_filtered_by_user_and_date_range(self):
        february_log = ActivityLog.objects.create(
            actor=self.admin,
            actor_username=self.admin.username,
            action=ActivityLog.Action.LOGIN_SUCCESS,
            summary='February sign-in',
        )
        march_log = ActivityLog.objects.create(
            actor=self.admin,
            actor_username=self.admin.username,
            action=ActivityLog.Action.LOGIN_SUCCESS,
            summary='March sign-in',
        )
        outside_range_log = ActivityLog.objects.create(
            actor=self.admin,
            actor_username=self.admin.username,
            action=ActivityLog.Action.LOGIN_SUCCESS,
            summary='April sign-in',
        )
        ActivityLog.objects.filter(pk=february_log.pk).update(
            created_at=timezone.make_aware(datetime(2026, 2, 15, 12, 0)),
        )
        ActivityLog.objects.filter(pk=march_log.pk).update(
            created_at=timezone.make_aware(datetime(2026, 3, 10, 12, 0)),
        )
        ActivityLog.objects.filter(pk=outside_range_log.pk).update(
            created_at=timezone.make_aware(datetime(2026, 4, 2, 12, 0)),
        )
        response = self.client.get(
            reverse('manage_panel:activity_log_list'),
            {
                'actor': self.admin.username,
                'date_from': '2026-02-01',
                'date_to': '2026-03-31',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'February sign-in')
        self.assertContains(response, 'March sign-in')
        self.assertNotContains(response, 'April sign-in')

    def test_activity_log_rejects_reversed_date_range(self):
        response = self.client.get(
            reverse('manage_panel:activity_log_list'),
            {'date_from': '2026-03-01', 'date_to': '2026-02-01'},
        )

        self.assertContains(response, 'The start date must be on or before the end date.')

    def test_activity_log_page_is_forbidden_to_non_admins(self):
        patient = User.objects.create_user(
            username='audit-patient',
            password='patient-pass-928!',
            role='patient',
        )
        self.client.force_login(patient)

        response = self.client.get(reverse('manage_panel:activity_log_list'))

        self.assertEqual(response.status_code, 403)

    def test_account_creation_requires_an_email_address(self):
        payload = self.account_payload(username='no-email-user')
        payload['email'] = ''

        response = self.client.post(reverse('manage_panel:user_create'), payload)

        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='no-email-user').exists())
        self.assertEqual(mail.outbox, [])

    def test_account_creation_requires_a_valid_initial_password(self):
        payload = self.account_payload(username='weak-password-user')
        payload['password'] = 'short'

        response = self.client.post(
            reverse('manage_panel:user_create'),
            payload,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('password', response.context['form'].errors)
        self.assertFalse(User.objects.filter(username='weak-password-user').exists())
        self.assertEqual(mail.outbox, [])


class AdminKycReviewTests(TestCase):
    def setUp(self):
        admin = User.objects.create_user(
            username='kyc-admin',
            password='admin-pass-928!',
            role=Role.ADMIN,
        )
        self.client.force_login(admin)

    def test_pending_accounts_show_identity_check_completion(self):
        verified_patient = User.objects.create_user(
            username='kyc-complete',
            password='patient-pass-928!',
            role=Role.PATIENT,
            signup_status='pending',
            is_active=False,
        )
        IdentityVerification.objects.create(
            user=verified_patient,
            id_type='passport',
            consented_at=timezone.now(),
            duplicate_check_consented_at=timezone.now(),
            id_number_digest='a' * 64,
            face_template=b'encrypted-template',
        )
        User.objects.create_user(
            username='kyc-incomplete',
            password='patient-pass-928!',
            role=Role.PATIENT,
            signup_status='pending',
            is_active=False,
        )

        response = self.client.get(reverse('manage_panel:user_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ID and face check complete')
        self.assertContains(response, 'Identity check missing')


class ReportsChartTests(TestCase):
    def setUp(self):
        admin = User.objects.create_user(
            username='reports-admin',
            password='admin-pass-928!',
            role='admin',
        )
        self.client.force_login(admin)

    def test_reports_provide_top_service_pie_chart_data(self):
        patient = User.objects.create_user(
            username='reports-patient',
            password='patient-pass-928!',
            role='patient',
        )
        cleaning = Service.objects.create(name='Cleaning')
        filling = Service.objects.create(name='Filling')
        TreatmentRecord.objects.create(patient=patient, service=cleaning)
        TreatmentRecord.objects.create(patient=patient, service=cleaning)
        TreatmentRecord.objects.create(patient=patient, service=filling)

        response = self.client.get(reverse('manage_panel:reports'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context['top_services_data'],
            {'labels': ['Cleaning', 'Filling'], 'data': [2, 1]},
        )
        self.assertEqual(response.context['top_services_basis'], 'recorded treatments')
        self.assertContains(response, 'topServicesChart')
        self.assertContains(response, 'Print Report')
        self.assertContains(response, 'Clinic Performance Report')
        self.assertContains(response, 'Revenue Trend')
        self.assertContains(response, 'Patient Growth')
        self.assertContains(response, 'Top Services')
        self.assertContains(response, 'treatChart')

    def test_top_services_use_appointments_when_no_treatments_exist(self):
        patient = User.objects.create_user(
            username='reports-patient',
            password='patient-pass-928!',
            role='patient',
        )
        cleaning = Service.objects.create(name='Cleaning')
        filling = Service.objects.create(name='Filling')
        Appointment.objects.create(
            patient=patient, service=cleaning, date=date(2026, 11, 15),
            time=time(10, 0),
        )
        Appointment.objects.create(
            patient=patient, service=cleaning, date=date(2026, 11, 16),
            time=time(11, 0),
        )
        Appointment.objects.create(
            patient=patient, service=filling, date=date(2026, 11, 17),
            time=time(12, 0),
        )

        response = self.client.get(reverse('manage_panel:reports'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context['top_services_data'],
            {'labels': ['Cleaning', 'Filling'], 'data': [2, 1]},
        )
        self.assertEqual(response.context['top_services_basis'], 'appointment bookings')
        self.assertContains(response, 'topServicesChart')
        self.assertNotContains(response, 'treatChart')
        self.assertContains(response, 'No treatments recorded yet.')

    def test_reports_show_all_time_appointment_outcome_rates(self):
        patient = User.objects.create_user(
            username='outcome-reports-patient',
            password='patient-pass-928!',
            role='patient',
        )
        for status in ('completed', 'completed', 'cancelled', 'pending'):
            Appointment.objects.create(
                patient=patient,
                date=date(2026, 11, 20),
                time=time(9, 0),
                status=status,
            )

        response = self.client.get(reverse('manage_panel:reports'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context['appointment_outcome_rates'],
            {
                'total_appointments': 4,
                'completed_count': 2,
                'cancelled_count': 1,
                'completion_rate': 50.0,
                'cancellation_rate': 25.0,
            },
        )
        self.assertContains(response, '50.0%')
        self.assertContains(response, '25.0%')
