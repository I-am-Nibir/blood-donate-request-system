from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from blood.models import BloodRequest, DonorProfile, UserProfile

DONORS = [
    # username, full name, blood, phone, location, days since donation, availability
    ("arif", "Arifur Rahaman", "O+", "01712345678", "Feni", 120, "available"),
    ("sarah", "Sarah Khan", "A+", "01812345678", "Dhaka", 90, "available"),
    ("rahim", "Rahim Uddin", "B+", "01912345678", "Chattogram", 30, "not_available"),
    ("nusrat", "Nusrat Jahan", "O-", "01612345678", "Feni", 200, "available"),
    ("tanvir", "Tanvir Hasan", "AB+", "01512345678", "Dhaka", 150, "available"),
    ("farhana", "Farhana Akter", "A-", "01312345678", "Khulna", 80, "available"),
    ("imran", "Imran Hossain", "B-", "01412345678", "Sylhet", 45, "not_available"),
    ("mim", "Mim Chowdhury", "O+", "01798765432", "Dhaka", 180, "available"),
]

REQUESTS = [
    # requester username, patient, blood, hospital, location, days ahead, bags, contact, status, priority
    ("arif", "Rahim Ahmed", "A+", "Feni General Hospital", "Feni", 3, 2, "01712345678", "pending", "urgent"),
    ("sarah", "Karim Uddin", "O+", "Dhaka Medical College", "Dhaka", 5, 3, "01812345678", "pending", "high"),
    ("nusrat", "Fatema Begum", "B+", "Chattogram Medical College", "Chattogram", 7, 1, "01612345678", "pending", "medium"),
    ("tanvir", "Hasan Ali", "AB+", "Square Hospital", "Dhaka", 2, 2, "01512345678", "fulfilled", "high"),
    ("farhana", "Rina Das", "O-", "Khulna Medical College", "Khulna", 10, 2, "01312345678", "pending", "medium"),
]


class Command(BaseCommand):
    help = "Create demo users, donor profiles, and blood requests (idempotent)."

    def handle(self, *args, **options):
        today = date.today()
        users = {}
        for username, full_name, blood, phone, location, days_ago, availability in DONORS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": f"{username}@example.com"},
            )
            parts = full_name.split(" ", 1)
            user.first_name = parts[0]
            user.last_name = parts[1] if len(parts) > 1 else ""
            if created:
                user.set_password("Demo@12345")
            user.save()
            users[username] = user
            UserProfile.objects.update_or_create(
                user=user,
                defaults={"phone": phone, "blood_group": blood, "location": location},
            )
            DonorProfile.objects.update_or_create(
                user=user,
                defaults={
                    "name": full_name, "blood_group": blood, "phone": phone,
                    "location": location,
                    "last_donation_date": today - timedelta(days=days_ago),
                    "availability": availability,
                    "description": f"Regular blood donor from {location}. Happy to help in emergencies.",
                },
            )

        for (username, patient, blood, hospital, location, days_ahead, bags,
             contact, status, priority) in REQUESTS:
            BloodRequest.objects.update_or_create(
                requester=users[username], patient_name=patient,
                defaults={
                    "blood_group": blood, "hospital_name": hospital,
                    "location": location,
                    "required_date": today + timedelta(days=days_ahead),
                    "bags_required": bags, "contact_number": contact,
                    "description": "Blood needed for surgery. Please contact if you can donate.",
                    "status": status, "priority": priority,
                },
            )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {DonorProfile.objects.count()} donors and "
            f"{BloodRequest.objects.count()} blood requests. "
            "Demo login: arif / Demo@12345 (local demo only)."
        ))
