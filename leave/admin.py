from django.contrib import admin
from .models import  User, UserProfile
from leave.models import Leave
from django.contrib import admin

# Register your models here.

admin.site.register(Leave)
admin.site.register(UserProfile)
admin.site.register(User)
