from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import PasswordResetForm
from django.conf import settings
from urllib.parse import urlsplit
from .models import ProductReview


class CustomerSignupForm(forms.Form):
    first_name = forms.CharField(max_length=30, label="First name")
    last_name = forms.CharField(max_length=30, label="Last name", required=False)
    email = forms.EmailField(max_length=150)
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput, min_length=8)
    password2 = forms.CharField(label="Confirm password", widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        user_model = get_user_model()
        if user_model.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists. Please sign in.")
        if user_model.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Please use a different email address.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("password1") and cleaned_data.get("password2") and cleaned_data["password1"] != cleaned_data["password2"]:
            self.add_error("password2", "Passwords do not match.")
        return cleaned_data

    def save(self):
        user_model = get_user_model()
        return user_model.objects.create_user(
            username=self.cleaned_data["email"],
            email=self.cleaned_data["email"],
            first_name=self.cleaned_data["first_name"],
            last_name=self.cleaned_data["last_name"],
            password=self.cleaned_data["password1"],
        )


class CustomerLoginForm(forms.Form):
    email = forms.EmailField(label="Email address")
    password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.user_cache = None

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email", "").lower()
        password = cleaned_data.get("password")
        if email and password:
            user_model = get_user_model()
            user = user_model.objects.filter(email__iexact=email).first()
            self.user_cache = authenticate(self.request, username=user.username if user else email, password=password)
            if self.user_cache is None:
                raise forms.ValidationError("Email or password is incorrect.")
        return cleaned_data

    def get_user(self):
        return self.user_cache


class DashboardLoginForm(CustomerLoginForm):
    """Email login that admits only staff to the private operations area."""

    def clean(self):
        cleaned_data = super().clean()
        if self.user_cache and (not self.user_cache.is_active or not self.user_cache.is_staff):
            self.user_cache = None
            raise forms.ValidationError("This account is not authorised to access the operations dashboard.")
        return cleaned_data


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if not data:
            raise forms.ValidationError("Choose at least one Flipkart XLSX report.")
        files = data if isinstance(data, (list, tuple)) else [data]
        return [single_file_clean(item, initial) for item in files]


class FlipkartReportUploadForm(forms.Form):
    reports = MultipleFileField(
        label="Flipkart XLSX reports",
        widget=MultipleFileInput(attrs={"accept": ".xlsx", "multiple": True}),
        help_text="Upload Orders, Returns, and/or Settlement reports. Up to 10 files at a time.",
    )

    def clean_reports(self):
        reports = self.cleaned_data["reports"]
        if len(reports) > 10:
            raise forms.ValidationError("Upload no more than 10 reports at once.")
        return reports


class CheckoutAddressForm(forms.Form):
    full_name = forms.CharField(max_length=120, label="Full name")
    phone = forms.RegexField(regex=r"^[6-9][0-9]{9}$", label="Mobile number", error_messages={"invalid": "Enter a valid 10-digit Indian mobile number."})
    line1 = forms.CharField(max_length=180, label="Address line 1")
    line2 = forms.CharField(max_length=180, label="Address line 2", required=False)
    city = forms.CharField(max_length=80)
    state = forms.CharField(max_length=80)
    pincode = forms.RegexField(regex=r"^[1-9][0-9]{5}$", label="Pincode", error_messages={"invalid": "Enter a valid 6-digit pincode."})


class ContactSupportForm(forms.Form):
    """A small public support form with a server-selected recipient."""

    name = forms.CharField(max_length=120, label="Your name")
    email = forms.EmailField(max_length=150, label="Email address")
    order_number = forms.CharField(max_length=32, required=False, label="Order reference (optional)")
    message = forms.CharField(
        min_length=10,
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 6, "placeholder": "Tell us how we can help."}),
    )


class CustomerPasswordResetForm(PasswordResetForm):
    def save(self, **kwargs):
        site = urlsplit(settings.PUBLIC_SITE_URL)
        kwargs["domain_override"] = site.netloc
        kwargs["use_https"] = site.scheme == "https"
        return super().save(**kwargs)


class ProductReviewForm(forms.ModelForm):
    RATING_CHOICES = [(5, "5 stars"), (4, "4 stars"), (3, "3 stars"), (2, "2 stars"), (1, "1 star")]

    rating = forms.TypedChoiceField(
        choices=RATING_CHOICES,
        coerce=int,
        widget=forms.RadioSelect,
        label="Your rating",
    )

    class Meta:
        model = ProductReview
        fields = ("rating", "title", "body")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Review title (optional)", "maxlength": 120}),
            "body": forms.Textarea(attrs={"rows": 4, "placeholder": "Share your experience with this product.", "maxlength": 2000}),
        }
