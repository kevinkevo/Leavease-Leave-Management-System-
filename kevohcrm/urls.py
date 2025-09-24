
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.views import (LoginView, LogoutView,
PasswordResetView,PasswordResetDoneView,
PasswordResetConfirmView,PasswordResetCompleteView,)
from django.urls import path, include
from leave.views import  LeavePageView, LandPageView, CustomPasswordResetView


urlpatterns = [
    path('admin/', admin.site.urls),
    path('land-page',LandPageView.as_view(), name='land-page'),
    path('leaves',LeavePageView.as_view(), name='leaves'),
    path('leave/', include('leave.urls', namespace="leave")),
    path('reset-password/', CustomPasswordResetView.as_view(), name= "reset-password"),
    path('password-reset-done/', PasswordResetDoneView.as_view(), name= "password_reset_done"),  
    path('password-reset-confirm/<uidb64>/<token>/', PasswordResetConfirmView.as_view(), name= "password_reset_confirm"),
    path('password-reset-complete/', PasswordResetCompleteView.as_view(), name= "password_reset_complete"),
    path('', LoginView.as_view(), name= "login"),
    path('logout/', LogoutView.as_view(), name= "logout"),
    
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root = settings.STATIC_ROOT)
