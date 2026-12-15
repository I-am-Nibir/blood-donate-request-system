from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import BloodRequest, DonorProfile, UserProfile

PASSWORD = "TestPass@12345"


def make_user(username, blood="O+", location="Feni"):
    user = User.objects.create_user(
        username=username, password=PASSWORD,
        email=f"{username}@example.com", first_name=username.title(),
    )
    UserProfile.objects.create(user=user, phone="01712345678",
                               blood_group=blood, location=location)
    return user


def make_donor(user, name="Donor One", blood="O+", location="Feni",
               availability="available"):
    return DonorProfile.objects.create(
        user=user, name=name, blood_group=blood, phone="01712345678",
        location=location, availability=availability,
        last_donation_date=date.today() - timedelta(days=100),
        description="Happy to donate.",
    )


def make_request(user, patient="Rahim Ahmed", blood="A+", location="Feni",
                 status="pending"):
    return BloodRequest.objects.create(
        requester=user, patient_name=patient, blood_group=blood,
        hospital_name="Feni General Hospital", location=location,
        required_date=date.today() + timedelta(days=3), bags_required=2,
        contact_number="01712345678", description="For surgery.", status=status,
    )


class AuthTests(TestCase):
    def test_register_creates_user_profile_and_logs_in(self):
        response = self.client.post(reverse("register"), {
            "username": "newuser", "full_name": "New User",
            "email": "new@example.com", "phone": "01812345678",
            "blood_group": "A+", "location": "Dhaka",
            "date_of_birth": "2000-01-15",
            "password1": PASSWORD, "password2": PASSWORD,
        })
        self.assertRedirects(response, reverse("dashboard"))
        user = User.objects.get(username="newuser")
        self.assertEqual(user.get_full_name(), "New User")
        self.assertEqual(user.profile.blood_group, "A+")
        self.assertEqual(user.profile.location, "Dhaka")

    def test_login_and_logout(self):
        make_user("arif")
        response = self.client.post(reverse("login"),
                                    {"username": "arif", "password": PASSWORD})
        self.assertRedirects(response, reverse("dashboard"))
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"))
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('dashboard')}")

    def test_login_required_pages_redirect(self):
        for name in ["dashboard", "profile", "donor_create", "request_create", "my_requests"]:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn(reverse("login"), response.url)

    def test_profile_view_and_update(self):
        user = make_user("arif")
        self.client.force_login(user)
        response = self.client.get(reverse("profile"))
        self.assertContains(response, "Feni")
        response = self.client.post(reverse("profile_update"), {
            "full_name": "Arifur Rahaman", "email": "arif@example.com",
            "phone": "01912345678", "blood_group": "O+", "location": "Dhaka",
            "date_of_birth": "1998-05-20",
        })
        self.assertRedirects(response, reverse("profile"))
        user.refresh_from_db()
        self.assertEqual(user.get_full_name(), "Arifur Rahaman")
        self.assertEqual(user.profile.location, "Dhaka")


class DonorCrudTests(TestCase):
    def setUp(self):
        self.user = make_user("arif")
        self.other = make_user("sarah", blood="A+", location="Dhaka")
        self.client.force_login(self.user)

    def test_create_donor_profile(self):
        response = self.client.post(reverse("donor_create"), {
            "name": "Arifur Rahaman", "blood_group": "O+", "phone": "01712345678",
            "location": "Feni", "last_donation_date": "2026-01-10",
            "availability": "available", "description": "Regular donor.",
        })
        donor = DonorProfile.objects.get(user=self.user)
        self.assertRedirects(response, reverse("donor_detail", args=[donor.pk]))
        self.assertEqual(donor.blood_group, "O+")

    def test_second_donor_profile_redirects_to_edit(self):
        make_donor(self.user)
        response = self.client.get(reverse("donor_create"))
        self.assertRedirects(response, reverse("donor_update"))

    def test_update_availability_and_delete_own_donor(self):
        donor = make_donor(self.user)
        response = self.client.post(reverse("donor_update"), {
            "name": donor.name, "blood_group": "O+", "phone": donor.phone,
            "location": "Dhaka", "last_donation_date": "",
            "availability": "not_available", "description": "Busy now.",
        })
        self.assertRedirects(response, reverse("donor_detail", args=[donor.pk]))
        donor.refresh_from_db()
        self.assertEqual(donor.availability, "not_available")
        self.assertEqual(donor.location, "Dhaka")
        response = self.client.post(reverse("donor_delete"))
        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(DonorProfile.objects.filter(pk=donor.pk).exists())

    def test_cannot_edit_or_delete_without_own_donor_profile(self):
        # Other user's donor exists, but edit/delete act only on own profile -> 404.
        make_donor(self.other, name="Sarah Khan", blood="A+", location="Dhaka")
        self.assertEqual(self.client.get(reverse("donor_update")).status_code, 404)
        self.assertEqual(self.client.post(reverse("donor_delete")).status_code, 404)
        self.assertTrue(DonorProfile.objects.filter(user=self.other).exists())

    def test_donor_validation(self):
        response = self.client.post(reverse("donor_create"), {
            "name": "Arif", "blood_group": "O+", "phone": "12345",
            "location": "Feni", "last_donation_date": "2999-01-01",
            "availability": "available", "description": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "valid Bangladeshi mobile number")
        self.assertContains(response, "cannot be in the future")
        self.assertFalse(DonorProfile.objects.exists())


class BloodRequestCrudTests(TestCase):
    def setUp(self):
        self.user = make_user("arif")
        self.other = make_user("sarah", blood="A+", location="Dhaka")
        self.client.force_login(self.user)
        self.future = (date.today() + timedelta(days=5)).isoformat()

    def payload(self, **overrides):
        data = {
            "patient_name": "Rahim Ahmed", "blood_group": "A+",
            "hospital_name": "Feni General Hospital", "location": "Feni",
            "required_date": self.future, "bags_required": 2,
            "contact_number": "01712345678", "description": "For surgery.",
            "priority": "urgent", "status": "pending",
        }
        data.update(overrides)
        return data

    def test_create_request(self):
        response = self.client.post(reverse("request_create"), self.payload())
        blood_request = BloodRequest.objects.get()
        self.assertRedirects(response, reverse("request_detail", args=[blood_request.pk]))
        self.assertEqual(blood_request.requester, self.user)
        self.assertEqual(blood_request.status, "pending")

    def test_my_requests_only_shows_own(self):
        make_request(self.user, patient="My Patient")
        make_request(self.other, patient="Other Patient")
        response = self.client.get(reverse("my_requests"))
        self.assertContains(response, "My Patient")
        self.assertNotContains(response, "Other Patient")

    def test_update_and_status_change_own_request(self):
        blood_request = make_request(self.user)
        response = self.client.post(
            reverse("request_update", args=[blood_request.pk]),
            self.payload(patient_name="Updated Patient", bags_required=3))
        self.assertRedirects(response, reverse("request_detail", args=[blood_request.pk]))
        blood_request.refresh_from_db()
        self.assertEqual(blood_request.patient_name, "Updated Patient")
        self.assertEqual(blood_request.bags_required, 3)

        response = self.client.post(
            reverse("request_status_update", args=[blood_request.pk]),
            {"status": "fulfilled"})
        self.assertRedirects(response, reverse("request_detail", args=[blood_request.pk]))
        blood_request.refresh_from_db()
        self.assertEqual(blood_request.status, "fulfilled")

    def test_delete_own_request(self):
        blood_request = make_request(self.user)
        response = self.client.post(reverse("request_delete", args=[blood_request.pk]))
        self.assertRedirects(response, reverse("my_requests"))
        self.assertFalse(BloodRequest.objects.filter(pk=blood_request.pk).exists())

    def test_cannot_modify_other_users_request(self):
        others = make_request(self.other, patient="Other Patient")
        self.assertEqual(
            self.client.get(reverse("request_update", args=[others.pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("request_delete", args=[others.pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("request_status_update", args=[others.pk]),
                             {"status": "cancelled"}).status_code, 404)
        others.refresh_from_db()
        self.assertEqual(others.status, "pending")

    def test_request_validation(self):
        past = (date.today() - timedelta(days=1)).isoformat()
        response = self.client.post(reverse("request_create"), self.payload(
            required_date=past, bags_required=0, contact_number="999"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "cannot be in the past")
        self.assertFalse(BloodRequest.objects.exists())


class SearchFilterDashboardTests(TestCase):
    def setUp(self):
        self.arif = make_user("arif")
        self.sarah = make_user("sarah", blood="A+", location="Dhaka")
        self.nusrat = make_user("nusrat", blood="O-", location="Feni")
        make_donor(self.arif, name="Arifur Rahaman", blood="O+", location="Feni")
        make_donor(self.sarah, name="Sarah Khan", blood="A+", location="Dhaka",
                   availability="not_available")
        make_donor(self.nusrat, name="Nusrat Jahan", blood="O-", location="Feni")
        make_request(self.arif, patient="Rahim Ahmed", blood="A+", location="Feni")
        make_request(self.sarah, patient="Karim Uddin", blood="O+", location="Dhaka",
                     status="fulfilled")

    def test_donor_search_by_blood_group_location_availability(self):
        response = self.client.get(reverse("donor_list"), {
            "blood_group": "O+", "location": "Feni", "availability": "available"})
        self.assertContains(response, "Arifur Rahaman")
        self.assertNotContains(response, "Sarah Khan")
        self.assertNotContains(response, "Nusrat Jahan")

    def test_donor_search_text_and_availability_filter(self):
        response = self.client.get(reverse("donor_list"), {"q": "Sarah"})
        self.assertContains(response, "Sarah Khan")
        self.assertNotContains(response, "Arifur Rahaman")
        response = self.client.get(reverse("donor_list"), {"availability": "available"})
        self.assertContains(response, "Nusrat Jahan")
        self.assertNotContains(response, "Sarah Khan")

    def test_request_filter_by_blood_group_location_status(self):
        response = self.client.get(reverse("request_list"), {
            "blood_group": "A+", "location": "Feni", "status": "pending"})
        self.assertContains(response, "Rahim Ahmed")
        self.assertNotContains(response, "Karim Uddin")
        response = self.client.get(reverse("request_list"), {"status": "fulfilled"})
        self.assertContains(response, "Karim Uddin")
        self.assertNotContains(response, "Rahim Ahmed")

    def test_detail_pages_show_full_information(self):
        donor = DonorProfile.objects.get(user=self.arif)
        response = self.client.get(reverse("donor_detail", args=[donor.pk]))
        self.assertContains(response, "Arifur Rahaman")
        self.assertContains(response, "Can Donate To")
        blood_request = BloodRequest.objects.get(patient_name="Rahim Ahmed")
        response = self.client.get(reverse("request_detail", args=[blood_request.pk]))
        self.assertContains(response, "Feni General Hospital")
        self.assertContains(response, "Compatible Donor Groups")
        # A+ request: available compatible donors include O+ Arif and O- Nusrat.
        self.assertContains(response, "Arifur Rahaman")
        self.assertContains(response, "Nusrat Jahan")

    def test_home_and_dashboard_statistics(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Find a donor. Save a life.")
        self.assertContains(response, "Rahim Ahmed")  # recent active request

        self.client.force_login(self.arif)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["my_requests_count"], 1)
        self.assertEqual(response.context["my_pending_count"], 1)
        self.assertEqual(response.context["available_donors"], 2)
        self.assertEqual(response.context["active_requests"], 1)
        self.assertContains(response, "My Donor Profile")
