from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db import transaction
from .forms import SignUpForm, EventForm, EventEditForm
from .models import Event, Registration, CheckIn

# Create your views here.

def index(request ):
    start = request.GET.get('start', 0)
    events = Event.objects.all( )[start:start+10]
    return render(request, 'events/index.html', {
        'events':events}
    )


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


def events_list(request ):
    return HttpResponse("Events list view.")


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
        form = EventForm(request.POST)
        if form.is_valid( ):
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            return redirect('event_detail', event_id=event.id)
    else:
        form = EventForm( )

    return render(request, "events/create_event.html", {
        'form': form
    })


@login_required
def edit_event(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    if event.created_by != request.user:
        raise PermissionDenied

    if request.method == 'POST':
        form = EventEditForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            return redirect('event_detail', event_id=event.id)
    else:
        form = EventEditForm(instance=event)

    return render(request, 'events/create_event.html', {'form': form})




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


def dashboard(request ):
    return HttpResponse("Dashboard view.")


# api
@require_POST
def register_event(request):
    if not request.user.is_authenticated:
        return JsonResponse({'message': 'You are not logged in.'}, status=404)
    task = request.POST.get('task')
    if task not in ['register', 'cancel']:
        return JsonResponse({'message': 'Invalid action'}, status=400)
    event_id = request.POST.get('event_id')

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
                registered_count += 1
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
                had_seat = registration.status == 'registered'
                registration.status = 'cancelled'
                registration.cancelled_at = now
                registration.queued_at = None
                registration.save()

                registered_count -= 1

                # Give the freed seat to the first student in the queue
                if had_seat and not event.is_cancelled and registered_count <= event.seat_limit:
                    next_in_line = waitlist.first()
                    if next_in_line:
                        next_in_line.status = 'registered'
                        next_in_line.queued_at = None
                        next_in_line.save()
                        registered_count += 1

                return JsonResponse({
                    'message': 'Registration is cancelled',
                    'seats_left': max(event.seat_limit - registered_count, 0),
                    'waitlist': waitlist.count( ),
                    }, status=200)

        else:
            return JsonResponse({'message': 'Invalid action'}, status=400)

    return JsonResponse({'message': 'Invalid action.'}, status=400)











# def login_view(request ):
#     if request.method == 'POST':
#         username = request.POST['username']
#         password = request.POST['password']
#         user = authenticate(request, username=username, password=password)
#         if user is not None:
#             login(request, user)
#             return redirect('index')
#         else:
#             return HttpResponse("Invalid credentials.")
#     else:
#         return render(request, 'events/login.html')



# def logout_view(request ):
#     logout(request)
#     return HttpResponse("Logout Done")

