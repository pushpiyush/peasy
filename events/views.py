from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from .forms import SignUpForm, EventForm  
from .models import User, Event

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
    detail = Event.objects.get(id=event_id)
    status = None
    waitlist = 0

    if request.user.is_authenticated:
        status = detail.registrations.filter(student=request.user).values_list('status', flat=True).first()

    registrations = detail.registrations.filter(status__in=['registered', 'waitlisted']).count()
    waitlist = max(registrations - detail.seat_limit, 0)
    seat_left = max(detail.seat_limit - registrations, 0)

    return render(request, "events/event_detail.html", {
        'event': detail,
        'status': status,
        'waitlist': waitlist,
        'seat_left': seat_left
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


def edit_event(request, event_id):
    return HttpResponse(f"Edit event view for event ID: {event_id}")


def scanner(request, event_id):
    return HttpResponse(f"Scanner view for event ID: {event_id}")


def tickets_list(request ):
    return HttpResponse("Tickets list view.")


def ticket_detail(request, ticket_code):
    return HttpResponse(f"Ticket detail view for ticket code: {ticket_code}")


def dashboard(request ):
    return HttpResponse("Dashboard view.")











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

