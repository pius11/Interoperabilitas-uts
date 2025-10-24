from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Event(models.Model):
	title = models.CharField(max_length=100)
	date = models.DateField()
	location = models.CharField(max_length=100)
	quota = models.IntegerField()

	def __str__(self):
		return self.title


class Participant(models.Model):
	name = models.CharField(max_length=100)
	email = models.EmailField(max_length=100)
	event_id = models.ForeignKey(Event, related_name='participants', on_delete=models.CASCADE)

	def __str__(self):
		return f"{self.name} ({self.email})"


class AppUser(models.Model):
	CATEGORY_CHOICES = [
		('user', 'User'),
		('admin', 'Admin'),
	]
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='appuser')
	category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='user')
	created_at = models.DateTimeField(default=timezone.now)

	def __str__(self):
		return f"{self.user.username} ({self.category})"


