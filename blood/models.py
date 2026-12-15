from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse

BLOOD_GROUPS = [(g, g) for g in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]]

phone_validator = RegexValidator(
    regex=r"^(\+880|0)1[3-9]\d{8}$",
    message="Enter a valid Bangladeshi mobile number, e.g. 01712345678.",
)

# Which recipient blood groups each donor group can give to (bonus compatibility info).
CAN_DONATE_TO = {
    "O-": ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"],
    "O+": ["O+", "A+", "B+", "AB+"],
    "A-": ["A-", "A+", "AB-", "AB+"],
    "A+": ["A+", "AB+"],
    "B-": ["B-", "B+", "AB-", "AB+"],
    "B+": ["B+", "AB+"],
    "AB-": ["AB-", "AB+"],
    "AB+": ["AB+"],
}
CAN_RECEIVE_FROM = {
    group: [donor for donor, recipients in CAN_DONATE_TO.items() if group in recipients]
    for group in CAN_DONATE_TO
}


class UserProfile(models.Model):
    """Extra account information collected at registration (PDF section 1)."""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=15, validators=[phone_validator], blank=True)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS, blank=True)
    location = models.CharField(max_length=100, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    profile_picture = models.ImageField(upload_to="profile_pictures/", null=True, blank=True)

    def __str__(self):
        return f"Profile of {self.user.username}"

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        from datetime import date
        today = date.today()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class DonorProfile(models.Model):
    class Availability(models.TextChoices):
        AVAILABLE = "available", "Available"
        NOT_AVAILABLE = "not_available", "Not Available"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="donor_profile")
    name = models.CharField(max_length=100)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    phone = models.CharField(max_length=15, validators=[phone_validator])
    location = models.CharField(max_length=100)
    last_donation_date = models.DateField(null=True, blank=True)
    availability = models.CharField(max_length=20, choices=Availability.choices, default=Availability.AVAILABLE)
    description = models.TextField(blank=True, help_text="Short description about yourself as a donor.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.blood_group}) - {self.location}"

    def get_absolute_url(self):
        return reverse("donor_detail", args=[self.pk])

    @property
    def can_donate_to(self):
        return CAN_DONATE_TO.get(self.blood_group, [])


class BloodRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        FULFILLED = "fulfilled", "Fulfilled"
        CANCELLED = "cancelled", "Cancelled"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blood_requests")
    patient_name = models.CharField(max_length=100)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS, verbose_name="Blood group required")
    hospital_name = models.CharField(max_length=150)
    location = models.CharField(max_length=100, verbose_name="Hospital location")
    required_date = models.DateField()
    bags_required = models.PositiveIntegerField(
        verbose_name="Number of bags",
        validators=[MinValueValidator(1, "Number of bags must be at least 1."),
                    MaxValueValidator(20, "Number of bags cannot exceed 20.")],
    )
    contact_number = models.CharField(max_length=15, validators=[phone_validator])
    description = models.TextField(verbose_name="Reason / description", blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.blood_group} for {self.patient_name} at {self.hospital_name}"

    def get_absolute_url(self):
        return reverse("request_detail", args=[self.pk])

    @property
    def compatible_donor_groups(self):
        return CAN_RECEIVE_FROM.get(self.blood_group, [])
