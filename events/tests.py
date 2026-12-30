import unittest
import uuid
from datetime import timedelta

from django.contrib.admin.sites import site
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ClubForm, EventEditForm, EventForm, SignUpForm
from .models import CheckIn, Club, Event, Registration, User
from .views import promote_waitlist

DATE_FIELDS = ['starts_at', 'ends_at', 'registration_starts_at', 'registration_deadline']


def fmt(value):
    return timezone.localtime(value).strftime('%Y-%m-%dT%H:%M')


class Base(TestCase):
    def setUp(self):
        self.owner = self.make_user('owner')
        self.organiser = self.make_user('organiser')
        self.student = self.make_user('student')
        self.other = self.make_user('other')
        self.club = Club.objects.create(name='Club', owner=self.owner)
        self.club.organisers.add(self.organiser)
        self.event = self.make_event()

    def make_user(self, username):
        return User.objects.create_user(
            username, f'{username}@x.com', 'pw', name=username.title(), roll=username)

    def make_event(self, **kwargs):
        now = timezone.now()
        data = dict(
            club=self.club, created_by=self.owner, title='Event', description='Desc',
            category='other', venue='Hall', seat_limit=1,
            registration_starts_at=now - timedelta(days=1),
            registration_deadline=now + timedelta(hours=1),
            starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=4))
        data.update(kwargs)
        return Event.objects.create(**data)

    def register(self, user, status='registered', event=None, **kwargs):
        if status == 'waitlisted':
            kwargs.setdefault('queued_at', timezone.now())
        return Registration.objects.create(
            event=event or self.event, student=user, status=status, **kwargs)

    def event_data(self, **kwargs):
        data = {f: fmt(getattr(self.event, f)) for f in DATE_FIELDS}
        data.update(club=self.club.id, title='New', description='Desc',
                    category='other', venue='Hall', seat_limit=5)
        data.update(kwargs)
        return data


class ModelTests(Base):
    def test_registration_window_properties(self):
        now = timezone.now()
        self.assertTrue(self.event.registration_open)
        self.assertFalse(self.event.registration_upcoming)
        self.assertFalse(self.event.has_started)
        self.event.registration_starts_at = now + timedelta(minutes=5)
        self.assertTrue(self.event.registration_upcoming)
        self.assertFalse(self.event.registration_open)
        self.event.starts_at = now - timedelta(minutes=1)
        self.assertTrue(self.event.has_started)

    def test_end_must_follow_start(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_event(ends_at=timezone.now())

    def test_deadline_must_follow_registration_start(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_event(registration_deadline=timezone.now() - timedelta(days=2))

    def test_one_registration_per_student(self):
        self.register(self.student)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.register(self.student)


class WaitlistTests(Base):
    def test_promotes_in_queue_order_up_to_free_seats(self):
        now = timezone.now()
        late = self.register(self.student, 'waitlisted', queued_at=now)
        early = self.register(self.other, 'waitlisted', queued_at=now - timedelta(hours=1))
        promote_waitlist(self.event)
        late.refresh_from_db()
        early.refresh_from_db()
        self.assertEqual((early.status, late.status), ('registered', 'waitlisted'))
        self.assertIsNone(early.queued_at)

    def test_cancelled_event_promotes_nobody(self):
        reg = self.register(self.student, 'waitlisted')
        self.event.is_cancelled = True
        promote_waitlist(self.event)
        reg.refresh_from_db()
        self.assertEqual(reg.status, 'waitlisted')

    def test_more_seats_promotes_waitlist(self):
        self.register(self.other)
        reg = self.register(self.student, 'waitlisted')
        self.client.force_login(self.owner)
        self.client.post(reverse('edit_event', args=[self.event.id]),
                         self.event_data(seat_limit=2))
        reg.refresh_from_db()
        self.assertEqual(reg.status, 'registered')


class FormTests(Base):
    def test_signup_rejects_duplicate_email_in_any_case(self):
        form = SignUpForm(data={
            'username': 'new', 'name': 'New', 'roll': 'new', 'email': 'OWNER@X.COM',
            'password1': 'Str0ng-pass-123', 'password2': 'Str0ng-pass-123'})
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_event_form_lists_only_managed_clubs(self):
        Club.objects.create(name='Foreign', owner=self.other)
        for user in (self.owner, self.organiser):
            self.assertEqual(list(EventForm(user=user).fields['club'].queryset), [self.club])

    def test_seat_limit_cannot_drop_below_registered(self):
        self.register(self.student)
        form = EventEditForm(self.event_data(seat_limit=0), instance=self.event)
        self.assertFalse(form.is_valid())
        self.assertIn('seat_limit', form.errors)

    def test_club_name_is_required(self):
        self.assertFalse(ClubForm(data={}).is_valid())


class PageTests(Base):
    def test_public_pages(self):
        for url in [reverse('index'), reverse('clubs'), reverse('signup'), reverse('login'),
                    reverse('club_detail', args=[self.club.id]),
                    reverse('event_detail', args=[self.event.id])]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_placeholder_pages(self):
        self.assertContains(self.client.get(reverse('dashboard')), 'dashboard')
        self.assertContains(self.client.get(reverse('ticket_detail', args=['abc'])), 'abc')

    def test_missing_objects_return_404(self):
        for name in ['event_detail', 'club_detail']:
            self.assertEqual(self.client.get(reverse(name, args=[999])).status_code, 404)

    def test_index_hides_ended_events_and_paginates(self):
        now = timezone.now()
        old = self.make_event(starts_at=now - timedelta(days=2), ends_at=now - timedelta(days=1))
        for _ in range(10):
            self.make_event()
        page = self.client.get(reverse('index')).context['page_obj']
        self.assertEqual(page.paginator.count, 11)
        self.assertEqual(len(page), 10)
        self.assertNotIn(old, page.paginator.object_list)

    def test_event_detail_context(self):
        reg = self.register(self.student)
        self.register(self.other, 'waitlisted')
        self.client.force_login(self.student)
        context = self.client.get(reverse('event_detail', args=[self.event.id])).context
        self.assertEqual(context['status'], 'registered')
        self.assertEqual(context['ticket_code'], reg.ticket_code)
        self.assertEqual((context['seat_left'], context['waitlist']), (0, 1))

    def test_login_required(self):
        for url in [reverse('create_event'), reverse('create_club'), reverse('tickets_list'),
                    reverse('edit_event', args=[self.event.id]),
                    reverse('scanner', args=[self.event.id]),
                    reverse('manage_club', args=[self.club.id])]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse('login'), response.url)

    def test_tickets_list_groups_own_registrations(self):
        mine = self.register(self.student)
        waiting = self.register(self.student, 'waitlisted', event=self.make_event())
        gone = self.register(self.student, 'cancelled', event=self.make_event())
        self.register(self.other)
        self.client.force_login(self.student)
        context = self.client.get(reverse('tickets_list')).context
        self.assertEqual(list(context['register']), [mine])
        self.assertEqual(list(context['waitlist']), [waiting])
        self.assertEqual(list(context['cancel']), [gone])

    def test_signup_creates_and_logs_in(self):
        response = self.client.post(reverse('signup'), {
            'username': 'new', 'name': 'New', 'roll': 'new', 'email': 'new@x.com',
            'password1': 'Str0ng-pass-123', 'password2': 'Str0ng-pass-123'})
        self.assertRedirects(response, reverse('index'))
        user = User.objects.get(username='new')
        self.assertEqual(int(self.client.session['_auth_user_id']), user.id)


class EventManagementTests(Base):
    def test_managers_can_create(self):
        for user in (self.owner, self.organiser):
            self.client.force_login(user)
            response = self.client.post(reverse('create_event'), self.event_data(title=user.username))
            event = Event.objects.get(title=user.username)
            self.assertEqual(event.created_by, user)
            self.assertRedirects(response, reverse('event_detail', args=[event.id]))

    def test_outsider_cannot_create_for_club(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse('create_event'), self.event_data())
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Event.objects.filter(title='New').exists())

    def test_edit_permissions(self):
        url = reverse('edit_event', args=[self.event.id])
        for user, code in [(self.owner, 200), (self.organiser, 200), (self.other, 403)]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(url).status_code, code)

    def test_outsider_cannot_edit(self):
        self.client.force_login(self.other)
        self.client.post(reverse('edit_event', args=[self.event.id]), self.event_data())
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, 'Event')

    def test_invalid_edit_is_not_saved(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse('edit_event', args=[self.event.id]),
                                    self.event_data(ends_at=fmt(timezone.now() - timedelta(days=5))))
        self.assertEqual(response.status_code, 200)
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, 'Event')


class ClubTests(Base):
    def test_create_sets_owner_and_members(self):
        self.client.force_login(self.other)
        self.client.post(reverse('create_club'), {'name': 'Chess', 'members': [self.student.id]})
        club = Club.objects.get(name='Chess')
        self.assertEqual(club.owner, self.other)
        self.assertEqual(list(club.members.all()), [self.student])
        self.assertFalse(club.is_verified)

    def test_only_owner_can_manage(self):
        self.client.force_login(self.organiser)
        url = reverse('manage_club', args=[self.club.id])
        self.assertEqual(self.client.post(url, {'name': 'Hijack'}).status_code, 403)

    def test_rename_removes_verification(self):
        self.club.is_verified = True
        self.club.save()
        self.client.force_login(self.owner)
        url = reverse('manage_club', args=[self.club.id])
        self.client.post(url, {'name': 'Club', 'description': 'changed'})
        self.club.refresh_from_db()
        self.assertTrue(self.club.is_verified)
        self.client.post(url, {'name': 'Renamed'})
        self.club.refresh_from_db()
        self.assertFalse(self.club.is_verified)


class RegisterApiTests(Base):
    def call(self, task, user=None, event_id=None):
        self.client.force_login(user or self.student)
        return self.client.post(reverse('register_event'), {
            'task': task, 'event_id': self.event.id if event_id is None else event_id})

    def test_bad_requests(self):
        url = reverse('register_event')
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url).status_code, 401)
        self.assertEqual(self.call('dance').status_code, 400)
        self.assertEqual(self.call('register', event_id='abc').status_code, 400)
        self.assertEqual(self.call('register', event_id=999).status_code, 404)

    def test_register_then_waitlist(self):
        first = self.call('register').json()
        second = self.call('register', self.other).json()
        self.assertEqual((first['status'], first['seats_left']), ('registered', 0))
        self.assertEqual((second['status'], second['waitlist']), ('waitlisted', 1))

    def test_duplicate_is_rejected(self):
        self.call('register')
        self.assertEqual(self.call('register').status_code, 409)

    def test_closed_or_cancelled_is_rejected(self):
        self.event.registration_deadline = timezone.now() - timedelta(minutes=1)
        self.event.save()
        self.assertEqual(self.call('register').status_code, 409)
        self.event.registration_deadline = timezone.now() + timedelta(hours=1)
        self.event.is_cancelled = True
        self.event.save()
        self.assertEqual(self.call('register').status_code, 409)

    def test_cancel_promotes_next_and_allows_rejoin(self):
        mine = self.register(self.student)
        waiting = self.register(self.other, 'waitlisted')
        self.assertEqual(self.call('cancel').status_code, 200)
        mine.refresh_from_db()
        waiting.refresh_from_db()
        self.assertEqual((mine.status, waiting.status), ('cancelled', 'registered'))
        self.assertIsNotNone(mine.cancelled_at)
        self.assertEqual(self.call('register').json()['status'], 'waitlisted')

    def test_cancel_without_registration(self):
        self.assertEqual(self.call('cancel').status_code, 409)

    def test_cannot_cancel_after_check_in(self):
        reg = self.register(self.student)
        CheckIn.objects.create(registration=reg, checked_in_by=self.owner)
        self.assertEqual(self.call('cancel').status_code, 409)

    def test_cannot_cancel_after_start(self):
        self.register(self.student)
        self.event.starts_at = timezone.now() - timedelta(minutes=1)
        self.event.save()
        self.assertEqual(self.call('cancel').status_code, 409)


class ScannerTests(Base):
    def setUp(self):
        super().setUp()
        self.reg = self.register(self.student)
        self.url = reverse('scanner', args=[self.event.id])
        self.client.force_login(self.organiser)

    def scan(self, code=None):
        return self.client.post(self.url, {'ticket_code': code or str(self.reg.ticket_code)})

    def test_page_permissions(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.scan().status_code, 403)

    def test_check_in_only_once(self):
        self.assertEqual(self.scan().status_code, 200)
        self.assertEqual(self.scan().status_code, 409)
        self.assertEqual(CheckIn.objects.get().checked_in_by, self.organiser)

    def test_invalid_codes(self):
        foreign = self.register(self.other, event=self.make_event())
        for code in ['junk', str(uuid.uuid4()), str(foreign.ticket_code)]:
            with self.subTest(code=code):
                self.assertEqual(self.scan(code).status_code, 409)
        self.assertFalse(CheckIn.objects.exists())

    def test_unconfirmed_tickets(self):
        for status in ['cancelled', 'waitlisted']:
            self.reg.status = status
            self.reg.save()
            self.assertEqual(self.scan().status_code, 409)

    def test_time_window_and_cancelled_event(self):
        now = timezone.now()
        for changes in [
            {'starts_at': now + timedelta(days=3), 'ends_at': now + timedelta(days=4)},
            {'starts_at': now - timedelta(days=2), 'ends_at': now - timedelta(days=1)},
            {'starts_at': now, 'ends_at': now + timedelta(hours=1), 'is_cancelled': True},
        ]:
            Event.objects.filter(id=self.event.id).update(**changes)
            self.assertEqual(self.scan().status_code, 409)
        self.assertFalse(CheckIn.objects.exists())


class AdminTests(Base):
    def test_deleting_registrations_promotes_waitlist(self):
        model_admin = site._registry[Registration]
        first = self.register(self.student)
        second = self.register(self.other, 'waitlisted')
        third = self.register(self.organiser, 'waitlisted')
        model_admin.delete_model(None, first)
        second.refresh_from_db()
        self.assertEqual(second.status, 'registered')
        model_admin.delete_queryset(None, Registration.objects.filter(id=second.id))
        third.refresh_from_db()
        self.assertEqual(third.status, 'registered')

    def test_saving_event_promotes_waitlist(self):
        reg = self.register(self.student, 'waitlisted')
        site._registry[Event].save_model(None, self.event, None, True)
        reg.refresh_from_db()
        self.assertEqual(reg.status, 'registered')