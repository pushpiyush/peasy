from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Event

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