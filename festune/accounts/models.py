from django.db import models
from django.utils import timezone
from datetime import timedelta


# Create your models here.
class Student(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    roll_no = models.CharField(max_length=8, unique=True) 
    year = models.CharField(max_length=4)
    otp = models.CharField(max_length=6, null=True, blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)   

    def is_otp_expired(self):
        if not self.otp_created_at:
            return True
        return timezone.now() > self.otp_created_at + timedelta(minutes=2)

    def __str__(self):
        return self.name
    

#Event tables 
class Event(models.Model):
    EVENT_TYPES = [
        ('Competition', 'Competition'),
        ('Lecture', 'Lecture'),
        ('Gaming', 'Gaming Activity'),
        ('Seminar', 'Seminar'),
        ('Other', 'Other'),
    ]
    YEAR_CHOICES = [
        ('All', 'All Years'),
        ('MCA1', 'MCA 1st Year'),
        ('MCA2', 'MCA 2nd Year')
    ]
    year = models.CharField(max_length=10, choices=YEAR_CHOICES, default='All')


    name = models.CharField(max_length=200)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    description = models.TextField(null=True, blank=True)
    venue = models.TextField(null=True, blank=True)
    registration_close = models.DateTimeField()
    event_date = models.DateTimeField()
    participation_limit_type = models.CharField(max_length=10, choices=[('Limited','Limited'),('Unlimited','Unlimited')], default='Unlimited')
    participation_limit = models.IntegerField(blank=True, null=True)
    audience_limit_type = models.CharField(max_length=10, choices=[('Limited','Limited'),('Unlimited','Unlimited')], default='Unlimited')
    audience_limit = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    allow_participants = models.BooleanField(default=False)
    allow_audience = models.BooleanField(default=False)

    def is_past_event(self):
        return timezone.now() > self.event_date
    

class EventRegistration(models.Model):
    ROLE_CHOICES = [('Audience','Audience'), ('Participant','Participant')]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    role = models.CharField(max_length=12, choices=ROLE_CHOICES)
    registered_at = models.DateTimeField(auto_now_add=True)
    ticket_id = models.CharField(max_length=20, unique=True)  # generated automatically





