import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from clinic.models import Review, Service

from .models import ContactMessage, PublicInteraction

User = get_user_model()


class LandingPageTests(TestCase):
    def test_public_interactions_are_recorded_and_reportable(self):
        response = self.client.get(reverse('pages:home'))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(PublicInteraction.objects.filter(
            event_type=PublicInteraction.EventType.PAGE_VIEW,
            path='/',
        ).exists())

        response = self.client.post(
            reverse('pages:public_interaction'),
            {'event_type': PublicInteraction.EventType.FAQ_OPEN},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(PublicInteraction.objects.filter(
            event_type=PublicInteraction.EventType.FAQ_OPEN,
        ).exists())

    def test_security_headers_are_present(self):
        response = self.client.get(reverse('pages:home'))

        self.assertIn('Content-Security-Policy', response.headers)
        policy = response.headers['Content-Security-Policy']
        nonce_match = re.search(r"'nonce-([^']+)'", policy)
        self.assertIsNotNone(nonce_match)
        nonce = nonce_match.group(1)
        self.assertNotIn("'unsafe-inline'", policy.split('script-src ', 1)[1].split(';', 1)[0])
        self.assertIn("script-src-attr 'none'", policy)

        html = response.content.decode()
        script_tags = re.findall(r'<script\b[^>]*>', html)
        inline_scripts = [
            tag for tag in script_tags
            if not re.search(r'\bsrc=', tag)
        ]
        self.assertTrue(inline_scripts)
        self.assertTrue(all(f'nonce="{nonce}"' in tag for tag in inline_scripts))
        self.assertIn(
            'integrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz"',
            html,
        )
        self.assertIn(
            'integrity="sha384-JUh163oCRItcbPme8pYnROHQMC6fNKTBWtRG3I3I0erJkzNgL7uxKlNwcrcFKeqF"',
            html,
        )
        next_response = self.client.get(reverse('pages:home'))
        next_nonce_match = re.search(
            r"'nonce-([^']+)'",
            next_response.headers['Content-Security-Policy'],
        )
        self.assertIsNotNone(next_nonce_match)
        self.assertNotEqual(nonce, next_nonce_match.group(1))
        self.assertEqual(
            response.headers['Cross-Origin-Resource-Policy'],
            'same-origin',
        )
        self.assertEqual(
            response.headers['Cross-Origin-Opener-Policy'],
            'same-origin',
        )
        self.assertEqual(
            response.headers['X-Content-Type-Options'],
            'nosniff',
        )
        self.assertEqual(
            response.headers['Referrer-Policy'],
            'strict-origin-when-cross-origin',
        )

    def test_homepage_has_branded_loading_screen(self):
        response = self.client.get(reverse('pages:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="landingLoader"')
        self.assertContains(response, 'Preparing your smile journey')
        self.assertContains(response, 'img/aimsmile_logo.png')
        self.assertContains(response, 'home.css?v=32')
        self.assertContains(response, "sessionStorage.getItem('aimsmile-home-loader-seen')")
        self.assertContains(response, "sessionStorage.setItem(seenKey, '1')")

    def test_homepage_has_the_reference_information_sections(self):
        patient = User.objects.create_user(
            username='homepage-review-patient',
            role='patient',
        )
        Review.objects.create(
            patient=patient,
            comment='Homepage review fixture',
        )
        response = self.client.get(reverse('pages:home'))

        self.assertEqual(response.status_code, 200)
        for content in (
            'A clinic that feels different',
            'Treatment progress',
            'Your visit in 4 simple steps',
            'Loved by patients',
            'Questions? Answered.',
            'aria-expanded="true"',
            'Homepage review fixture',
        ):
            with self.subTest(content=content):
                self.assertContains(response, content)

    def test_homepage_keeps_public_ratings_without_written_feedback(self):
        patient = User.objects.create_user(
            username='homepage-empty-review-patient',
            role='patient',
        )
        Review.objects.create(patient=patient, comment='')

        response = self.client.get(reverse('pages:home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Patient reviews')
        self.assertContains(response, 'Verified Patient')
        self.assertContains(response, 'Rating only — no written comment.')

    def test_loading_screen_is_only_added_to_homepage(self):
        response = self.client.get(reverse('pages:services'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="landingLoader"')

    def test_public_information_pages_have_page_headers_and_subtext(self):
        pages = (
            ('services', 'Care for every smile', 'Transparent prices, shown up front'),
            ('about', 'About AimSmile', 'Meet the people and values'),
            ('contact', "We'd love to hear from you", 'Questions about a treatment or booking'),
        )
        for page, heading, subtext in pages:
            with self.subTest(page=page):
                response = self.client.get(reverse(f'pages:{page}'))

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, heading)
                self.assertContains(response, subtext)

    def test_service_categories_follow_the_public_filter_order(self):
        for name in (
            'General Consultation',
            'Scaling and Cleaning',
            'Dental Crown',
            'Braces',
            'Tooth Extraction',
        ):
            Service.objects.create(name=name)

        response = self.client.get(reverse('pages:services'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context['service_categories'],
            ['Consultations', 'Preventive', 'Restorative', 'Cosmetic', 'Surgery'],
        )


class ContactMessageTests(TestCase):
    def test_contact_page_has_branch_selector_and_maps(self):
        response = self.client.get(reverse('pages:contact'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-branch-name="San Antonio"')
        self.assertContains(response, 'data-branch-name="Malvar"')
        self.assertContains(response, 'id="contactBranchMap"')
        self.assertContains(response, 'google.com/maps')

    def test_public_contact_form_saves_message(self):
        response = self.client.post(reverse('pages:contact'), {
            'name': 'Jamie Patient',
            'email': 'jamie@example.com',
            'subject': 'Appointment question',
            'message': 'Can I book a consultation?',
        })

        self.assertRedirects(response, reverse('pages:contact_sent'))
        self.assertTrue(ContactMessage.objects.filter(
            name='Jamie Patient',
            email='jamie@example.com',
            subject='Appointment question',
            message='Can I book a consultation?',
            status=ContactMessage.Status.PENDING,
        ).exists())
        self.assertContains(self.client.get(reverse('pages:contact_sent')), 'message has been sent')

    def test_public_contact_form_rejects_invalid_email(self):
        response = self.client.post(reverse('pages:contact'), {
            'name': 'Jamie Patient',
            'email': 'not-an-email',
            'message': 'Can I book a consultation?',
        })

        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_dentist_cannot_open_admin_contact_inbox(self):
        dentist = User.objects.create_user(
            username='contact-dentist',
            password='strong-test-password',
            role='dentist',
        )
        self.client.force_login(dentist)

        response = self.client.get(reverse('manage_panel:contact_message_list'))

        self.assertEqual(response.status_code, 403)


class ContactMessageReplyTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='contact-admin',
            password='strong-test-password',
            role='admin',
        )
        self.client.force_login(self.admin)
        self.contact_message = ContactMessage.objects.create(
            name='Jamie Patient',
            email='jamie@example.com',
            subject='Appointment question',
            message='Can I book a consultation?',
        )

    def test_admin_inbox_has_topbar_message_button(self):
        response = self.client.get(reverse('manage_panel:contact_message_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'aria-label="Contact messages"')
        self.assertContains(response, 'href="/manage/contact-messages/"')

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_admin_reply_is_emailed_to_patient_and_saved(self):
        response = self.client.post(
            reverse('manage_panel:contact_message_reply',
                    args=[self.contact_message.pk]),
            {'reply': 'Yes, please call us to schedule your consultation.'},
        )

        self.assertRedirects(
            response,
            reverse('manage_panel:contact_message_detail',
                    args=[self.contact_message.pk]),
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['jamie@example.com'])
        self.assertEqual(mail.outbox[0].subject, 'Re: Appointment question')
        self.assertEqual(
            mail.outbox[0].body,
            'Yes, please call us to schedule your consultation.',
        )
        self.contact_message.refresh_from_db()
        self.assertEqual(self.contact_message.status, ContactMessage.Status.REPLIED)
        self.assertEqual(
            self.contact_message.reply,
            'Yes, please call us to schedule your consultation.',
        )
        self.assertEqual(self.contact_message.replied_by, self.admin)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.console.EmailBackend')
    def test_console_email_backend_does_not_mark_reply_as_sent(self):
        response = self.client.post(
            reverse('manage_panel:contact_message_reply',
                    args=[self.contact_message.pk]),
            {'reply': 'Please call us to schedule.'},
        )

        self.assertRedirects(
            response,
            reverse('manage_panel:contact_message_detail',
                    args=[self.contact_message.pk]),
        )
        self.contact_message.refresh_from_db()
        self.assertEqual(self.contact_message.status, ContactMessage.Status.PENDING)
        self.assertEqual(self.contact_message.reply, '')
