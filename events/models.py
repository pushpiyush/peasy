import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    roll = models.CharField(max_length=20, unique=True)

    REQUIRED_FIELDS = ['email', 'name', 'roll']

    def __str__(self ):
        return self.name


class Club(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name='owned_clubs')
    organisers = models.ManyToManyField(User, related_name='organised_clubs', blank=True)
    members = models.ManyToManyField(User, related_name='clubs', blank=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self ):
        return self.name


class Event(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='events')
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='created_events')
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=100, choices=[('workshop', 'Workshop'), ('technical', 'Technical'), ('sports', 'Sports'), ('social', 'Social'), ('other', 'Other')])
    venue = models.CharField(max_length=120)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    registration_starts_at = models.DateTimeField(default=timezone.now)
    registration_deadline = models.DateTimeField()
    seat_limit = models.PositiveIntegerField()
    image_url = models.URLField(max_length=200, blank=True, null=True)
    is_cancelled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F('starts_at')),
                name='event_ends_after_start',
            ),
            models.CheckConstraint(
                condition=models.Q(registration_deadline__gt=models.F('registration_starts_at')),
                name='event_deadline_after_registration_start',
            ),
        ]

    @property
    def has_started(self):
        return timezone.now() >= self.starts_at

    @property
    def registration_open(self):
        return self.registration_starts_at <= timezone.now() <= self.registration_deadline

    @property
    def registration_upcoming(self ):
        return timezone.now() < self.registration_starts_at

    @property
    def waitlist_count(self ):
        return self.registrations.filter(status="waitlisted").count()

    @property
    def seat_left(self ):
        return self.seat_limit - self.registrations.filter(status='registered').count()




class Registration(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='registrations')
    status = models.CharField(max_length=20, choices=[('registered', 'Registered'), ('cancelled', 'Cancelled'), ('waitlisted', 'Waitlisted')], default='registered')
    ticket_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    queued_at = models.DateTimeField(blank=True, null=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['event', 'student'], name='unique_event_student'),
        ]   

    def __str__(self ):
        return f"{self.event.title} by {self.student.name} {self.status}"


class CheckIn(models.Model):
    registration = models.OneToOneField(Registration, on_delete=models.CASCADE, related_name='checkin')
    checked_in_at = models.DateTimeField(auto_now_add=True)
    checked_in_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='performed_checkins')

    def __str__(self ):
        return f"{self.registration.student.name} in {self.registration.event.title} by {self.checked_in_by} "