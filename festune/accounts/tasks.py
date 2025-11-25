from django.core.mail import send_mail
from accounts.models import EventRegistration
from django.utils import timezone

def send_event_reminder(event_id):
    try:
        registrations = EventRegistration.objects.filter(event_id=event_id)

        for reg in registrations:
            student = reg.student
            event = reg.event

            subject = f"Reminder: {event.name} is happening tomorrow!"

            message = (
                f"Hello {student.name},\n\n"
                f"This is a reminder that the event '{event.name}' will take place tomorrow.\n\n"
                f"📅 Date: {event.event_date.strftime('%d %B %Y')}\n"
                f"⏰ Time: {event.event_date.strftime('%I:%M %p')}\n"
                f"📍 Venue: {event.venue}\n\n"
                f"See you there!\n"
            )

            send_mail(
                subject,
                message,
                "festune1@gmail.com",  # your Gmail
                [student.email],
                fail_silently=True,
            )

        return "Reminder emails sent successfully."

    except Exception as e:
        return str(e)
