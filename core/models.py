from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from django.utils.text import slugify

class Gym(models.Model):
    name = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, unique=True)
    logo = models.ImageField(upload_to="gym_logos/", blank=True)
    contact_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name) or "gym"
            candidate, n = base, 2
            while Gym.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate, n = f"{base}-{n}", n + 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class User(AbstractUser):
    class Role(models.TextChoices):
        PLATFORM_ADMIN = "PLATFORM_ADMIN", "Platform Super Admin"
        ADMIN = "ADMIN", "Gym Admin"
        TRAINER = "TRAINER", "Trainer"
        MEMBER = "MEMBER", "Member"
    gym = models.ForeignKey(Gym, null=True, blank=True, on_delete=models.PROTECT, related_name="users")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER)
    approved = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role, self.approved = self.Role.PLATFORM_ADMIN, True
        super().save(*args, **kwargs)

class MemberProfile(models.Model):
    class BloodGroup(models.TextChoices):
        A_POS="A+","A+"; A_NEG="A-","A-"; B_POS="B+","B+"; B_NEG="B-","B-"
        AB_POS="AB+","AB+"; AB_NEG="AB-","AB-"; O_POS="O+","O+"; O_NEG="O-","O-"
    gym = models.ForeignKey(Gym, on_delete=models.PROTECT, related_name="members")
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="member_profile")
    full_name = models.CharField(max_length=140)
    age = models.PositiveSmallIntegerField()
    weight_kg = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    height_cm = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    address = models.TextField()
    blood_group = models.CharField(max_length=20, choices=BloodGroup.choices, blank=True)
    mobile_number = models.CharField(max_length=15)
    whatsapp_number = models.CharField(max_length=15)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.full_name

class TrainerProfile(models.Model):
    gym = models.ForeignKey(Gym, on_delete=models.PROTECT, related_name="trainers")
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="trainer_profile")
    full_name = models.CharField(max_length=140)
    mobile_number = models.CharField(max_length=15)
    specialization = models.CharField(max_length=120, blank=True)
    def __str__(self): return self.full_name

class MembershipPlan(models.Model):
    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name="plans")
    name = models.CharField(max_length=80)
    duration_days = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))])
    is_active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["gym", "name"], name="unique_plan_name_per_gym")]
    def __str__(self): return f"{self.name} ({self.duration_days} days)"

class Membership(models.Model):
    class Status(models.TextChoices):
        PENDING="PENDING","Pending approval"; ACTIVE="ACTIVE","Active"; EXPIRED="EXPIRED","Expired"; REJECTED="REJECTED","Rejected"
    gym = models.ForeignKey(Gym, on_delete=models.PROTECT, related_name="memberships")
    member = models.ForeignKey(MemberProfile, on_delete=models.PROTECT, related_name="memberships")
    plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT)
    requested_at = models.DateTimeField(auto_now_add=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    approved_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_memberships")
    def __str__(self): return f"{self.member.full_name} - {self.plan.name}"

class Payment(models.Model):
    class Status(models.TextChoices):
        PENDING="PENDING","Pending"; PAID="PAID","Paid"; FAILED="FAILED","Failed"; REFUNDED="REFUNDED","Refunded"
    gym = models.ForeignKey(Gym, on_delete=models.PROTECT, related_name="payments")
    membership = models.ForeignKey(Membership, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    payment_method = models.CharField(max_length=30)
    transaction_reference = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    paid_at = models.DateTimeField(null=True, blank=True)
    recorded_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    def __str__(self): return f"Payment #{self.pk} - {self.amount}"

class Expense(models.Model):
    gym = models.ForeignKey(Gym, on_delete=models.PROTECT, related_name="expenses")
    category = models.CharField(max_length=80)
    description = models.CharField(max_length=240)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    expense_date = models.DateField(default=timezone.localdate)
    recorded_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    def __str__(self): return f"{self.category}: {self.amount}"

class Attendance(models.Model):
    class Method(models.TextChoices):
        MANUAL="MANUAL","Manual"; QR="QR","QR code"
    gym = models.ForeignKey(Gym, on_delete=models.PROTECT, related_name="attendance")
    member = models.ForeignKey(MemberProfile, on_delete=models.PROTECT, related_name="attendance")
    check_in = models.DateTimeField(default=timezone.now)
    check_out = models.DateTimeField(null=True, blank=True)
    method = models.CharField(max_length=10, choices=Method.choices)
    marked_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    class Meta: ordering = ["-check_in"]
    def __str__(self): return f"{self.member.full_name} - {self.check_in:%d %b %Y %H:%M}"

class QRToken(models.Model):
    gym = models.ForeignKey(Gym, on_delete=models.CASCADE)
    member = models.ForeignKey(MemberProfile, on_delete=models.CASCADE, related_name="qr_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
