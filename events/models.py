from django.db import models

# Create your models here.

class User(models.Model ):
    email = models.EmailField(max_length=254, unique=True)
    roll = models.CharField(max_length=20, unique=True)
    