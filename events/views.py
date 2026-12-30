import uuid
from django.core.exceptions import PermissionDenied
<<<<<<< HEAD
from django.core.paginator import Paginator
=======
>>>>>>> bfec04821bd39846679279b04e3e5a2f4ac6da04
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db import transaction
from .forms import SignUpForm, EventForm, EventEditForm, ClubForm
from .models import Event, Registration, CheckIn, Club


# helper function
def promote_waitlist(event):
    if event.is_cancelled:
        return
    free = event.seat_limit - event.registrations.filter(status='registered').count()
    if free <= 0:
        return
    ids = list(event.registrations.filter(status='waitlisted')
               .order_by('queued_at').values_list('id', flat=True)[:free])
    event.registrations.filter(id__in=ids).update(status='registered', queued_at=None)


def index(request ):
    events = Event.objects.order_by('starts_at', 'id')
    paginator = Paginator(events, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'events/index.html', {
        'page_obj': page_obj
        }
    )


def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    status = None
    ticket_code = None
    if request.user.is_authenticated:
        status = event.registrations.filter(student=request.user).values_list('status', flat=True).first()
        if status:
            ticket_code = event.registrations.filter(student=request.user ).values_list('ticket_code', flat=True).first()
    registered_count = event.registrations.filter(status='registered').count()

    return render(request, 'events/event_detail.html', {
        'event': event,
        'status': status,
        'seat_left': max(event.seat_limit - registered_count, 0),
        'waitlist': event.registrations.filter(status='waitlisted').count(),
        'ticket_code': ticket_code
    })


@login_required
def create_event(request ):
    if request.method == "POST":
        form = EventForm(request.POST, user=request.user) #binding data to form - bound form
        if form.is_valid( ):
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            return redirect('event_detail', event_id=event.id)
    else:
        form = EventForm( user=request.user)

    return render(request, "events/create_event.html", {
        'form': form
    })


@login_required
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if event.club.owner != request.user and not event.club.organisers.filter(id=request.user.id ).exists():
        raise PermissionDenied
    
    if request.method == 'POST':
        with transaction.atomic():
            event = Event.objects.select_for_update().get(id=event.id)
            form = EventEditForm(request.POST, instance=event)
            if form.is_valid():
                form.save()
                promote_waitlist(event)
                return redirect('event_detail', event_id=event.id)
    else:
        form = EventEditForm(instance=event)

    return render(request, 'events/create_event.html', {'form': form})

@login_required
def scanner(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if ( event.club.owner != request.user and not event.club.organisers.filter(id=request.user.id ).exists()):
        return JsonResponse({'message': 'You are not an organiser/owner of the Event.'}, status=403)
    
    if request.method == "POST":
        # verifies the ticket and check in.
        if event.is_cancelled or timezone.now() > event.ends_at:
            return JsonResponse({'message': 'Event is cancelled/closed.'}, status=409)
        try:
            ticket_code = uuid.UUID(request.POST.get("ticket_code", "").strip())
        except ValueError:
            return JsonResponse({'message': 'Invalid ticket/can not get the ticket code.'}, status=409)
        registration = event.registrations.filter(ticket_code = ticket_code).first()
        if not registration:
            return JsonResponse({'message': 'Invalid ticket/Wrong event.'}, status=409)
        if registration.event_id != event.id:
            return JsonResponse({'message': 'Wrong event.'}, status=409)
        if registration.status == 'cancelled':
            return JsonResponse({'message': 'Ticket is cancelled.'}, status=409)
        if registration.status != 'registered':
            return JsonResponse({'message': 'Ticket is not confirmed.'}, status=409)

        checkin, created = CheckIn.objects.get_or_create(
            registration=registration,
            defaults={'checked_in_by': request.user},
        )

        checked_in_at = timezone.localtime(checkin.checked_in_at)

        return JsonResponse({
            'message': 'CheckIn successful.' if created else 'CheckIn already done.',
            'name': registration.student.name,
            'username': registration.student.username,
            'event': registration.event.title,
            'checked_in_by': checkin.checked_in_by.name,
            'checked_in_at': checked_in_at.strftime('%d %b %Y, %I:%M %p'),
        }, status=200 if created else 409)

    else:
        return render(request, "events/scanner.html", {'event_id': event_id})


@login_required
def tickets_list(request ):
    register = request.user.registrations.filter(status="registered").order_by("event__starts_at")
    waitlist = request.user.registrations.filter(status="waitlisted").order_by("event__starts_at")
    cancel = request.user.registrations.filter(status="cancelled").order_by("cancelled_at")
    return render(request, "events/tickets_list.html", {
        'register': register,
        'waitlist': waitlist,
        'cancel': cancel
    })


def ticket_detail(request, ticket_code):
    return HttpResponse(f"Ticket detail view for ticket code: {ticket_code}")


def clubs(request):
    clubs = Club.objects.all()
    return render(request, 'events/clubs.html', {'clubs': clubs})


@login_required
def create_club(request ):
    if request.method == "POST":
        form = ClubForm(request.POST)
        if form.is_valid():
            club = form.save(commit=False)
            club.owner = request.user
            club.save()
<<<<<<< HEAD
            form.save_m2m()
            return redirect('club_detail', club_id=club.id)
    else:
        form = ClubForm()
        return render(request, "events/create_club.html", {'form': form})
=======
            return redirect('club_detail', club_id=club.id)
    else:
        form = ClubForm
        return render(request, "events/create_club.html", {'form': form})
    return HttpResponse(f"create club here.")
>>>>>>> bfec04821bd39846679279b04e3e5a2f4ac6da04


def club_detail(request, club_id ):
    club = get_object_or_404(Club, id=club_id)
    events = club.events.order_by("registration_deadline", "starts_at")
    return render(request, "events/club_detail.html", {
        'club': club,
        'events': events
    })


@login_required
def manage_club(request, club_id ):
    club = get_object_or_404(Club, id=club_id)
    if club.owner != request.user:
        raise PermissionDenied
    
    if request.method == 'POST':
        with transaction.atomic():
            club = Club.objects.select_for_update().get(id=club.id)
            form = ClubForm(request.POST, instance=club)
            if form.is_valid():
                edited_club = form.save(commit=False)
                if 'name' in form.changed_data:
                    edited_club.is_verified = False
<<<<<<< HEAD
                form.save_m2m()
=======
>>>>>>> bfec04821bd39846679279b04e3e5a2f4ac6da04
                edited_club.save()
                    
                return redirect('club_detail', club_id=club.id)
    else:
        form = ClubForm(instance=club)

    return render(request, 'events/create_club.html', {'form': form})



def dashboard(request ):
    return HttpResponse("dashboard" )


def signup(request ):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid( ):
            user = form.save( )
            login(request, user)
            return redirect('index')
    else:
        form = SignUpForm( )
    return render(request, "registration/signup.html", {'form': form})


# api
@require_POST
def register_event(request):
    if not request.user.is_authenticated:
        return JsonResponse({'message': 'You are not logged in.'}, status=401)
    task = request.POST.get('task')
    if task not in ['register', 'cancel']:
        return JsonResponse({'message': 'Invalid action'}, status=400)
    try:
        event_id = int(request.POST.get('event_id', ''))
    except ValueError:
        return JsonResponse({'message': 'Invalid event.'}, status=400)
    
    with transaction.atomic():
        event = get_object_or_404(Event.objects.select_for_update(), id=event_id)
        now = timezone.now()
        registration = event.registrations.filter(student=request.user).first()
        registered_count = event.registrations.filter(status='registered').count()
        waitlist = event.registrations.filter(status='waitlisted').order_by('queued_at')

        if task == 'register':
            if event.is_cancelled:
                return JsonResponse({'message':'The event is cancelled.'}, status=409)
            elif not event.registration_starts_at <= now <= event.registration_deadline:
                return JsonResponse({'message': 'Registration is not open.'}, status=409)
            elif registration and registration.status != 'cancelled':
                return JsonResponse({'message': f'You are already {registration.status}'}, status=409)
            else:
                has_seat = registered_count < event.seat_limit and not waitlist.exists()
                status = 'registered' if has_seat else 'waitlisted'
                Registration.objects.update_or_create(
                    event=event,
                    student=request.user,
                    defaults={
                        'status': status,
                        'queued_at': None if has_seat else now,
                        'cancelled_at': None,
                    },
                )
<<<<<<< HEAD
                if has_seat:
                    registered_count += 1

=======
                registered_count += 1
>>>>>>> bfec04821bd39846679279b04e3e5a2f4ac6da04
                return JsonResponse({
                    'message': f'Your status is now {status}',
                    'seats_left': max(event.seat_limit - registered_count, 0),
                    'status': status,
                    'waitlist': waitlist.count( ),
                    'ticket_code': event.registrations.filter(student=request.user).values_list('ticket_code', flat=True).first(),
                }, status=200)

        elif task == 'cancel':
            if not registration or registration.status == 'cancelled':
                return JsonResponse({'message': 'You have no active registration.'}, status=409)
            elif now >= event.starts_at or hasattr(registration, 'checkin'):
                return JsonResponse({'message': 'YOu can no longer cancel.'}, status=409)
            else:
                registration.status = 'cancelled'
                registration.cancelled_at = now
                registration.queued_at = None
                registration.save()

                promote_waitlist(event)
                registered_count = event.registrations.filter(status='registered').count()

                return JsonResponse({
                    'message': 'Registration is cancelled',
                    'seats_left': max(event.seat_limit - registered_count, 0),
                    'waitlist': waitlist.count( ),
                    }, status=200)

        else:
            return JsonResponse({'message': 'Invalid action'}, status=400)

    return JsonResponse({'message': 'Invalid action.'}, status=400)