from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Q
from .models import Event, Club

User = get_user_model()

class SignUpForm(UserCreationForm):
    class Meta(UserCreationForm.Meta ):
        model = User
        fields = ('username', 'name', 'email', 'roll')

    def clean_email(self ):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email ).exists( ):
            raise forms.ValidationError("This email already registered" )
        return email

    def clean_roll(self):
        roll = self.cleaned_data["roll"]
        if User.objects.filter(roll__iexact=roll).exists():
            raise forms.ValidationError("This roll number is already registered")
        return roll

class EventForm(forms.ModelForm ):
    class Meta:
        model = Event
        fields = [
            'club', 'title', 'description', 'category', 'venue',
            'starts_at', 'ends_at',
            'registration_starts_at', 'registration_deadline',
            'seat_limit', 'image_url',
        ]
        widgets = {
            name: forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M')
            for name in ['starts_at', 'ends_at', 'registration_starts_at', 'registration_deadline']
        }

    def __init__(self, *args, **kwargs ):
        user = kwargs.pop('user', None )
        super( ).__init__(*args, **kwargs )
        if user:
            self.fields['club'].queryset = Club.objects.filter(Q(owner=user) | Q(organisers=user)).distinct()


class EventEditForm(EventForm):
    class Meta(EventForm.Meta):
        fields = [
            'title', 'description', 'venue',
            'starts_at', 'ends_at',
            'registration_starts_at', 'registration_deadline',
            'seat_limit', 'image_url', 'is_cancelled'
        ]

    def clean_seat_limit(self):
        seat_limit = self.cleaned_data['seat_limit']
        registered = self.instance.registrations.filter(status='registered').count()
        if seat_limit < registered:
            raise forms.ValidationError(f'{registered} students are already registered.')
        return seat_limit


class ClubForm(forms.ModelForm ):
    class Meta:
        model = Club
        fields = [
            'name', 'description'
        ]