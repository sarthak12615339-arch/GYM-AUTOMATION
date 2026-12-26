from datetime import timedelta
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import GymOwnerRegistrationForm, MemberRegistrationForm
from .models import User, Gym, MemberProfile, Membership, Payment, Expense, Attendance

def home(request):
    return render(request, "core/home.html")

def signup_gym(request):
    if request.method == "POST":
        form = GymOwnerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"{user.gym.name} is ready. Configure your gym settings next.")
            return redirect("dashboard")
    else: form = GymOwnerRegistrationForm()
    return render(request, "core/gym_signup.html", {"form": form})

def register_member(request, gym_slug):
    gym = get_object_or_404(Gym, slug=gym_slug, is_active=True)
    if request.method == "POST":
        form = MemberRegistrationForm(request.POST, gym=gym)
        if form.is_valid():
            user = form.save()
            Membership.objects.create(gym=gym, member=user.member_profile, plan=form.cleaned_data["plan"])
            messages.success(request, f"Registration sent to {gym.name}. Await admin approval.")
            return redirect("login")
    else: form = MemberRegistrationForm(gym=gym)
    return render(request, "core/register.html", {"form": form, "gym": gym})

def is_approved_user(user):
    return user.is_authenticated and user.is_active and user.approved

@login_required
def dashboard(request):
    user = request.user
    if not is_approved_user(user):
        return render(request, "core/pending_approval.html")
    if user.role == User.Role.PLATFORM_ADMIN:
        return render(request, "core/platform_dashboard.html", {"gyms": Gym.objects.all().order_by("-created_at")})
    gym = user.gym
    if not gym or not gym.is_active:
        return render(request, "core/pending_approval.html")
    if user.role == User.Role.ADMIN:
        members = MemberProfile.objects.filter(gym=gym)
        income = Payment.objects.filter(gym=gym, status=Payment.Status.PAID).aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
        expenses = Expense.objects.filter(gym=gym).aggregate(v=Sum("amount"))["v"] or Decimal("0.00")
        context = {"gym":gym, "total_members":members.count(),
          "pending_memberships":Membership.objects.filter(gym=gym,status=Membership.Status.PENDING).count(),
          "income":income,"expenses":expenses,"profit":income-expenses,
          "recent_attendance":Attendance.objects.filter(gym=gym).select_related("member")[:8]}
        return render(request, "core/admin_dashboard.html", context)
    if user.role == User.Role.TRAINER:
        return render(request, "core/trainer_dashboard.html", {"gym":gym})
    profile = MemberProfile.objects.filter(gym=gym,user=user).first()
    memberships = profile.memberships.filter(gym=gym).select_related("plan").order_by("-requested_at") if profile else []
    return render(request, "core/member_dashboard.html", {"profile":profile,"memberships":memberships,"gym":gym})

def gym_admin_required(view_func):
    return login_required(user_passes_test(lambda u: is_approved_user(u) and u.role == User.Role.ADMIN and u.gym_id is not None, login_url="login")(view_func))

@gym_admin_required
def pending_members(request):
    gym = request.user.gym
    rows = Membership.objects.filter(gym=gym,status=Membership.Status.PENDING).select_related("member","plan","member__user")
    return render(request,"core/pending_members.html",{"rows":rows,"gym":gym})

@gym_admin_required
@require_POST
def approve_membership(request,membership_id):
    with transaction.atomic():
        membership = get_object_or_404(Membership.objects.select_for_update(),pk=membership_id,gym=request.user.gym,status=Membership.Status.PENDING)
        today = timezone.localdate()
        membership.start_date=today
        membership.end_date=today+timedelta(days=membership.plan.duration_days)
        membership.status=Membership.Status.ACTIVE
        membership.approved_by=request.user
        membership.save()
        membership.member.user.approved=True
        membership.member.user.save(update_fields=["approved"])
    messages.success(request,f"{membership.member.full_name}'s membership approved.")
    return redirect("pending_members")

@gym_admin_required
@require_POST
def reject_membership(request,membership_id):
    membership=get_object_or_404(Membership,pk=membership_id,gym=request.user.gym,status=Membership.Status.PENDING)
    membership.status=Membership.Status.REJECTED
    membership.approved_by=request.user
    membership.save(update_fields=["status","approved_by"])
    messages.success(request,"Membership request rejected.")
    return redirect("pending_members")
