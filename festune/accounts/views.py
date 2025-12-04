# views.py (updated)
from datetime import date, datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.contrib import messages
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
import random
import csv

from .models import Student, Event, EventRegistration

# -----------------------------------
# Select User Page
# -----------------------------------
def select_user(request):
    return render(request, "accounts/select_user.html")


# -----------------------------------
# Student Login Page (Generate OTP) with rate limit and verification
# -----------------------------------
def student_login(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        roll_no = request.POST.get("roll_no", "").strip()
        year = request.POST.get("year", "").strip()

        # Basic input validation
        if not (name and email and roll_no and year):
            messages.error(request, "Please provide all required fields.")
            return redirect("student_login")

        # Check if student exists in college database
        try:
            student = Student.objects.get(
                email=email,
                roll_no=roll_no,
                year=year
            )
        except Student.DoesNotExist:
            messages.error(request, "You are not a verified college student.")
            return redirect("student_login")

        # OPTIONAL strict name check
        if student.name.strip().lower() != name.strip().lower():
            messages.error(request, "Name does not match college records.")
            return redirect("student_login")

        # Rate limit: prevent requesting OTP more than once every 30 seconds
        if student.otp_created_at:
            elapsed = timezone.now() - student.otp_created_at
            if elapsed < timedelta(seconds=30):
                wait_seconds = int((timedelta(seconds=30) - elapsed).total_seconds())
                messages.error(request, f"Please wait {wait_seconds} seconds before requesting a new OTP.")
                # store otp_student_id so verify_otp page can still be used
                request.session["student_email"] = email
                return redirect("verify_otp")

        # Generate 6-digit OTP
        otp = str(random.randint(100000, 999999))
        student.otp = otp
        student.otp_created_at = timezone.now()
        student.save()

        # Store email in session for OTP verification
        request.session["student_email"] = email

        # Send email
        send_mail(
            "Your Login OTP",
            f"Hello {student.name},\n\nYour OTP is {otp}. It is valid for 2 minutes.\n\nIf you didn't request this, ignore this email.",
            settings.EMAIL_HOST_USER,
            [email],
            fail_silently=False
        )

        messages.success(request, "OTP sent to your email.")
        return redirect("verify_otp")

    return render(request, "accounts/student_login.html")


# -----------------------------------
# Verify OTP Page (updated)
# -----------------------------------
def verify_otp(request):
    email = request.session.get("student_email")

    if not email:
        messages.error(request, "Session expired. Please login again.")
        return redirect("student_login")

    try:
        student = Student.objects.get(email=email)
    except Student.DoesNotExist:
        messages.error(request, "Student not found.")
        return redirect("student_login")

    # If OTP is missing (rare), send back to login
    if not student.otp:
        messages.info(request, "No OTP generated. Please request OTP from login page.")
        return redirect("student_login")

    # Time left for OTP (optional UI help)
    otp_time_left = None
    if student.otp_created_at:
        elapsed = timezone.now() - student.otp_created_at
        ttl = timedelta(minutes=2)
        remaining = ttl - elapsed
        otp_time_left = max(0, int(remaining.total_seconds()))

    if request.method == "POST":
        entered_otp = (request.POST.get("otp") or "").strip()

        # OTP required
        if not student.otp:
            messages.error(request, "OTP not generated. Please login again.")
            return redirect("student_login")

        # Check OTP expiry
        if student.is_otp_expired():
            messages.error(request, "OTP expired. Please request a new one.")
            return redirect("verify_otp")

        # Check OTP match
        if entered_otp != student.otp:
            messages.error(request, "Invalid OTP.")
            return redirect("verify_otp")

        # OTP is valid → Login student (session based)
        request.session["student_id"] = student.id

        # Clear OTP for security
        student.otp = None
        student.otp_created_at = None
        student.save()

        messages.success(request, "Login successful!")
        return redirect("dashboard")

    return render(request, "accounts/verify_otp.html", {
        "student": student,
        "otp_time_left": otp_time_left
    })


# -----------------------------------
# Resend OTP (rate-limited)
# -----------------------------------
def resend_otp(request):
    email = request.session.get("student_email")

    if not email:
        messages.error(request, "Session expired. Please login again.")
        return redirect("student_login")

    try:
        student = Student.objects.get(email=email)
    except Student.DoesNotExist:
        messages.error(request, "Student not found.")
        return redirect("student_login")

    # Rate limit: do not resend if last OTP was < 30 seconds ago
    if student.otp_created_at:
        elapsed = timezone.now() - student.otp_created_at
        if elapsed < timedelta(seconds=30):
            wait_seconds = int((timedelta(seconds=30) - elapsed).total_seconds())
            messages.error(request, f"Please wait {wait_seconds} seconds before requesting a new OTP.")
            return redirect("verify_otp")

    # Generate new OTP
    otp = str(random.randint(100000, 999999))
    student.otp = otp
    student.otp_created_at = timezone.now()
    student.save()

    # Send OTP
    send_mail(
        "Your New OTP",
        f"Hello {student.name},\n\nYour new OTP is {otp}. It is valid for 2 minutes.",
        settings.EMAIL_HOST_USER,
        [email],
        fail_silently=False
    )

    messages.success(request, "New OTP sent to your email.")
    return redirect("verify_otp")


# -----------------------------------
# Student Dashboard (Protected)
# -----------------------------------
from django.shortcuts import render, redirect
from django.utils import timezone
from .models import Student, Event, EventRegistration
from django.db import models

def dashboard(request):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('student_login')
    
    student = Student.objects.get(id=student_id)
    today = timezone.now()

    # Upcoming events
    upcoming_events = Event.objects.filter(
        event_date__gte=today
    ).filter(
        models.Q(year='All') | models.Q(year=student.year)
    ).order_by('event_date')

    # Past events
    past_events = Event.objects.filter(
        event_date__lt=today
    ).filter(
        models.Q(year='All') | models.Q(year=student.year)
    ).order_by('-event_date')

    # Tickets the student has
    tickets = EventRegistration.objects.filter(student=student)
    registered_events = {reg.event.id: reg.role for reg in tickets}

    # ----------------------------------------------------
    # Remaining Seats Calculation
    # ----------------------------------------------------
    remaining_participant = {}
    remaining_audience = {}

    for event in upcoming_events:
        # Participant remaining
        if event.participation_limit_type == "Limited":
            accepted_participants = EventRegistration.objects.filter(
                event=event, role="Participant"
            ).count()
            remaining_participant[event.id] = max(
                event.participation_limit - accepted_participants, 0
            )
        else:
            remaining_participant[event.id] = "Unlimited"

        # Audience remaining
        if event.audience_limit_type == "Limited":
            accepted_audience = EventRegistration.objects.filter(
                event=event, role="Audience"
            ).count()
            remaining_audience[event.id] = max(
                event.audience_limit - accepted_audience, 0
            )
        else:
            remaining_audience[event.id] = "Unlimited"

    # ----------------------------------------------------
    # Add allowed_roles
    # ----------------------------------------------------
    for event in upcoming_events:
        roles = []
        if event.allow_participants:
            roles.append('Participant')
        if event.allow_audience:
            roles.append('Audience')
        event.allowed_roles = roles

    for event in past_events:
        roles = []
        if event.allow_participants:
            roles.append('Participant')
        if event.allow_audience:
            roles.append('Audience')
        event.allowed_roles = roles

    return render(request, 'accounts/dashboard.html', {
        'student': student,
        'upcoming_events': upcoming_events,
        'past_events': past_events,
        'tickets': tickets,
        'registered_events': registered_events,

        # These values FIX remaining seats display
        'remaining_participant': remaining_participant,
        'remaining_audience': remaining_audience,
    })


# -----------------------------------
# Student Logout
# -----------------------------------
def student_logout(request):
    request.session.flush()
    messages.success(request, "Logged out successfully.")
    return redirect('student_login')


# -----------------------------------
# Admin Login
# -----------------------------------
def admin_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            messages.success(request, "Admin logged in.")
            return redirect('admin_dashboard')

        messages.error(request, "Invalid admin login.")
        return redirect('admin_login')

    return render(request, "accounts/admin_login.html")


# -----------------------------------
# Admin Dashboard (Protected)
# -----------------------------------
@login_required
def admin_dashboard(request):
    if not request.user.is_superuser:
        messages.error(request, "You are not authorized.")
        return redirect('admin_login')
    
    events = Event.objects.all().order_by('-event_date')
    return render(request, 'accounts/admin_dashboard.html', {'events': events})


# -----------------------------------
# Admin Logout
# -----------------------------------
@login_required
def admin_logout(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect('admin_login')


# -----------------------------------
# Create Event
# -----------------------------------
from django_q.models import Schedule
from datetime import datetime, timedelta
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import render, redirect

from .models import Event

def create_event(request):
    if not request.user.is_superuser:
        messages.error(request, "You are not authorized.")
        return redirect('admin_login')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description', '').strip()
        if not description:
            messages.error(request, "Description is required.")
            return redirect('create_event')
        
        venue = request.POST.get('venue', '').strip()
        if not venue:
            messages.error(request, "Venue is required.")
            return redirect('create_event')

        event_type = request.POST.get('event_type')
        participation_limit_type = request.POST.get('participation_limit_type')
        participation_limit = request.POST.get('participation_limit') if participation_limit_type == 'Limited' else None
        audience_limit_type = request.POST.get('audience_limit_type')
        audience_limit = request.POST.get('audience_limit') if audience_limit_type == 'Limited' else None
        event_date = request.POST.get('event_date')   # "2025-11-30T10:00"
        registration_close = request.POST.get('registration_close')
        year = request.POST.get('year', 'All')

        # ✅ Allowed roles checkboxes
        allow_participants = request.POST.get('allow_participants') == 'on'
        allow_audience = request.POST.get('allow_audience') == 'on'

        # Save event
        event = Event.objects.create(
            name=name,
            description=description,
            venue=venue,
            event_type=event_type,
            participation_limit_type=participation_limit_type,
            participation_limit=int(participation_limit) if participation_limit else None,
            audience_limit_type=audience_limit_type,
            audience_limit=int(audience_limit) if audience_limit else None,
            event_date=event_date,
            registration_close=registration_close,
            year=year,
            allow_participants=allow_participants,
            allow_audience=allow_audience,
        )

        # ----------------------------------------------------
        # 🔔 AUTO CREATE REMINDER — EXACTLY 24 HOURS BEFORE EVENT
        # ----------------------------------------------------
        try:
            event_dt = timezone.make_aware(datetime.strptime(event_date, "%Y-%m-%dT%H:%M"))
            reminder_time = event_dt - timedelta(days=1)

            print("📌 Event datetime:", event_dt)
            print("📌 Reminder datetime:", reminder_time)

            if reminder_time > timezone.now():
                Schedule.objects.create(
                    func="accounts.tasks.send_event_reminder",
                    args=str(event.id),
                    schedule_type=Schedule.ONCE,
                    next_run=reminder_time
                )
                print("✅ Reminder scheduled!")
            else:
                print("⚠ Reminder time already passed — not scheduling.")
        except Exception as e:
            print("❌ Reminder scheduling error:", e)

        messages.success(request, "Event created! Reminder scheduled automatically.")
        return redirect('admin_dashboard')

    context = {
        'year_choices': Event.YEAR_CHOICES,
        'event_types': Event.EVENT_TYPES
    }
    return render(request, 'accounts/create_event.html', context)



# -----------------------------------
# Event Details (Student View)
# -----------------------------------
def event_detail(request, event_id):
    event = get_object_or_404(Event, id=event_id)
    student_id = request.session.get('student_id')
    registered_as = None

    if student_id:
        student_obj = Student.objects.get(id=student_id)
        reg = EventRegistration.objects.filter(event=event, student=student_obj).first()
        if reg:
            registered_as = reg.role.lower()  # "audience" or "participant"

    return render(request, 'accounts/event_detail.html', {
        'event': event,
        'registered_as': registered_as
    })


# -----------------------------------
# Student Event Registration (prevent duplicates)
# -----------------------------------
def register_event(request, event_id, role):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('student_login')

    student = Student.objects.get(id=student_id)
    event = get_object_or_404(Event, id=event_id)

    # Prevent duplicate registrations for same event
    existing = EventRegistration.objects.filter(event=event, student=student).first()
    if existing:
        messages.info(request, f"You are already registered as {existing.role} for this event.")
        return redirect('event_detail', event_id=event.id)

    # Check participation/audience limits
    if role == 'Participant' and event.participation_limit_type == 'Limited':
        current = EventRegistration.objects.filter(event=event, role='Participant').count()
        if current >= event.participation_limit:
            messages.error(request, "Participant limit reached.")
            return redirect('event_detail', event_id=event.id)

    if role == 'Audience' and event.audience_limit_type == 'Limited':
        current = EventRegistration.objects.filter(event=event, role='Audience').count()
        if current >= event.audience_limit:
            messages.error(request, "Audience limit reached.")
            return redirect('event_detail', event_id=event.id)

    # Register student
    ticket_id = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789', k=10))
    EventRegistration.objects.create(
        student=student,
        event=event,
        role=role,
        ticket_id=ticket_id
    )
    messages.success(request, f"Registered as {role}. Ticket ID: {ticket_id}")
    return redirect('dashboard')


def decline_event_registration(request, event_id):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('student_login')

    student = Student.objects.get(id=student_id)
    event = get_object_or_404(Event, id=event_id)

    registration = EventRegistration.objects.filter(student=student, event=event).first()
    if registration:
        registration.delete()
        messages.success(request, f"You have declined {event.name}.")
    else:
        messages.info(request, "You were not registered for this event.")
    return redirect('dashboard')


# -----------------------------------
# Delete Event (Admin)
# -----------------------------------
def delete_event(request, event_id):
    if not request.user.is_superuser:
        messages.error(request, "Not authorized")
        return redirect('admin_login')
    
    event = Event.objects.get(id=event_id)
    event.delete()
    messages.success(request, "Event deleted successfully")
    return redirect('admin_dashboard')


def event_registrants(request, event_id):
    if not request.user.is_superuser:
        messages.error(request, "Not authorized")
        return redirect('admin_login')
    
    event = Event.objects.get(id=event_id)
    registrants = EventRegistration.objects.filter(event=event)
    return render(request, 'accounts/event_registrants.html', {
        'event': event,
        'registrants': registrants
    })


# -----------------------------------
# Import Students (CSV upload) - kept, minor improvements
# -----------------------------------
def import_students(request):
    if not request.user.is_superuser:
        messages.error(request, "You are not authorized.")
        return redirect('admin_login')

    if request.method == "POST":
        csv_file = request.FILES.get("csv_file")

        if not csv_file:
            messages.error(request, "No file uploaded.")
            return redirect("import_students")

        if not csv_file.name.lower().endswith(".csv"):
            messages.error(request, "Please upload a valid CSV file.")
            return redirect("import_students")

        try:
            file_data = csv_file.read().decode("utf-8").splitlines()
            csv_reader = csv.DictReader(file_data)

            added = 0
            skipped = 0
            updated = 0
            for row in csv_reader:
                roll_no = (row.get("roll_no") or "").strip()
                email = (row.get("email") or "").strip().lower()
                name = (row.get("name") or "").strip()
                year = (row.get("year") or "").strip()

                if not (roll_no and email):
                    skipped += 1
                    continue

                # If a student exists with same roll_no -> update email/name/year
                student_qs = Student.objects.filter(roll_no=roll_no)
                if student_qs.exists():
                    s = student_qs.first()
                    # update fields if different
                    changed = False
                    if s.email != email:
                        s.email = email; changed = True
                    if s.name != name:
                        s.name = name; changed = True
                    if s.year != year:
                        s.year = year; changed = True
                    if changed:
                        s.save()
                        updated += 1
                    else:
                        skipped += 1
                    continue

                # Create new student
                Student.objects.create(
                    name=name,
                    email=email,
                    roll_no=roll_no,
                    year=year
                )
                added += 1

            messages.success(
                request,
                f"CSV uploaded: Added {added}, Updated {updated}, Skipped {skipped}."
            )
        except Exception as e:
            messages.error(request, f"Error processing file: {str(e)}")

        return redirect("import_students")

    return render(request, "accounts/import_students.html")


# -----------------------------------
# Admin: List Students (search + pagination)
# -----------------------------------
from django.db import models  
@login_required
def students_list(request):
    if not request.user.is_superuser:
        messages.error(request, "You are not authorized.")
        return redirect('admin_login')

    q = request.GET.get('q', '').strip()
    students = Student.objects.all().order_by('roll_no')

    if q:
        students = students.filter(
            models.Q(roll_no__icontains=q) |
            models.Q(email__icontains=q) |
            models.Q(name__icontains=q)
        )

    # simple pagination
    page = int(request.GET.get('page', 1))
    per_page = 25
    start = (page - 1) * per_page
    end = start + per_page
    total = students.count()
    students_page = students[start:end]

    total_pages = (total + per_page - 1) // per_page

    return render(request, "accounts/students_list.html", {
        "students": students_page,
        "page": page,
        "total_pages": total_pages,
        "q": q,
        "total": total
    })

def admin_event_detail(request, event_id):
    if not request.user.is_superuser:
        messages.error(request, "You are not authorized.")
        return redirect('admin_login')

    event = get_object_or_404(Event, id=event_id)

    # Separate participants and audience
    participants = EventRegistration.objects.filter(event=event, role='Participant')
    audience = EventRegistration.objects.filter(event=event, role='Audience')

    return render(request, 'accounts/admin_event_detail.html', {
        'event': event,
        'participants': participants,
        'audience': audience
    })

from django.core.mail import send_mail

def send_reminder(student_email, event):
    subject = f"Reminder: {event.title} on {event.date}"
    message = f"Hello {student_email},\n\nThis is a reminder for the event '{event.title}' happening on {event.date}.\n\nDon't miss it!"
    send_mail(subject, message, 'festune1@gmail.com', [student_email])

from django.shortcuts import get_object_or_404

def edit_event(request, event_id):
    if not request.user.is_superuser:
        messages.error(request, "You are not authorized.")
        return redirect('admin_login')

    event = get_object_or_404(Event, id=event_id)
    event_types = Event.EVENT_TYPES
    year_choices = Event.YEAR_CHOICES

    if request.method == "POST":
        event.name = request.POST.get('name')
        event.description = request.POST.get('description')
        event.venue = request.POST.get('venue')
        event.event_type = request.POST.get('event_type')
        event.year = request.POST.get('year')
        event.event_date = request.POST.get('event_date')
        event.registration_close = request.POST.get('registration_close')

        event.participation_limit_type = request.POST.get('participation_limit_type')
        # event.participation_limit = int(request.POST.get('participation_limit')) if event.participation_limit_type == 'Limited' else None
        part_limit = request.POST.get('participation_limit')

        if event.participation_limit_type == 'Limited' and part_limit:
            event.participation_limit = int(part_limit)
        else:
            event.participation_limit = None

        event.audience_limit_type = request.POST.get('audience_limit_type')
        # event.audience_limit = int(request.POST.get('audience_limit')) if event.audience_limit_type == 'Limited' else None
        aud_limit = request.POST.get('audience_limit')

        if event.audience_limit_type == 'Limited' and aud_limit:
             event.audience_limit = int(aud_limit)
        else:
             event.audience_limit = None

        event.save()
        messages.success(request, "Event updated successfully!")
        return redirect('admin_dashboard')

    context = {
        'event': event,
        'event_types': event_types,
        'year_choices': year_choices,
    }
    return render(request, 'accounts/edit_event.html', context)


from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from .models import Event, EventRegistration


def event_remaining(request, event_id):
    event = get_object_or_404(Event, id=event_id)

    # Count existing registrations
    participant_count = EventRegistration.objects.filter(event=event, role="Participant").count()
    audience_count = EventRegistration.objects.filter(event=event, role="Audience").count()

    # Calculate remaining seats
    participant_remaining = None
    audience_remaining = None

    if event.participation_limit_type == "Limited":
        participant_remaining = max(event.participation_limit - participant_count, 0)

    if event.audience_limit_type == "Limited":
        audience_remaining = max(event.audience_limit - audience_count, 0)

    return JsonResponse({
        "participant_remaining": participant_remaining,
        "audience_remaining": audience_remaining,
    })
