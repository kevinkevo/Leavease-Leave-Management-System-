from django.shortcuts import render
from django.shortcuts import render,redirect,get_object_or_404
from django.http import HttpResponse,HttpResponseRedirect
from django.conf import settings
from django.db.models import Q
import datetime
from django.core.mail import send_mail
from django.contrib import messages
from django.urls import reverse
from leave.models import Leave
from leave.forms import LeaveCreationForm, CustomPasswordResetForm
from django.conf import settings
User = settings.AUTH_USER_MODEL
from django.contrib.auth import get_user_model
from .mixins import OrganisorAndLoginRequiredMixin
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import generic
from django.views.generic.base import TemplateView
from django.views.generic.base import RedirectView
from django.views import View
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.shortcuts import render
from django.http import HttpResponse
from django.utils.xmlutils import SimplerXMLGenerator
from reportlab.lib.pagesizes import letter  
from reportlab.pdfgen import canvas  
import io
from datetime import datetime

from collections import Counter
import json
from django.contrib.auth.views import PasswordResetView

from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from django.contrib import messages
from .forms import LeaveCreationForm
from django.contrib.auth.decorators import login_required
from .forms import UserRegistrationForm
from django.core.mail import send_mail
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

User = get_user_model()


@login_required
def add_user(request):
    if not request.user.is_organisor:
        messages.error(request, "Only organisors can add new users.")
        return redirect("leave:dashboard")  #  Redirect to dashboard

    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            new_user = form.save()

            # Generate reset password URL
            reset_password_url = f"http://127.0.0.1:8000{reverse('reset-password')}"

            # Prepare email context
            context = {
                "first_name": new_user.first_name,
                "username": new_user.username,
                "email": new_user.email,  # Include email
                "reset_password_url": reset_password_url,
            }

            # Render email template
            html_message = render_to_string("leave/emails/welcome_email.html", context)
            plain_message = strip_tags(html_message)

            # Send email
            email = EmailMultiAlternatives(
                subject="Welcome to Leave Management System",
                body=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[new_user.email],
            )
            email.attach_alternative(html_message, "text/html")
            email.send()

            messages.success(request, "User added successfully! A welcome email has been sent.")
            return redirect("leave:dashboard")  # Redirect to dashboard
    else:
        form = UserRegistrationForm()

    return render(request, "leave/add_user.html", {"form": form})



@login_required
def leave_creation(request):
    user = request.user  # ✅ Use system user

    if request.method == 'POST':
        form = LeaveCreationForm(request.POST, user=user)  # ✅ Pass user
        if form.is_valid():
            instance = form.save(commit=False)
            instance.user = user  # ✅ Save the logged-in user
            instance.first_name = user.first_name  # ✅ Store first name
            instance.last_name = user.last_name  # ✅ Store last name
            instance.email = user.email  # ✅ Store email
            instance.department = user.userprofile.department  # ✅ Fetchttp://127.0.0.1:8000/h from UserProfile (if exists)
            instance.save()
            
            messages.success(request, 'Leave Request Sent. Wait for Admin response.', 
                             extra_tags='alert alert-success alert-dismissible show')
            return redirect('leave:createleave')
        else:
            messages.error(request, 'Failed to request leave. Please check entry dates.', 
                           extra_tags='alert alert-warning alert-dismissible show')
    else:
        form = LeaveCreationForm(user=user)  # ✅ Pass user when initializing form

    dataset = {
        'form': form,
        'title': 'Apply for Leave'
    }
    return render(request, 'leave/create_leave.html', dataset)



	#function for sending email to person who applied addressing the status
def send_leave_status_email(leave):
    subject = f'Your Leave Request Status - {leave.status.capitalize()}'
    context = {
        'user': leave.user,
        'status': leave.status,
        'resumption_date': leave.resumption_date if leave.status == 'Approved' else None
    }
    html_message = render_to_string('leave/email_template.html', context)
    plain_message = strip_tags(html_message)
    send_mail(
        subject,
        plain_message,
        settings.DEFAULT_FROM_EMAIL,
        [leave.user.email],
        fail_silently=False,
    )



def leaves_list(request):
    leaves = Leave.objects.all_pending_leaves()
    return render(request, 'leave/leaves_recent.html', {'leave_list': leaves, 'title': 'Leaves List - Pending'})

def leaves_approved_list(request):
    leaves = Leave.objects.all_approved_leaves()
    return render(request, 'leave/leaves_approved.html', {'leave_list': leaves, 'title': 'Approved Leave List'})

def leaves_view(request, id):
    if not request.user.is_authenticated:
        return redirect('/')
    
    leave = get_object_or_404(Leave, id=id)
    return render(request, 'leave/leave_detail_view.html', {
        'leave': leave,  
        'title': f'{leave.user.username} - {leave.status} Leave'
    })

def approve_leave(request, id):
    if not (request.user.is_authenticated and request.user.is_organisor):
        return redirect('/')
    
    leave = get_object_or_404(Leave, id=id)
    leave.approve_leave()  #  Call model method to approve
    send_leave_status_email(leave)
    
    messages.success(
        request,
        f'Leave successfully approved for {leave.user.username}',
        extra_tags='alert alert-success alert-dismissible show'
    )
    return redirect('leave:userleaveview', id=id)


def cancel_leaves_list(request):
    leaves = Leave.objects.all_cancel_leaves()
    return render(request, 'leave/leaves_cancel.html', {'leave_list_cancel': leaves, 'title': 'Cancel Leave List'})

# Unapprove (set back to Pending)
def unapprove_leave(request, id):
    if not (request.user.is_authenticated and request.user.is_organisor):
        return redirect('/')
    
    leave = get_object_or_404(Leave, id=id)
    leave.unapprove_leave()  # Call model method to unapprove (set pending)
    send_leave_status_email(leave)
    
    messages.success(
        request,
        f'Leave for {leave.user.username} has been marked as pending.',
        extra_tags='alert alert-warning alert-dismissible show'
    )
    return redirect('leave:userleaveview', id=id)

# Cancel Leave
def cancel_leave(request, id):
    if not (request.user.is_authenticated and request.user.is_organisor):
        return redirect('/')
    
    leave = get_object_or_404(Leave, id=id)
    leave.cancel_leave()  # ✅ Call model method to cancel
    send_leave_status_email(leave)
    
    messages.success(
        request,
        'Leave is canceled.',
        extra_tags='alert alert-danger alert-dismissible show'
    )
    return redirect('leave:canceleaveslist')

# Uncancel (set back to Pending)
def uncancel_leave(request, id):
    if not (request.user.is_authenticated and request.user.is_organisor):
        return redirect('/')
    
    leave = get_object_or_404(Leave, id=id)
    leave.unapprove_leave()  # ✅ Reuse method to set as Pending
    send_leave_status_email(leave)
    
    messages.success(
        request,
        'Leave is uncanceled and now in pending list.',
        extra_tags='alert alert-info alert-dismissible show'
    )
    return redirect('leave:canceleaveslist')

def leave_rejected_list(request):
    leaves = Leave.objects.all_rejected_leaves()
    return render(request, 'leave/rejected_leaves_list.html', {'leave_list_rejected': leaves})

# Reject Leave
def reject_leave(request, id):
    if not (request.user.is_authenticated and request.user.is_organisor):
        return redirect('/')

    leave = get_object_or_404(Leave, id=id)
    leave.reject_leave()  # ✅ Call model method to reject
    send_leave_status_email(leave)

    messages.success(
        request,
        'Leave is rejected.',
        extra_tags='alert alert-danger alert-dismissible show'
    )
    return redirect('leave:leavesrejected')

# Unreject Leave (set back to Pending)
def unreject_leave(request, id):
    if not (request.user.is_authenticated and request.user.is_organisor):
        return redirect('/')

    leave = get_object_or_404(Leave, id=id)
    leave.unapprove_leave()  # ✅ Reuse method to set as Pending
    send_leave_status_email(leave)

    messages.success(
        request,
        'Leave is now back in pending list.',
        extra_tags='alert alert-info alert-dismissible show'
    )
    return redirect('leave:leavesrejected')

@login_required
def leave_history(request):
    user_leaves = Leave.objects.filter(user=request.user).order_by('-start_date')  # Order by latest first
    return render(request, 'leave/leave_history.html', {'leaves': user_leaves})



class CustomPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    template_name = 'registration/password_reset_form.html'

     # Add these ↓
    email_template_name = "registration/password_reset_email.txt"   # plain text fallback
    html_email_template_name = "registration/password_reset_email.html"  # your styled HTML
    subject_template_name = "registration/password_reset_subject.txt"  # subject line


class LandingPageView( generic.TemplateView):
	template_name = "landing.html"
	
class LandPageView( generic.TemplateView):
	template_name = "landpage.html"


class LeavePageView( generic.TemplateView):
	template_name = "leave/leaves.html"




#  staffs leaves table user only
def view_my_leave_table(request):
    if request.user.is_authenticated:
        # Fetch all leave records
        leaves = Leave.objects.all()

        dataset = {
            'leave_list': leaves,
            'title': 'Leaves List'
        }
    else:
        return redirect('registration:login')
    
    return render(request, 'leave/staff_leaves_table.html', dataset)



from django.shortcuts import render
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.db.models import Count
from weasyprint import HTML
from .models import Leave
from .forms import LeaveReportFilterForm
from django.db.models.expressions import RawSQL


def leave_report_view(request):
    form = LeaveReportFilterForm(request.GET or None)
    leaves = Leave.objects.all()

    # Apply filters if provided
    if form.is_valid():
        status = form.cleaned_data.get('status')
        employee = form.cleaned_data.get('employee')
        leave_type = form.cleaned_data.get('leave_type')

        if status:
            leaves = leaves.filter(status=status)
        if employee:
            leaves = leaves.filter(user__username__icontains=employee)
        if leave_type:
            leaves = leaves.filter(leave_type__icontains=leave_type)

    # Graph datasets
    status_count = leaves.values('status').annotate(total=Count('status'))
    monthly_trends = leaves.annotate(
    month=RawSQL("DATE_FORMAT(applied_on, '%%m')", [])
).values('month').annotate(total=Count('id'))
    leave_type_distribution = leaves.values('leave_type').annotate(total=Count('leave_type'))
    top_employees = leaves.values('user__username').annotate(total=Count('id')).order_by('-total')[:5]

    context = {
        'form': form,
        'leaves': leaves,
        'status_count': list(status_count),
        'monthly_trends': list(monthly_trends),
        'leave_type_distribution': list(leave_type_distribution),
        'top_employees': list(top_employees),
    }
    return render(request, 'leave/leave_report.html', context)


def leave_report_pdf(request):
    form = LeaveReportFilterForm(request.GET or None)
    leaves = Leave.objects.all()

    # Apply filters if provided
    if form.is_valid():
        status = form.cleaned_data.get('status')
        employee = form.cleaned_data.get('employee')
        leave_type = form.cleaned_data.get('leave_type')

        if status:
            leaves = leaves.filter(status=status)
        if employee:
            leaves = leaves.filter(user__username__icontains=employee)
        if leave_type:
            leaves = leaves.filter(leavetype__icontains=leave_type)

    # Render and generate PDF
    html_string = render_to_string('leave/leave_report_pdf.html', {'leaves': leaves})
    pdf = HTML(string=html_string).write_pdf()

    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="leave_report.pdf"'
    return response


def leave_report_xml(request):
    form = LeaveReportFilterForm(request.GET or None)
    leaves = Leave.objects.all()

    # Apply filters if provided
    if form.is_valid():
        status = form.cleaned_data.get('status')
        employee = form.cleaned_data.get('employee')
        leave_type = form.cleaned_data.get('leave_type')

        if status:
            leaves = leaves.filter(status=status)
        if employee:
            leaves = leaves.filter(user__username__icontains=employee)
        if leave_type:
            leaves = leaves.filter(leavetype__icontains=leave_type)

    # Render XML
    response = render(request, 'leave/leave_report.xml', {'leaves': leaves}, content_type='application/xml')
    return response


# views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Count, Sum
from datetime import date
from .models import Leave

@login_required
def dashboard(request):
    user = request.user

    # Check if user is organizer or employee
    is_organisor = user.is_organisor  # Assuming you have this flag in your user model

    context = {}

    if is_organisor:
        # Organizer/Admin data
        total_employees = Leave.objects.values('user').distinct().count()
        total_pending = Leave.objects.filter(status='Pending').count()
        total_approved = Leave.objects.filter(status='Approved').count()
        total_rejected = Leave.objects.filter(status='Rejected').count()

        # Recent pending leaves (limit to 5)
        recent_pending_leaves = Leave.objects.filter(status='Pending').order_by('-applied_on')[:5]

        # Summary stats
        context.update({
            'is_organisor': True,
            'employee': user,
            'total_employees': total_employees,
            'total_pending': total_pending,
            'total_approved': total_approved,
            'total_rejected': total_rejected,
            'recent_pending_leaves': recent_pending_leaves,
        })

    else:
        # Employee data
        current_year = date.today().year
        start_of_year = date(current_year, 7, 1)
        end_of_year = date(current_year + 1, 6, 30)

        employee_leaves = Leave.objects.filter(user=user).order_by('-start_date')
        pending_leaves = employee_leaves.filter(status='Pending').count()
        approved_leaves = employee_leaves.filter(status='Approved').count()
        rejected_leaves = employee_leaves.filter(status='Rejected').count()

        # Leave balance and leave history
        leave_balance = Leave.objects.filter(user=user).last().leave_balance if employee_leaves.exists() else 0

        context.update({
            'is_organisor': False,
            'employee': user,
            'leave_balance': leave_balance,
            'pending_leaves': pending_leaves,
            'approved_leaves': approved_leaves,
            'rejected_leaves': rejected_leaves,
            'leave_history': employee_leaves[:5],  # Last 5 leaves
        })

    return render(request, 'leave/dashboard.html', context)




#CRUD operations for user and user profiles

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.urls import reverse
from .models import User, UserProfile
from .forms import UserEditForm, UserProfileForm

# List all employees
@login_required
def employee_list(request):
    if not request.user.is_organisor:
        messages.error(request, "Only organizers can manage employees.")
        return redirect("leave:dashboard")
    
    employees = User.objects.filter(is_employee=True)
    return render(request, "leave/employee_list.html", {"employees": employees})

# Edit employee
@login_required
def edit_employee(request, user_id):
    if not request.user.is_organisor:
        messages.error(request, "Only organizers can manage employees.")
        return redirect("leave:dashboard")
    
    user = get_object_or_404(User, id=user_id)
    profile, created = UserProfile.objects.get_or_create(user=user)

    if request.method == "POST":
        user_form = UserEditForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, instance=profile)

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Employee profile updated successfully.")
            return redirect("leave:employee_list")
    else:
        user_form = UserEditForm(instance=user)
        profile_form = UserProfileForm(instance=profile)

    context = {"user_form": user_form, "profile_form": profile_form, "user_obj": user}
    return render(request, "leave/edit_employee.html", context)

# Delete employee
@login_required
def delete_employee(request, user_id):
    if not request.user.is_organisor:
        messages.error(request, "Only organizers can manage employees.")
        return redirect("leave:dashboard")

    user = get_object_or_404(User, id=user_id)
    if request.method == "POST":
        user.delete()
        messages.success(request, "Employee deleted successfully.")
        return redirect("leave:employee_list")

    return render(request, "leave/confirm_delete_employee.html", {"user_obj": user})



from django.shortcuts import render, get_object_or_404
from .models import User

def view_employee_profile(request, id):
    employee = get_object_or_404(User, id=id)
    context = {
        'employee': employee,
    }
    return render(request, 'leave/employee_profile.html', context)




