from datetime import timedelta
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import User, Club, Event, Registration

class WaitlistTests(TestCase):
    def test_more_seats_promotes_waitlist(self):
        now = timezone.now()
        owner = User.objects.create_user('owner', 'o@x.com', 'pw', name='O', roll='1')
        student = User.objects.create_user('student', 's@x.com', 'pw', name='S', roll='2')
        club = Club.objects.create(name='C', description='d', owner=owner)
        event = Event.objects.create(
            club=club, created_by=owner, title='T', description='d',
            category='other', venue='v', seat_limit=0,
            starts_at=now + timedelta(days=2), ends_at=now + timedelta(days=3),
            registration_deadline=now + timedelta(days=1))
        reg = Registration.objects.create(
            event=event, student=student, status='waitlisted', queued_at=now)

        data = {'title': 'T', 'description': 'd', 'venue': 'v', 'seat_limit': 1}
        for f in ['starts_at', 'ends_at', 'registration_starts_at', 'registration_deadline']:
            data[f] = timezone.localtime(getattr(event, f)).strftime('%Y-%m-%dT%H:%M')
        self.client.force_login(owner)
        self.client.post(reverse('edit_event', args=[event.id]), data)

        reg.refresh_from_db()
        self.assertEqual(reg.status, 'registered')