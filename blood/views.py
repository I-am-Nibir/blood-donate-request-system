from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BloodRequestForm, DonorProfileForm, RegisterForm, UserProfileForm
from .models import BLOOD_GROUPS, BloodRequest, DonorProfile, UserProfile


def home(request):
    stats = {
        "total_donors": DonorProfile.objects.count(),
        "available_donors": DonorProfile.objects.filter(
            availability=DonorProfile.Availability.AVAILABLE).count(),
        "active_requests": BloodRequest.objects.filter(
            status=BloodRequest.Status.PENDING).count(),
        "fulfilled_requests": BloodRequest.objects.filter(
            status=BloodRequest.Status.FULFILLED).count(),
    }
    recent_requests = BloodRequest.objects.filter(
        status=BloodRequest.Status.PENDING).select_related("requester")[:5]
    return render(request, "blood/home.html", {"stats": stats, "recent_requests": recent_requests})


def about(request):
    return render(request, "blood/about.html")


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Account created successfully. Welcome!")
        return redirect("dashboard")
    return render(request, "registration/register.html", {"form": form})


@login_required
def dashboard(request):
    my_requests = BloodRequest.objects.filter(requester=request.user)
    context = {
        "donor_profile": getattr(request.user, "donor_profile", None),
        "my_requests_count": my_requests.count(),
        "my_pending_count": my_requests.filter(status=BloodRequest.Status.PENDING).count(),
        "my_fulfilled_count": my_requests.filter(status=BloodRequest.Status.FULFILLED).count(),
        "total_donors": DonorProfile.objects.count(),
        "available_donors": DonorProfile.objects.filter(
            availability=DonorProfile.Availability.AVAILABLE).count(),
        "active_requests": BloodRequest.objects.filter(
            status=BloodRequest.Status.PENDING).count(),
        "recent_my_requests": my_requests[:5],
        "donors_by_group": DonorProfile.objects.values("blood_group")
            .annotate(total=Count("id")).order_by("blood_group"),
    }
    return render(request, "blood/dashboard.html", context)


@login_required
def profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    return render(request, "blood/profile.html", {
        "user_profile": user_profile,
        "donor_profile": getattr(request.user, "donor_profile", None),
    })


@login_required
def profile_update(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    form = UserProfileForm(request.POST or None, request.FILES or None, instance=user_profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your profile has been updated.")
        return redirect("profile")
    return render(request, "blood/profile_form.html", {"form": form})


# --- Donor profiles -------------------------------------------------------

def donor_list(request):
    donors = DonorProfile.objects.select_related("user").all()
    blood_group = request.GET.get("blood_group", "")
    location = request.GET.get("location", "").strip()
    availability = request.GET.get("availability", "")
    query = request.GET.get("q", "").strip()
    if blood_group:
        donors = donors.filter(blood_group=blood_group)
    if location:
        donors = donors.filter(location__icontains=location)
    if availability:
        donors = donors.filter(availability=availability)
    if query:
        donors = donors.filter(Q(name__icontains=query) | Q(location__icontains=query))
    page = Paginator(donors, 9).get_page(request.GET.get("page"))
    return render(request, "blood/donor_list.html", {
        "page_obj": page, "blood_groups": BLOOD_GROUPS,
        "availability_choices": DonorProfile.Availability.choices,
        "filters": {"blood_group": blood_group, "location": location,
                    "availability": availability, "q": query},
    })


def donor_detail(request, pk):
    donor = get_object_or_404(DonorProfile.objects.select_related("user"), pk=pk)
    return render(request, "blood/donor_detail.html", {"donor": donor})


@login_required
def donor_create(request):
    if hasattr(request.user, "donor_profile"):
        messages.info(request, "You already have a donor profile. You can edit it here.")
        return redirect("donor_update")
    initial = {}
    profile_obj = getattr(request.user, "profile", None)
    if profile_obj:
        initial = {"name": request.user.get_full_name() or request.user.username,
                   "blood_group": profile_obj.blood_group, "phone": profile_obj.phone,
                   "location": profile_obj.location}
    form = DonorProfileForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        donor = form.save(commit=False)
        donor.user = request.user
        donor.save()
        messages.success(request, "Donor profile created. Thank you for registering as a donor!")
        return redirect("donor_detail", pk=donor.pk)
    return render(request, "blood/donor_form.html", {"form": form, "title": "Become a Donor"})


@login_required
def donor_update(request):
    donor = get_object_or_404(DonorProfile, user=request.user)
    form = DonorProfileForm(request.POST or None, instance=donor)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Donor profile updated.")
        return redirect("donor_detail", pk=donor.pk)
    return render(request, "blood/donor_form.html", {"form": form, "title": "Edit Donor Profile"})


@login_required
def donor_delete(request):
    donor = get_object_or_404(DonorProfile, user=request.user)
    if request.method == "POST":
        donor.delete()
        messages.success(request, "Donor profile deleted.")
        return redirect("dashboard")
    return render(request, "blood/donor_confirm_delete.html", {"donor": donor})


# --- Blood requests -------------------------------------------------------

def request_list(request):
    requests_qs = BloodRequest.objects.select_related("requester").all()
    blood_group = request.GET.get("blood_group", "")
    location = request.GET.get("location", "").strip()
    status = request.GET.get("status", "")
    if blood_group:
        requests_qs = requests_qs.filter(blood_group=blood_group)
    if location:
        requests_qs = requests_qs.filter(location__icontains=location)
    if status:
        requests_qs = requests_qs.filter(status=status)
    page = Paginator(requests_qs, 9).get_page(request.GET.get("page"))
    return render(request, "blood/request_list.html", {
        "page_obj": page, "blood_groups": BLOOD_GROUPS,
        "status_choices": BloodRequest.Status.choices,
        "filters": {"blood_group": blood_group, "location": location, "status": status},
    })


def request_detail(request, pk):
    blood_request = get_object_or_404(
        BloodRequest.objects.select_related("requester"), pk=pk)
    matching_donors = DonorProfile.objects.filter(
        blood_group__in=blood_request.compatible_donor_groups,
        availability=DonorProfile.Availability.AVAILABLE,
    )[:6]
    return render(request, "blood/request_detail.html", {
        "blood_request": blood_request, "matching_donors": matching_donors,
    })


@login_required
def request_create(request):
    form = BloodRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        blood_request = form.save(commit=False)
        blood_request.requester = request.user
        blood_request.save()
        messages.success(request, "Blood request created successfully.")
        return redirect("request_detail", pk=blood_request.pk)
    return render(request, "blood/request_form.html",
                  {"form": form, "title": "Create Blood Request"})


@login_required
def my_requests(request):
    requests_qs = BloodRequest.objects.filter(requester=request.user)
    status = request.GET.get("status", "")
    if status:
        requests_qs = requests_qs.filter(status=status)
    page = Paginator(requests_qs, 10).get_page(request.GET.get("page"))
    return render(request, "blood/my_requests.html", {
        "page_obj": page, "status_choices": BloodRequest.Status.choices,
        "filters": {"status": status},
    })


@login_required
def request_update(request, pk):
    # Ownership restriction: only the requester can edit (404 for others).
    blood_request = get_object_or_404(BloodRequest, pk=pk, requester=request.user)
    form = BloodRequestForm(request.POST or None, instance=blood_request)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Blood request updated.")
        return redirect("request_detail", pk=blood_request.pk)
    return render(request, "blood/request_form.html",
                  {"form": form, "title": "Edit Blood Request"})


@login_required
def request_delete(request, pk):
    blood_request = get_object_or_404(BloodRequest, pk=pk, requester=request.user)
    if request.method == "POST":
        blood_request.delete()
        messages.success(request, "Blood request deleted.")
        return redirect("my_requests")
    return render(request, "blood/request_confirm_delete.html",
                  {"blood_request": blood_request})


@login_required
@require_POST
def request_status_update(request, pk):
    blood_request = get_object_or_404(BloodRequest, pk=pk, requester=request.user)
    new_status = request.POST.get("status", "")
    if new_status in BloodRequest.Status.values:
        blood_request.status = new_status
        blood_request.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Request status updated to {blood_request.get_status_display()}.")
    else:
        messages.error(request, "Invalid status.")
    return redirect("request_detail", pk=blood_request.pk)
