from datetime import date

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import BLOOD_GROUPS, BloodRequest, DonorProfile, UserProfile

INPUT = {"class": "form-control"}
SELECT = {"class": "form-select"}


class RegisterForm(UserCreationForm):
    full_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs=INPUT))
    email = forms.EmailField(widget=forms.EmailInput(attrs=INPUT))
    phone = forms.CharField(max_length=15, widget=forms.TextInput(attrs={**INPUT, "placeholder": "01712345678"}))
    blood_group = forms.ChoiceField(choices=[("", "Select blood group")] + BLOOD_GROUPS, widget=forms.Select(attrs=SELECT))
    location = forms.CharField(max_length=100, widget=forms.TextInput(attrs=INPUT))
    date_of_birth = forms.DateField(
        required=False, widget=forms.DateInput(attrs={**INPUT, "type": "date"}),
        help_text="Optional.",
    )

    class Meta:
        model = User
        fields = ["username", "full_name", "email", "phone", "blood_group", "location",
                  "date_of_birth", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("username", "password1", "password2"):
            self.fields[name].widget.attrs["class"] = "form-control"

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get("date_of_birth")
        if dob and dob > date.today():
            raise forms.ValidationError("Date of birth cannot be in the future.")
        return dob

    def save(self, commit=True):
        user = super().save(commit=False)
        full_name = self.cleaned_data["full_name"].strip()
        parts = full_name.split(" ", 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ""
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            UserProfile.objects.create(
                user=user,
                phone=self.cleaned_data["phone"],
                blood_group=self.cleaned_data["blood_group"],
                location=self.cleaned_data["location"],
                date_of_birth=self.cleaned_data.get("date_of_birth"),
            )
        return user


class UserProfileForm(forms.ModelForm):
    full_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs=INPUT))
    email = forms.EmailField(widget=forms.EmailInput(attrs=INPUT))

    class Meta:
        model = UserProfile
        fields = ["full_name", "email", "phone", "blood_group", "location",
                  "date_of_birth", "profile_picture"]
        widgets = {
            "phone": forms.TextInput(attrs=INPUT),
            "blood_group": forms.Select(attrs=SELECT),
            "location": forms.TextInput(attrs=INPUT),
            "date_of_birth": forms.DateInput(attrs={**INPUT, "type": "date"}),
            "profile_picture": forms.ClearableFileInput(attrs=INPUT),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["full_name"].initial = self.instance.user.get_full_name()
            self.fields["email"].initial = self.instance.user.email

    def clean_date_of_birth(self):
        dob = self.cleaned_data.get("date_of_birth")
        if dob and dob > date.today():
            raise forms.ValidationError("Date of birth cannot be in the future.")
        return dob

    def save(self, commit=True):
        profile = super().save(commit=False)
        parts = self.cleaned_data["full_name"].strip().split(" ", 1)
        profile.user.first_name = parts[0]
        profile.user.last_name = parts[1] if len(parts) > 1 else ""
        profile.user.email = self.cleaned_data["email"]
        if commit:
            profile.user.save()
            profile.save()
        return profile


class DonorProfileForm(forms.ModelForm):
    class Meta:
        model = DonorProfile
        fields = ["name", "blood_group", "phone", "location",
                  "last_donation_date", "availability", "description"]
        widgets = {
            "name": forms.TextInput(attrs=INPUT),
            "blood_group": forms.Select(attrs=SELECT),
            "phone": forms.TextInput(attrs={**INPUT, "placeholder": "01712345678"}),
            "location": forms.TextInput(attrs=INPUT),
            "last_donation_date": forms.DateInput(attrs={**INPUT, "type": "date"}),
            "availability": forms.Select(attrs=SELECT),
            "description": forms.Textarea(attrs={**INPUT, "rows": 3}),
        }

    def clean_last_donation_date(self):
        value = self.cleaned_data.get("last_donation_date")
        if value and value > date.today():
            raise forms.ValidationError("Last donation date cannot be in the future.")
        return value


class BloodRequestForm(forms.ModelForm):
    class Meta:
        model = BloodRequest
        fields = ["patient_name", "blood_group", "hospital_name", "location",
                  "required_date", "bags_required", "contact_number",
                  "description", "priority", "status"]
        widgets = {
            "patient_name": forms.TextInput(attrs=INPUT),
            "blood_group": forms.Select(attrs=SELECT),
            "hospital_name": forms.TextInput(attrs=INPUT),
            "location": forms.TextInput(attrs=INPUT),
            "required_date": forms.DateInput(attrs={**INPUT, "type": "date"}),
            "bags_required": forms.NumberInput(attrs={**INPUT, "min": 1, "max": 20}),
            "contact_number": forms.TextInput(attrs={**INPUT, "placeholder": "01712345678"}),
            "description": forms.Textarea(attrs={**INPUT, "rows": 3}),
            "priority": forms.Select(attrs=SELECT),
            "status": forms.Select(attrs=SELECT),
        }

    def clean_required_date(self):
        value = self.cleaned_data.get("required_date")
        # New requests must not be in the past; existing ones may be edited after the date.
        if value and not self.instance.pk and value < date.today():
            raise forms.ValidationError("Required date cannot be in the past.")
        return value

    def clean_bags_required(self):
        value = self.cleaned_data.get("bags_required")
        if value is not None and value < 1:
            raise forms.ValidationError("Number of bags must be a positive number.")
        return value
