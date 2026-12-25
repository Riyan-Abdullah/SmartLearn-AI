"""
Forms and server-side validation for SmartLearn AI authentication and profiles.
"""

import os
import re
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

User = get_user_model()

# Reusable Tailwind CSS v4 input styles aligned with SmartLearn AI tokens
TEXT_INPUT_CLASSES = (
    "block w-full rounded-lg border border-border-strong bg-white px-3.5 py-2.5 "
    "text-sm text-ink-primary placeholder:text-ink-muted shadow-2xs transition-colors "
    "focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20"
)

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_PROFILE_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{6,20}$")


class RegistrationForm(UserCreationForm):
    """
    Registration form for new Student and Teacher accounts.

    - Enforces required first/last name, unique email, unique username,
      and Django password validators.
    - Explicitly restricts roles to STUDENT or TEACHER only.
    - Never grants staff/superuser privileges or auto-approves teachers.
    """

    first_name = forms.CharField(
        label="First Name",
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "Enter your first name",
                "autocomplete": "given-name",
            }
        ),
    )
    last_name = forms.CharField(
        label="Last Name",
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "Enter your last name",
                "autocomplete": "family-name",
            }
        ),
    )
    username = forms.CharField(
        label="Username",
        max_length=150,
        required=True,
        help_text="Letters, digits, and @/./+/-/_ only.",
        widget=forms.TextInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "Choose a unique username",
                "autocomplete": "username",
            }
        ),
    )
    email = forms.EmailField(
        label="Email Address",
        required=True,
        widget=forms.EmailInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "you@university.edu",
                "autocomplete": "email",
            }
        ),
    )
    role = forms.ChoiceField(
        label="Account Type",
        choices=User.Role.choices,
        required=True,
        initial=User.Role.STUDENT,
        widget=forms.RadioSelect(),
    )
    password1 = forms.CharField(
        label="Password",
        required=True,
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": f"{TEXT_INPUT_CLASSES} pr-11",
                "placeholder": "Create a strong password",
                "autocomplete": "new-password",
            }
        ),
    )
    password2 = forms.CharField(
        label="Confirm Password",
        required=True,
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": f"{TEXT_INPUT_CLASSES} pr-11",
                "placeholder": "Re-enter your password",
                "autocomplete": "new-password",
            }
        ),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "last_name", "username", "email", "role")

    def clean_first_name(self):
        value = self.cleaned_data.get("first_name", "").strip()
        if not value:
            raise ValidationError("First name is required.")
        return value

    def clean_last_name(self):
        value = self.cleaned_data.get("last_name", "").strip()
        if not value:
            raise ValidationError("Last name is required.")
        return value

    def clean_username(self):
        username = self.cleaned_data.get("username", "").strip()
        if not username:
            raise ValidationError("Username is required.")
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("This username is already taken. Please choose another.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if not email:
            raise ValidationError("Email address is required.")
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email address already exists.")
        return email

    def clean_role(self):
        role = self.cleaned_data.get("role", "").strip().upper()
        valid_roles = {User.Role.STUDENT, User.Role.TEACHER}
        if role not in valid_roles:
            raise ValidationError("Please select a valid account type (Student or Teacher).")
        return role

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.username = self.cleaned_data["username"]
        user.email = self.cleaned_data["email"]
        user.role = self.cleaned_data["role"]

        # Security hardening: public registration never creates staff or superusers
        user.is_staff = False
        user.is_superuser = False
        user.is_active = True

        if user.role == User.Role.STUDENT:
            user.teacher_approval_status = User.ApprovalStatus.NOT_APPLICABLE
        else:
            # Teachers must be approved by a Django administrator
            user.teacher_approval_status = User.ApprovalStatus.PENDING

        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    """Login form accepting either username or email address with Remember Me option."""

    identifier = forms.CharField(
        label="Username or Email",
        max_length=254,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "Enter your username or email",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        required=True,
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": f"{TEXT_INPUT_CLASSES} pr-11",
                "placeholder": "Enter your password",
                "autocomplete": "current-password",
            }
        ),
    )
    remember_me = forms.BooleanField(
        label="Keep me signed in on this device",
        required=False,
        widget=forms.CheckboxInput(
            attrs={
                "class": (
                    "h-4 w-4 rounded border-border-strong text-brand-600 "
                    "focus:ring-2 focus:ring-brand-600/30"
                ),
            }
        ),
    )

    def clean_identifier(self):
        return self.cleaned_data.get("identifier", "").strip()


class ProfileUpdateForm(forms.ModelForm):
    """
    Safe profile editing form.

    Deliberately excludes email, role, approval status, and privilege flags
    so ordinary users cannot tamper with protected fields via POST requests.
    """

    first_name = forms.CharField(
        label="First Name",
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "First name",
                "autocomplete": "given-name",
            }
        ),
    )
    last_name = forms.CharField(
        label="Last Name",
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "Last name",
                "autocomplete": "family-name",
            }
        ),
    )
    username = forms.CharField(
        label="Username",
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "Username",
                "autocomplete": "username",
            }
        ),
    )
    phone_number = forms.CharField(
        label="Phone Number",
        max_length=20,
        required=False,
        help_text="Optional. Example: +92 300 1234567",
        widget=forms.TextInput(
            attrs={
                "class": TEXT_INPUT_CLASSES,
                "placeholder": "Optional phone number",
                "autocomplete": "tel",
            }
        ),
    )
    profile_image = forms.ImageField(
        label="Profile Photo",
        required=False,
        help_text="JPG, PNG, or WebP format. Maximum file size: 2 MB.",
        widget=forms.ClearableFileInput(
            attrs={
                "accept": ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp",
                "class": (
                    "block w-full text-sm text-ink-secondary "
                    "file:mr-4 file:rounded-lg file:border-0 file:bg-navy-800 "
                    "file:px-4 file:py-2 file:text-xs file:font-semibold file:text-white "
                    "hover:file:bg-navy-900 file:cursor-pointer"
                ),
            }
        ),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "username", "phone_number", "profile_image")

    def clean_first_name(self):
        value = self.cleaned_data.get("first_name", "").strip()
        if not value:
            raise ValidationError("First name cannot be blank.")
        return value

    def clean_last_name(self):
        value = self.cleaned_data.get("last_name", "").strip()
        if not value:
            raise ValidationError("Last name cannot be blank.")
        return value

    def clean_username(self):
        username = self.cleaned_data.get("username", "").strip()
        if not username:
            raise ValidationError("Username cannot be blank.")
        qs = User.objects.filter(username__iexact=username).exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("This username is already taken by another account.")
        return username

    def clean_phone_number(self):
        phone = self.cleaned_data.get("phone_number", "").strip()
        if phone and not PHONE_REGEX.match(phone):
            raise ValidationError(
                "Please enter a valid phone number (6–20 characters: digits, spaces, +, -, or parentheses)."
            )
        return phone

    def clean_profile_image(self):
        uploaded = self.cleaned_data.get("profile_image")
        # False occurs when user checks the "clear" checkbox; None when unchanged
        if not uploaded or uploaded is False:
            return uploaded

        # Only validate newly uploaded files (existing stored FieldFile skips re-validation)
        if hasattr(uploaded, "content_type"):
            if uploaded.size > MAX_PROFILE_IMAGE_SIZE:
                raise ValidationError("Profile image must be 2 MB or smaller.")

            _, ext = os.path.splitext(uploaded.name or "")
            if ext.lower() not in ALLOWED_IMAGE_EXTENSIONS:
                raise ValidationError("Only JPG, JPEG, PNG, and WebP images are allowed.")

            try:
                uploaded.seek(0)
                with Image.open(uploaded) as img:
                    img.verify()
                    image_format = img.format
                uploaded.seek(0)
            except (UnidentifiedImageError, OSError, ValueError):
                raise ValidationError("The uploaded file is not a valid image.")

            if image_format not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError("Unsupported image format. Please upload JPG, PNG, or WebP.")

        return uploaded
