from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Citizen, Organization

PW = "Nogoon-Baritsaa-2026"


class RegistrationTests(TestCase):
    def citizen_data(self, **kw):
        d = dict(username="bat", email="bat@example.mn", password1=PW, password2=PW,
                 last_name="Дорж", first_name="Бат", register_no="УБ99112233", phone="99112233",
                 aimag="umnugovi", soum="Ханбогд", bag="2-р баг", is_community_rep="on")
        d.update(kw)
        return d

    def org_data(self, **kw):
        d = dict(username="gobi", email="info@gobi.mn", password1=PW, password2=PW,
                 name="Говь Майнинг ХХК", kind="mining", register_no="1234567", license_no="MV-017342",
                 contact_person="Болд", phone="88112233", aimag="umnugovi", address="Ханбогд")
        d.update(kw)
        return d

    def test_home_and_demo_pages(self):
        self.assertContains(self.client.get(reverse("home")), "Иргэнээр бүртгүүлэх")
        self.assertEqual(self.client.get(reverse("demo")).status_code, 200)

    def test_citizen_register_saves_to_db_and_logs_in(self):
        r = self.client.post(reverse("register_citizen"), self.citizen_data())
        self.assertRedirects(r, reverse("profile"))
        c = Citizen.objects.get()
        self.assertEqual(c.user.username, "bat")
        self.assertTrue(c.is_community_rep)
        self.assertContains(self.client.get(reverse("profile")), "УБ99112233")

    def test_citizen_duplicate_register_no_rejected(self):
        self.client.post(reverse("register_citizen"), self.citizen_data())
        self.client.logout()
        r = self.client.post(reverse("register_citizen"), self.citizen_data(username="bat2", email="b2@example.mn"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Энэ регистрийн дугаараар")
        self.assertEqual(Citizen.objects.count(), 1)

    def test_citizen_invalid_register_no(self):
        r = self.client.post(reverse("register_citizen"), self.citizen_data(register_no="12345"))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_org_register(self):
        r = self.client.post(reverse("register_org"), self.org_data())
        self.assertRedirects(r, reverse("profile"))
        o = Organization.objects.get()
        self.assertFalse(o.is_verified)
        self.assertEqual(o.license_no, "MV-017342")

    def test_mining_org_requires_license(self):
        r = self.client.post(reverse("register_org"), self.org_data(license_no=""))
        self.assertContains(r, "лицензийн дугаараа")
        self.assertFalse(Organization.objects.exists())

    def test_non_mining_org_without_license(self):
        r = self.client.post(reverse("register_org"), self.org_data(kind="ngo", license_no=""))
        self.assertRedirects(r, reverse("profile"))

    def test_login_logout(self):
        self.client.post(reverse("register_citizen"), self.citizen_data())
        self.client.post(reverse("logout"))
        r = self.client.post(reverse("login"), {"username": "bat", "password": PW})
        self.assertRedirects(r, reverse("profile"))
