from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import transaction

from .models import Citizen, Organization


def _add_profile_fields(form, model, names):
    """Загварын талбаруудыг маягтад нэмж, загварын regex шалгалтыг маягт дээр ч ажиллуулна."""
    for name, field in forms.models.fields_for_model(model, fields=names).items():
        extra = [v for v in model._meta.get_field(name).validators if isinstance(v, RegexValidator)]
        field.validators = list(field.validators) + extra
        form.fields[name] = field


class _AccountForm(UserCreationForm):
    """Нэвтрэх нэр + имэйл + нууц үг (2 удаа)."""

    email = forms.EmailField(label="Имэйл")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")
        labels = {"username": "Нэвтрэх нэр"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].help_text = "Хамгийн багадаа 8 тэмдэгт, зөвхөн тооноос бүрдэхгүй, хэт энгийн биш байна."
        self.fields["password2"].help_text = ""

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Энэ имэйлээр бүртгэл аль хэдийн байна.")
        return email


class CitizenRegisterForm(_AccountForm):
    profile_fields = ["last_name", "first_name", "register_no", "phone", "aimag", "soum", "bag", "is_community_rep"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_profile_fields(self, Citizen, self.profile_fields)

    def clean_register_no(self):
        value = self.cleaned_data["register_no"].upper()
        if Citizen.objects.filter(register_no=value).exists():
            raise ValidationError("Энэ регистрийн дугаараар бүртгүүлсэн иргэн байна.")
        return value

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=True)
        data = {k: self.cleaned_data[k] for k in self.profile_fields}
        citizen = Citizen(user=user, **data)
        citizen.full_clean()
        citizen.save()
        return user


class OrganizationRegisterForm(_AccountForm):
    profile_fields = ["name", "kind", "register_no", "license_no", "contact_person", "phone", "aimag", "address"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_profile_fields(self, Organization, self.profile_fields)

    def clean_register_no(self):
        value = self.cleaned_data["register_no"]
        if Organization.objects.filter(register_no=value).exists():
            raise ValidationError("Энэ регистрээр бүртгүүлсэн байгууллага байна.")
        return value

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("kind") == Organization.Kind.MINING and not cleaned.get("license_no"):
            self.add_error("license_no", "Уул уурхайн компани лицензийн дугаараа оруулна.")
        return cleaned

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=True)
        data = {k: self.cleaned_data[k] for k in self.profile_fields}
        org = Organization(user=user, **data)
        org.full_clean()
        org.save()
        return user
