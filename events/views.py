from django.http import HttpResponse
from django.shortcuts import render
from django.contrib.auth import authenticate, login, logout

# Create your views here.
def index(request ):
    return render(request, 'events/index.html')

def login_view(request ):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return HttpResponse("Login successful.")
        else:
            return HttpResponse("Invalid credentials.")
    else:
        return render(request, 'login.html')
    