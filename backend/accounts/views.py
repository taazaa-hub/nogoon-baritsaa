from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import redirect, render

from .forms import CitizenRegisterForm, OrganizationRegisterForm
from .models import Citizen, Organization


def home(request):
    return render(request, "home.html", {
        "citizen_count": Citizen.objects.count(),
        "org_count": Organization.objects.count(),
    })


def _register(request, form_class, template, success_msg):
    if request.user.is_authenticated:
        return redirect("profile")
    form = form_class(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, success_msg)
        return redirect("profile")
    return render(request, template, {"form": form})


def register_citizen(request):
    return _register(request, CitizenRegisterForm, "accounts/register_citizen.html",
                     "Иргэнээр амжилттай бүртгүүллээ.")


def register_org(request):
    return _register(request, OrganizationRegisterForm, "accounts/register_org.html",
                     "Байгууллага амжилттай бүртгэгдлээ. Админ баталгаажуулсны дараа бүрэн эрх нээгдэнэ.")


@login_required
def profile(request):
    return render(request, "accounts/profile.html", {
        "citizen": getattr(request.user, "citizen", None),
        "org": getattr(request.user, "organization", None),
    })


def demo(request):
    """Live демог (docs/index.html) Django-оос шууд үзүүлнэ."""
    path = settings.REPO_DIR / "docs" / "index.html"
    if not path.exists():
        raise Http404("docs/index.html олдсонгүй")
    return HttpResponse(path.read_text(encoding="utf-8"))


def demo_pdf(request):
    """Демогийн жишээ гэрээний PDF."""
    path = settings.REPO_DIR / "docs" / "jishee_geree.pdf"
    if not path.exists():
        raise Http404("jishee_geree.pdf олдсонгүй")
    return FileResponse(open(path, "rb"), content_type="application/pdf", filename="jishee_geree.pdf")
