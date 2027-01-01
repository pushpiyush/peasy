from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .views import promote_waitlist
from .models import User, Club, Event, Registration, CheckIn

class UserDetail(UserAdmin):
    list_display = ("id", "name", "username")
    fieldsets = UserAdmin.fieldsets + (("Student", {"fields": ("name", "roll")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Student", {"fields": ("name", "email", "roll")}),)
    
    def delete_model(self, request, obj):
        events = list(Event.objects.filter(registrations__student=obj))
        super().delete_model(request, obj)
        for event in events:
            promote_waitlist(event)

    def delete_queryset(self, request, queryset):
        events = list(Event.objects.filter(registrations__student__in=queryset).distinct())
        super().delete_queryset(request, queryset)
        for event in events:
            promote_waitlist(event)


class ClubDetail(admin.ModelAdmin ):
    list_display = ["id", "name", "description", "owner", "is_verified"]

class EventDetail(admin.ModelAdmin ):
    list_display = ("title", "club", "starts_at", "is_cancelled", "category", "venue", "seat_limit")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        promote_waitlist(obj)

class RegistrationDetail(admin.ModelAdmin ):
    list_display = ("event", "student", "status", "created_at", "queued_at", "cancelled_at")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        promote_waitlist(obj.event)

    def delete_model(self, request, obj):
        event = obj.event
        super().delete_model(request, obj)
        promote_waitlist(event)

    def delete_queryset(self, request, queryset):
        events = list(Event.objects.filter(registrations__in=queryset).distinct())
        super().delete_queryset(request, queryset)
        for event in events:
            promote_waitlist(event)

class CheckInDetail(admin.ModelAdmin ):
    list_display =  ("registration", "checked_in_at", "checked_in_by")

# Register your models here.
admin.site.register(User, UserDetail)
admin.site.register(Club, ClubDetail)
admin.site.register(Event, EventDetail)
admin.site.register(Registration, RegistrationDetail)
admin.site.register(CheckIn, CheckInDetail)