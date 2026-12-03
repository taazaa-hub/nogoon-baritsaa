from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

AIMAGS = [
    ("ub", "Улаанбаатар"), ("arkhangai", "Архангай"), ("bayan-ulgii", "Баян-Өлгий"),
    ("bayankhongor", "Баянхонгор"), ("bulgan", "Булган"), ("govi-altai", "Говь-Алтай"),
    ("govisumber", "Говьсүмбэр"), ("darkhan-uul", "Дархан-Уул"), ("dornogovi", "Дорноговь"),
    ("dornod", "Дорнод"), ("dundgovi", "Дундговь"), ("zavkhan", "Завхан"), ("orkhon", "Орхон"),
    ("uvurkhangai", "Өвөрхангай"), ("umnugovi", "Өмнөговь"), ("sukhbaatar", "Сүхбаатар"),
    ("selenge", "Сэлэнгэ"), ("tuv", "Төв"), ("uvs", "Увс"), ("khovd", "Ховд"),
    ("khuvsgul", "Хөвсгөл"), ("khentii", "Хэнтий"),
]

phone_validator = RegexValidator(r"^\+?\d{8,12}$", "Утасны дугаар 8–12 оронтой тоо байна.")
# Монгол регистрийн дугаар: 2 кирилл үсэг + 8 тоо (жишээ: УБ99112233)
citizen_reg_validator = RegexValidator(
    r"^[А-ЯЁӨҮ]{2}\d{8}$", "Регистрийн дугаар 2 кирилл том үсэг, 8 тоо байна (жишээ: УБ99112233)."
)
org_reg_validator = RegexValidator(r"^\d{7}$", "Байгууллагын регистр 7 оронтой тоо байна.")


class Citizen(models.Model):
    """Иргэн: орон нутгийн иргэдийн төлөөлөл. Нөхөн сэргээлтийг газар дээр нь шалгаж батална."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="citizen")
    last_name = models.CharField("Овог", max_length=60)
    first_name = models.CharField("Нэр", max_length=60)
    register_no = models.CharField("Регистрийн дугаар", max_length=10, unique=True, validators=[citizen_reg_validator])
    phone = models.CharField("Утас", max_length=13, validators=[phone_validator])
    aimag = models.CharField("Аймаг/хот", max_length=20, choices=AIMAGS)
    soum = models.CharField("Сум/дүүрэг", max_length=60)
    bag = models.CharField("Баг/хороо", max_length=60, blank=True)
    is_community_rep = models.BooleanField("Иргэдийн төлөөлөгчөөр ажиллах хүсэлтэй", default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Иргэн"
        verbose_name_plural = "Иргэд"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.last_name} {self.first_name} ({self.register_no})"


class Organization(models.Model):
    """Байгууллага: уурхайн компани, байцаагч, БОГ, банк, ТББ."""

    class Kind(models.TextChoices):
        MINING = "mining", "Уул уурхайн компани"
        INSPECTOR = "inspector", "Мэргэжлийн хяналт / байцаагч"
        AGENCY = "agency", "Байгаль орчны газар"
        BANK = "bank", "Банк, санхүүгийн байгууллага"
        NGO = "ngo", "Төрийн бус байгууллага"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organization")
    name = models.CharField("Байгууллагын нэр", max_length=200)
    kind = models.CharField("Төрөл", max_length=20, choices=Kind.choices)
    register_no = models.CharField("Улсын бүртгэлийн дугаар", max_length=7, unique=True, validators=[org_reg_validator])
    license_no = models.CharField(
        "Ашигт малтмалын лиценз (уурхай бол)", max_length=20, blank=True,
        validators=[RegexValidator(r"^MV-\d{6}$", "Лицензийн дугаар MV-017342 хэлбэртэй байна.")],
    )
    contact_person = models.CharField("Холбоо барих хүн", max_length=120)
    phone = models.CharField("Утас", max_length=13, validators=[phone_validator])
    aimag = models.CharField("Аймаг/хот", max_length=20, choices=AIMAGS)
    address = models.CharField("Хаяг", max_length=255, blank=True)
    is_verified = models.BooleanField("Баталгаажсан", default=False, help_text="Админ шалгаж баталгаажуулна.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Байгууллага"
        verbose_name_plural = "Байгууллагууд"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.get_kind_display()})"
