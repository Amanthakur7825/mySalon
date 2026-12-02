"""Automated tests for Lumière Atelier views, booking rules, and APIs."""
from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Appointment, ContactInquiry, Service, ServiceCategory, Stylist


def next_weekday(weekday_index: int) -> date:
    """Return the next upcoming date matching weekday_index (0=Mon .. 6=Sun)."""
    candidate = date.today() + timedelta(days=1)
    while candidate.weekday() != weekday_index:
        candidate += timedelta(days=1)
    return candidate


class SalonWebsiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = ServiceCategory.objects.create(
            name='Hair Architecture',
            slug='hair-architecture',
            display_order=1,
        )
        cls.service = Service.objects.create(
            category=cls.category,
            name='Bespoke Haircut & Blowout',
            slug='bespoke-haircut-blowout',
            duration_minutes=60,
            price=Decimal('145.00'),
            description='Tailored cut and luminous blowout.',
            is_featured=True,
        )
        cls.stylist = Stylist.objects.create(
            name='Camille Laurent',
            slug='camille-laurent',
            role='Creative Director',
            specialty='Architectural Dry Cuts',
            bio='Paris and New York trained creative director.',
            experience_years=12,
        )

    def test_public_pages_render_ok(self):
        urls = [
            reverse('salon:home'),
            reverse('salon:services'),
            f"{reverse('salon:services')}?category={self.category.slug}&q=Bespoke",
            reverse('salon:stylists'),
            reverse('salon:gallery'),
            reverse('salon:book'),
            reverse('salon:appointment_lookup'),
            reverse('salon:contact'),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, msg=f"Failed rendering {url}")

    def test_slots_api_monday_and_sunday_open_10am_to_10pm(self):
        monday = next_weekday(0)
        sunday = next_weekday(6)

        for day in (monday, sunday):
            res = self.client.get(reverse('salon:api_available_slots'), {
                'date': day.isoformat(),
                'service_id': self.service.pk,
                'stylist_id': self.stylist.pk,
            })
            self.assertEqual(res.status_code, 200)
            payload = res.json()
            self.assertFalse(payload['closed'])
            values = [slot['value'] for slot in payload['slots'] if slot['available']]
            self.assertIn('10:00', values)
            self.assertIn('21:00', values)
            self.assertNotIn('21:30', values)

    def test_booking_creation_and_conflict_prevention(self):
        tuesday = next_weekday(1)
        booking_payload = {
            'service': self.service.pk,
            'stylist': self.stylist.pk,
            'appointment_date': tuesday.isoformat(),
            'appointment_time': '11:00',
            'customer_name': 'Elena Vance',
            'customer_email': 'elena@example.com',
            'customer_phone': '+1 212 555 0101',
            'notes': 'Soft layers please.',
        }

        response = self.client.post(reverse('salon:book'), booking_payload)
        self.assertEqual(response.status_code, 302)
        appt = Appointment.objects.get(customer_email='elena@example.com')
        self.assertEqual(appt.status, Appointment.Status.CONFIRMED)

        # Overlapping slot (11:30 for same stylist) should fail validation
        conflict_payload = dict(booking_payload)
        conflict_payload['appointment_time'] = '11:30'
        conflict_payload['customer_email'] = 'other@example.com'
        conflict_res = self.client.post(reverse('salon:book'), conflict_payload)
        self.assertEqual(conflict_res.status_code, 200)
        self.assertEqual(Appointment.objects.filter(customer_email='other@example.com').count(), 0)

        # Cancelling the first reservation makes 11:30 available again
        cancel_res = self.client.post(
            reverse('salon:cancel_appointment', args=[appt.reference_code]),
            {'customer_email': 'elena@example.com'},
        )
        self.assertEqual(cancel_res.status_code, 302)
        appt.refresh_from_db()
        self.assertEqual(appt.status, Appointment.Status.CANCELLED)

        rebook_res = self.client.post(reverse('salon:book'), conflict_payload)
        self.assertEqual(rebook_res.status_code, 302)
        self.assertEqual(Appointment.objects.filter(customer_email='other@example.com').count(), 1)

    def test_contact_inquiry_submission(self):
        response = self.client.post(reverse('salon:contact'), {
            'name': 'Claire Dubois',
            'email': 'claire@example.com',
            'phone': '',
            'subject': 'Bridal Consultation',
            'message': 'Inquiring about June bridal hair trial.',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(ContactInquiry.objects.filter(email='claire@example.com').exists())

    def test_seed_command_is_idempotent(self):
        call_command('seed_salon')
        initial_services = Service.objects.count()
        call_command('seed_salon')
        self.assertEqual(Service.objects.count(), initial_services)

    def test_image_folder_assets_used_and_found(self):
        from django.contrib.staticfiles import finders

        call_command('seed_salon')
        home_res = self.client.get(reverse('salon:home'))
        self.assertEqual(home_res.status_code, 200)
        self.assertContains(home_res, '/static/studio/')
        self.assertNotContains(home_res, '/static/salon/images/')
        self.assertContains(home_res, 'data-theme-toggle')
        self.assertContains(home_res, 'ess-theme')
        self.assertContains(home_res, 'https://www.instagram.com/reel/Df8euW6hRaS/embed/')
        self.assertContains(home_res, 'https://www.instagram.com/reel/Df8euW6hRaS/?cnvx=MWpobm55cm0zbDl2ZQ==')

        for path in [
            'studio/WhatsApp Image 2026-12-01 at 22.52.35.png',
            'studio/WhatsApp Image 2026-12-01 at 20.55.21 (1).jpeg',
            'studio/WhatsApp Image 2026-12-01 at 20.55.22.jpeg',
        ]:
            self.assertIsNotNone(finders.find(path), msg=f"Missing static asset: {path}")

    def test_owner_dashboard_security_and_data_management(self):
        User = get_user_model()
        dashboard_url = reverse('salon:owner_dashboard')
        login_url = reverse('salon:owner_login')

        # 1. Anonymous user is redirected to owner login
        anon_res = self.client.get(dashboard_url)
        self.assertRedirects(anon_res, f"{login_url}?next={dashboard_url}")

        # 2. Non-staff user is blocked with 403
        User.objects.create_user(username='guest', password='GuestPassword123!')
        self.client.login(username='guest', password='GuestPassword123!')
        guest_res = self.client.get(dashboard_url)
        self.assertEqual(guest_res.status_code, 403)
        self.client.logout()

        # 3. Seeded owner can log in via Owner ID & password
        call_command('seed_salon')
        login_res = self.client.post(login_url, {
            'username': 'owner',
            'password': 'EliteShine@2026',
        })
        self.assertRedirects(login_res, dashboard_url)

        # 4. Dashboard loads KPIs and allows adding a new service
        dash_res = self.client.get(dashboard_url)
        self.assertEqual(dash_res.status_code, 200)
        self.assertContains(dash_res, 'Owner Control Center')

        create_res = self.client.post(reverse('salon:owner_create_service'), {
            'category': self.category.pk,
            'name': 'Luxury Scalp Polish',
            'duration_minutes': 45,
            'price': '799',
            'short_tagline': 'Gentle exfoliation and shine mist.',
            'description': 'Deep scalp refresh.',
            'is_featured': True,
            'is_active': True,
        })
        self.assertEqual(create_res.status_code, 302)
        created_svc = Service.objects.get(name='Luxury Scalp Polish')

        # 5. Owner can delete a service, appointment, and bulk-clear bookings
        del_svc_res = self.client.post(reverse('salon:owner_delete_service', args=[created_svc.pk]))
        self.assertEqual(del_svc_res.status_code, 302)
        self.assertFalse(Service.objects.filter(pk=created_svc.pk).exists())

        sample_appt = Appointment.objects.first()
        self.assertIsNotNone(sample_appt)
        del_appt_res = self.client.post(reverse('salon:owner_delete_appointment', args=[sample_appt.pk]))
        self.assertEqual(del_appt_res.status_code, 302)
        self.assertFalse(Appointment.objects.filter(pk=sample_appt.pk).exists())

        clear_res = self.client.post(reverse('salon:owner_clear_data'), {'scope': 'bookings'})
        self.assertEqual(clear_res.status_code, 302)
        self.assertEqual(Appointment.objects.count(), 0)

        # 6. Leaving the dashboard to any public page automatically locks the session
        self.assertIn('no-store', dash_res.headers.get('Cache-Control', ''))
        leave_res = self.client.get(reverse('salon:home'))
        self.assertEqual(leave_res.status_code, 200)
        revisit_after_leave = self.client.get(dashboard_url)
        self.assertRedirects(revisit_after_leave, f"{login_url}?next={dashboard_url}")

        # 7. Re-logging in and explicit logout also revokes access
        self.client.post(login_url, {'username': 'owner', 'password': 'EliteShine@2026'})
        self.client.post(reverse('salon:owner_logout'))
        after_logout = self.client.get(dashboard_url)
        self.assertRedirects(after_logout, f"{login_url}?next={dashboard_url}")
