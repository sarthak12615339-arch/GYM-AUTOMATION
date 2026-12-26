from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils.text import slugify
from .models import User, Gym, MemberProfile, MembershipPlan

class GymOwnerRegistrationForm(UserCreationForm):
    gym_name = forms.CharField(max_length=140, label="Business / Gym name")
    email = forms.EmailField()
    contact_phone = forms.CharField(max_length=20, required=False)
    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role, user.approved, user.is_staff = User.Role.ADMIN, True, True
        if commit:
            gym = Gym.objects.create(name=self.cleaned_data["gym_name"], contact_email=self.cleaned_data["email"], phone=self.cleaned_data.get("contact_phone", ""))
            user.gym = gym
            user.save()
        return user

class MemberRegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=140)
    age = forms.IntegerField(min_value=16, max_value=100)
    weight_kg = forms.DecimalField(required=False, min_value=1, max_value=500)
    height_cm = forms.DecimalField(required=False, min_value=50, max_value=260)
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}))
    blood_group = forms.ChoiceField(choices=[("", "Select / Prefer not to say")] + list(MemberProfile.BloodGroup.choices), required=False)
    mobile_number = forms.CharField(max_length=15)
    whatsapp_number = forms.CharField(max_length=15)
    plan = forms.ModelChoiceField(queryset=MembershipPlan.objects.none())
    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")
    def __init__(self, *args, gym, **kwargs):
        super().__init__(*args, **kwargs)
        self.gym = gym
        self.fields["plan"].queryset = MembershipPlan.objects.filter(gym=gym, is_active=True)
    def clean_mobile_number(self):
        value = self.cleaned_data["mobile_number"].strip().replace(" ", "")
        if not value.lstrip("+").isdigit() or not 10 <= len(value.lstrip("+")) <= 15:
            raise forms.ValidationError("Enter a valid mobile number.")
        return value
    def clean_whatsapp_number(self):
        value = self.cleaned_data["whatsapp_number"].strip().replace(" ", "")
        if not value.lstrip("+").isdigit() or not 10 <= len(value.lstrip("+")) <= 15:
            raise forms.ValidationError("Enter a valid WhatsApp number.")
        return value
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role, user.approved, user.gym = User.Role.MEMBER, False, self.gym
        if commit:
            user.save()
            profile = MemberProfile.objects.create(gym=self.gym, user=user, full_name=self.cleaned_data["full_name"],
                age=self.cleaned_data["age"], weight_kg=self.cleaned_data.get("weight_kg"),
                height_cm=self.cleaned_data.get("height_cm"), address=self.cleaned_data["address"],
                blood_group=self.cleaned_data.get("blood_group", ""), mobile_number=self.cleaned_data["mobile_number"],
                whatsapp_number=self.cleaned_data["whatsapp_number"])
            self.member_profile = profile
        return user
