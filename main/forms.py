from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
import re
from django.contrib.auth.password_validation import validate_password


class StudentRegistrationForm(forms.Form):
    first_name = forms.CharField(
        max_length=100,
        label="First Name"
    )

    last_name = forms.CharField(
        max_length=100,
        label="Last Name"
    )

    username = forms.CharField(
        max_length=150,
        label="Username"
    )

    email = forms.EmailField(
        label="Email"
    )

    phone = forms.CharField(
        max_length=15,
        label="Phone Number"
    )

    password = forms.CharField(
        widget=forms.PasswordInput,
        label="Password"
    )

    confirm_password = forms.CharField(
        widget=forms.PasswordInput,
        label="Confirm Password"
    )

    def clean_username(self):
        username = self.cleaned_data['username']

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError(
                "This username is already taken."
            )

        return username

    def clean_email(self):
        email = self.cleaned_data['email']

        if User.objects.filter(email=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists."
            )

        return email

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()

        if not re.fullmatch(r'9[78][0-9]{8}', phone):
            raise forms.ValidationError(
                "Enter a valid 10-digit Nepali mobile number starting with 97 or 98."
            )

        return phone

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password:
            try:
                validate_password(password)
            except forms.ValidationError as error:
                self.add_error('password', error)

        if password and confirm_password:
            if password != confirm_password:
                self.add_error(
                    'confirm_password',
                    "Passwords do not match."
                )

        return cleaned_data




class StudentLoginForm(AuthenticationForm):

    username = forms.CharField(
        label="Username",
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your username',
            'autofocus': True
        })
    )

    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter your password'
        })
    )