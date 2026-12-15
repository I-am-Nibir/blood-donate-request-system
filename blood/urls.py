from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("register/", views.register, name="register"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_update, name="profile_update"),
    path("donors/", views.donor_list, name="donor_list"),
    path("donors/<int:pk>/", views.donor_detail, name="donor_detail"),
    path("donors/create/", views.donor_create, name="donor_create"),
    path("donors/edit/", views.donor_update, name="donor_update"),
    path("donors/delete/", views.donor_delete, name="donor_delete"),
    path("requests/", views.request_list, name="request_list"),
    path("requests/<int:pk>/", views.request_detail, name="request_detail"),
    path("requests/create/", views.request_create, name="request_create"),
    path("requests/<int:pk>/edit/", views.request_update, name="request_update"),
    path("requests/<int:pk>/delete/", views.request_delete, name="request_delete"),
    path("requests/<int:pk>/status/", views.request_status_update, name="request_status_update"),
    path("my-requests/", views.my_requests, name="my_requests"),
]
