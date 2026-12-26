from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup_gym, name="signup_gym"),
    path("register/<slug:gym_slug>/", views.register_member, name="register_member"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("pending-members/", views.pending_members, name="pending_members"),
    path("approve/<int:membership_id>/", views.approve_membership, name="approve_membership"),
    path("reject/<int:membership_id>/", views.reject_membership, name="reject_membership"),
]
