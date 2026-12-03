from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from accounts import views

admin.site.site_header = "Ногоон барьцаа — удирдлага"
admin.site.site_title = "Ногоон барьцаа"

urlpatterns = [
    path("", views.home, name="home"),
    path("demo/", views.demo, name="demo"),
    path("demo/jishee_geree.pdf", views.demo_pdf, name="demo_pdf"),
    path("register/citizen/", views.register_citizen, name="register_citizen"),
    path("register/organization/", views.register_org, name="register_org"),
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("admin/", admin.site.urls),
]
