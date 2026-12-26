from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Gym, MemberProfile, TrainerProfile, MembershipPlan, Membership, Payment, Expense, Attendance, QRToken

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username","email","role","gym","approved","is_staff")
    list_filter = ("role","gym","approved")
admin.site.register([Gym,MemberProfile,TrainerProfile,MembershipPlan,Membership,Payment,Expense,Attendance,QRToken])
