from django.db import models
from django.db import models
from django.conf import settings
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime
import holidays
from .manager import LeaveManager
from django.db.models.signals import post_save
from django.utils.translation import gettext_lazy as _
from datetime import timedelta, date
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
# Constants for leave types
SICK = 'sick'
CASUAL = 'casual'
EMERGENCY = 'emergency'
STUDY = 'study'
MATERNITY = 'maternity'
BEREAVEMENT = 'bereavement'
QUARANTINE = 'quarantine'
COMPENSATORY = 'compensatory'
SABBATICAL = 'sabbatical'

LEAVE_TYPE = (
    (SICK, 'Sick Leave'),
    (CASUAL, 'Casual Leave'),
    (EMERGENCY, 'Emergency Leave'),
    (STUDY, 'Study Leave'),
    (MATERNITY, 'Maternity Leave'),
    (BEREAVEMENT, 'Bereavement Leave'),
    (QUARANTINE, 'Self Quarantine'),
    (COMPENSATORY, 'Compensatory Leave'),
    (SABBATICAL, 'Sabbatical Leave')
)

STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Cancelled', 'Cancelled'),
    ]


DAYS = 30

class Holiday(models.Model):
    date = models.DateField(unique=True)
    description = models.CharField(max_length=255)

    def __str__(self):
        return f"{self.date} - {self.description}"
    


class User(AbstractUser):
    is_organisor = models.BooleanField(default=False)
    is_employee = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        # Ensure the first superuser is always an organisor
        if self.is_superuser:
            self.is_organisor = True
            self.is_employee = False
        super().save(*args, **kwargs)

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    gender = models.CharField(max_length=10, choices=[("Male", "Male"), ("Female", "Female")], blank=True)
    department = models.CharField(max_length=100, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    country = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)

# Signal to create UserProfile automatically when a User is created

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created and not UserProfile.objects.filter(user=instance).exists():
        UserProfile.objects.create(user=instance)
       



class Leave(models.Model):
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPE)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Pending')
    applied_on = models.DateTimeField(auto_now_add=True)
    updated_on = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.leave_type} ({self.status})"
    
    objects = LeaveManager()
    @property
    def leave_days(self):
        if self.start_date > self.end_date:
            return 0
        return (self.end_date - self.start_date).days + 1

    @property
    def days_applied(self):
        if self.start_date > self.end_date:
            return 0

        total_days = (self.end_date - self.start_date).days + 1
        country_holidays = holidays.CountryHoliday('KE')  # Kenya holidays

        working_days = sum(
            1 for day in range(total_days)
            if (self.start_date + timedelta(days=day)).weekday() < 5 and
               (self.start_date + timedelta(days=day)) not in country_holidays
        )
        return working_days

    @property
    def total_entitlement(self):
        return DAYS

    @property
    def balance_brought_forward(self):
        last_year = date.today().year - 1
        start_of_last_year = date(last_year, 7, 1)
        end_of_last_year = date(last_year + 1, 6, 30)
        past_leaves = Leave.objects.filter(
            user=self.user,
            start_date__range=[start_of_last_year, end_of_last_year],
            status='Approved'
        )
        total_days_taken = sum(leave.days_applied for leave in past_leaves)
        return max(0, DAYS - total_days_taken)

    @property
    def leave_balance(self):
        current_year = date.today().year
        start_of_year = date(current_year, 7, 1)
        end_of_year = date(current_year + 1, 6, 30)
        taken_leaves = Leave.objects.filter(
            user=self.user,
            start_date__range=[start_of_year, end_of_year],
            status='Approved'
        )
        total_days_taken = sum(leave.days_applied for leave in taken_leaves)
        return max(0, self.total_entitlement + self.balance_brought_forward - total_days_taken)

    @property
    def resumption_date(self):
        resumption_date = self.end_date
        country_holidays = holidays.CountryHoliday('KE')

        while True:
            resumption_date += timedelta(days=1)
            if resumption_date.weekday() >= 5:  # Weekend
                continue
            if resumption_date in country_holidays:  # Holiday
                continue
            break  # Next working day found

        return resumption_date

    # Action methods
    def approve_leave(self):
        if self.status != 'Approved':
            self.status = 'Approved'
            self.save()

    def unapprove_leave(self):
        if self.status == 'Approved':
            self.status = 'Pending'
            self.save()

    def cancel_leave(self):
        self.status = 'Cancelled'
        self.save()

    def reject_leave(self):
        self.status = 'Rejected'
        self.save()

    # Status checks
    @property
    def is_approved(self):
        return self.status == 'Approved'

    @property
    def is_rejected(self):
        return self.status == 'Rejected'