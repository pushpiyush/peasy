from django.contrib import admin
from .models import User, Club, Event, Registration, CheckIn

class UserDetail(admin.ModelAdmin):
    list_display = ("id", "name", "username" )

class ClubDetail(admin.ModelAdmin ):
    list_display = ["id", "name", "description", "owner", "is_verified"]

class EventDetail(admin.ModelAdmin ):
    list_display = ("title", "club", "starts_at", "is_cancelled", "category", "venue", "seat_limit")

class RegistrationDetail(admin.ModelAdmin ):
    list_display = ("event", "student", "status", "created_at", "queued_at", "cancelled_at")

class CheckInDetail(admin.ModelAdmin ):
    list_display =  ("registration", "checked_in_at", "checked_in_by")

# Register your models here.
admin.site.register(User, UserDetail)
admin.site.register(Club, ClubDetail)
admin.site.register(Event, EventDetail)
admin.site.register(Registration, RegistrationDetail)
admin.site.register(CheckIn, CheckInDetail)