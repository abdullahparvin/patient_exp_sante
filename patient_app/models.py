from django.conf import settings
from django.db import models


class UserInfo(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, primary_key=True)
    name = models.CharField(max_length=300)
    age = models.IntegerField()
    sex = models.CharField(max_length=2, choices=[("m", "male"), ("f", "female")])
    location = models.CharField(max_length=300)
    health = models.CharField(max_length=300)

    def __str__(self):
        return f"Profile {self.pk}"


class Chats(models.Model):
    # Retain the legacy table so existing local databases keep their contents.
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.CharField(max_length=500)
