from django.contrib import admin

from .models import BloodRequest, DonorProfile, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "phone", "blood_group", "location"]
    search_fields = ["user__username", "phone", "location"]
    list_filter = ["blood_group"]


@admin.register(DonorProfile)
class DonorProfileAdmin(admin.ModelAdmin):
    list_display = ["name", "blood_group", "location", "phone", "availability", "last_donation_date"]
    search_fields = ["name", "phone", "location"]
    list_filter = ["blood_group", "availability", "location"]
    list_editable = ["availability"]


@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = ["patient_name", "blood_group", "hospital_name", "location",
                    "required_date", "bags_required", "status", "priority", "requester"]
    search_fields = ["patient_name", "hospital_name", "location", "contact_number"]
    list_filter = ["blood_group", "status", "priority", "location"]
    list_editable = ["status", "priority"]
    date_hierarchy = "required_date"
