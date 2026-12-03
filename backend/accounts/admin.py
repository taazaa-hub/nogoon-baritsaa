from django.contrib import admin

from .models import Citizen, Organization


@admin.register(Citizen)
class CitizenAdmin(admin.ModelAdmin):
    list_display = ("last_name", "first_name", "register_no", "aimag", "soum", "is_community_rep", "created_at")
    list_filter = ("aimag", "is_community_rep")
    search_fields = ("last_name", "first_name", "register_no", "phone")


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "register_no", "license_no", "aimag", "is_verified", "created_at")
    list_filter = ("kind", "aimag", "is_verified")
    search_fields = ("name", "register_no", "license_no", "contact_person")
    actions = ["verify"]

    @admin.action(description="Сонгосон байгууллагуудыг баталгаажуулах")
    def verify(self, request, queryset):
        queryset.update(is_verified=True)
