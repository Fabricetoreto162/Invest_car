from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from users.models import CustomUser

class AdminSignUpForm(UserCreationForm):
    phone = forms.CharField(max_length=20, label="Phone Number")
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirm Password", widget=forms.PasswordInput)

    class Meta:
        model = CustomUser
        fields = ("phone", "password1", "password2")

class AdminLoginForm(AuthenticationForm):
    username = forms.CharField(label="Phone Number")  # username_field = phone
    password = forms.CharField(label="Password", widget=forms.PasswordInput)
