from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser


class EmployeeCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'email', 'role',
                  'department', 'phone', 'profile_picture', 'date_joined_company']
        widgets = {
            'date_joined_company': forms.DateInput(attrs={'type': 'date'}),
        }


class EmployeeEditForm(UserChangeForm):
    password = None  # hide password field

    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'email', 'role',
                  'department', 'phone', 'profile_picture', 'date_joined_company', 'is_active']
        widgets = {
            'date_joined_company': forms.DateInput(attrs={'type': 'date'}),
        }


class ProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'email', 'department', 'phone', 'profile_picture']


class EmployeeRegistrationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'first_name', 'last_name', 'email', 'department', 'phone']
