from django import forms
from .models import Leave
import datetime
from django.contrib.auth import get_user_model
from django.utils import timezone
from django import forms
from django.utils import timezone
from .models import Leave, DAYS, STATUS_CHOICES
from django.contrib.auth.forms import UserCreationForm
from .models import User, UserProfile
from django.contrib.auth.forms import PasswordResetForm
from .models import Leave


User = get_user_model()


from django import forms
from django.utils import timezone
from .models import Leave
from django.conf import settings

class LeaveCreationForm(forms.ModelForm):
    reason = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    leave_balance = forms.CharField(label='Leave Balance', required=False, widget=forms.TextInput(attrs={'readonly': 'readonly'}))
    total_entitlement = forms.CharField(label='Leave Entitlement', required=False, widget=forms.TextInput(attrs={'readonly': 'readonly'}))
    balance_brought_forward = forms.CharField(label='Balance Brought Forward', required=False, widget=forms.TextInput(attrs={'readonly': 'readonly'}))

    class Meta:
        model = Leave
        fields = ['start_date', 'end_date', 'leave_type', 'reason']  # ✅ Use model fields

        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'end_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super(LeaveCreationForm, self).__init__(*args, **kwargs)
        self.initialize_user_fields(user)

    def initialize_user_fields(self, user):
        """ ✅ Fetch last leave details of the user and set default values """
        if user is not None:
            leave_instance = Leave.objects.filter(user=user).last()

            if leave_instance:
                self.fields['leave_balance'].initial = getattr(leave_instance, 'leave_balance', 0)
                self.fields['total_entitlement'].initial = getattr(leave_instance, 'total_entitlement', 30)
                self.fields['balance_brought_forward'].initial = getattr(leave_instance, 'balance_brought_forward', 0)
            else:
                self.fields['leave_balance'].initial = 0
                self.fields['total_entitlement'].initial = 30
                self.fields['balance_brought_forward'].initial = 0
        else:
            self.fields['leave_balance'].initial = 0
            self.fields['total_entitlement'].initial = 30
            self.fields['balance_brought_forward'].initial = 0

    def clean_end_date(self):  # ✅ Updated to match model field name
        """ ✅ Validate start and end dates """
        end_date = self.cleaned_data.get('end_date')
        start_date = self.cleaned_data.get('start_date')
        today_date = timezone.now().date()

        if not start_date or not end_date:
            raise forms.ValidationError("Both start and end dates are required.")

        if start_date < today_date or end_date < today_date:
            raise forms.ValidationError("Selected dates are incorrect, please select again.")
        elif start_date >= end_date:
            raise forms.ValidationError("End date must be after the start date.")

        return end_date




class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=[("organisor", "Organisor"), ("employee", "Employee")])
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    gender = forms.ChoiceField(choices=[("Male", "Male"), ("Female", "Female")], required=True)
    department = forms.CharField(max_length=100, required=True)
    birth_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=True)
    country = forms.CharField(max_length=100, required=True)
    city = forms.CharField(max_length=100, required=True)

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2", "role", "first_name", "last_name", "gender", "department", "birth_date", "country", "city"]

    def save(self, commit=True):
        user = super().save(commit=False)
        role = self.cleaned_data.get("role")
    
        if role == "organisor":
            user.is_organisor = True
            user.is_employee = False
        else:
            user.is_employee = True
            user.is_organisor = False

        if commit:
            user.save()  # This will trigger the post_save signal to create a UserProfile
        return user



class CustomPasswordResetForm(PasswordResetForm):
    username = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(max_length=254, required=True)

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        email = cleaned_data.get('email')
        
        if username and email:
            user_model = get_user_model()
            try:
                user = user_model.objects.get(username=username, email=email)
            except user_model.DoesNotExist:
                raise forms.ValidationError("The username and email do not match any user.")
        
        return cleaned_data  
       


class LeaveReportFilterForm(forms.Form):
    STATUS_CHOICES = [
        ('', 'All'),
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    status = forms.ChoiceField(choices=STATUS_CHOICES, required=False, label="Status")
    employee = forms.ModelChoiceField(queryset=User.objects.all(), required=False, label="Employee")
    leave_type = forms.ChoiceField(
    choices=[('', 'All')] + list(Leave._meta.get_field('leave_type').choices), 
    required=False, 
    label="Leave Type"
)

    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}), label="Start Date")
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}), label="End Date")
    

#leave report form

class LeaveReportFilterForm(forms.Form):
    status = forms.ChoiceField(
        choices=[('', 'All')] + STATUS_CHOICES,
        required=False,
        label='Status',
        widget=forms.Select(attrs={
            'class': 'mt-1 block w-full border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500'
        })
    )
    employee = forms.CharField(
        max_length=100,
        required=False,
        label='Employee',
        widget=forms.TextInput(attrs={
            'class': 'mt-1 block w-full border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
            'placeholder': 'Search by employee name...'
        })
    )
    leave_type = forms.CharField(
        max_length=100,
        required=False,
        label='Leave Type',
        widget=forms.TextInput(attrs={
            'class': 'mt-1 block w-full border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500',
            'placeholder': 'e.g., Annual, Sick, etc.'
        })
    )


#CRUD operartions

from django import forms
from django.contrib.auth.forms import UserChangeForm
from .models import User, UserProfile

class UserEditForm(UserChangeForm):
    password = None  # Exclude password

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'is_employee', 'is_organisor']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'w-full p-2 border rounded-lg'}),
            'last_name': forms.TextInput(attrs={'class': 'w-full p-2 border rounded-lg'}),
            'email': forms.EmailInput(attrs={'class': 'w-full p-2 border rounded-lg'}),
            'is_employee': forms.CheckboxInput(attrs={'class': 'mr-2'}),
            'is_organisor': forms.CheckboxInput(attrs={'class': 'mr-2'}),
        }


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['gender', 'department', 'birth_date', 'country', 'city']
        widgets = {
            'gender': forms.Select(attrs={'class': 'w-full p-2 border rounded-lg'}),
            'department': forms.TextInput(attrs={'class': 'w-full p-2 border rounded-lg'}),
            'birth_date': forms.DateInput(attrs={'class': 'w-full p-2 border rounded-lg', 'type': 'date'}),
            'country': forms.TextInput(attrs={'class': 'w-full p-2 border rounded-lg'}),
            'city': forms.TextInput(attrs={'class': 'w-full p-2 border rounded-lg'}),
        }

