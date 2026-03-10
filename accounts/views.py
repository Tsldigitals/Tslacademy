from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from pypaystack2 import Paystack
import uuid
import requests
from django.http import JsonResponse
import logging
import re
from datetime import datetime
from django.db.models import Sum
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
import json
from django.conf import settings
import os
import json, requests, logging
from django.core.mail import EmailMultiAlternatives
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import make_password
from django.utils.dateparse import parse_date
from django.contrib.auth import authenticate, login,logout
from django.utils import timezone
# models 
from .models import (
 Account,
 Course,
 CourseProgress, 
 LessonProgress,
 Lesson,
 Question,
  Answer,
Enrollment
)

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models import Count
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.urls import reverse
import json
import traceback
from django.template.loader import render_to_string



logger = logging.getLogger(__name__)

def home(request):  
    return render(request,'home_page/index.html',)

def about_view(request):
    return render(request,'home_page/about.html')

def courses_view(request):
    return render(request,'home_page/courses.html')

def blog_view(request):
    return render(request,'home_page/blog.html')


def course_details1(request):
    return render(request, 'home_page/course_details/course_1.html')

def course_details2(request):
    return render(request, 'home_page/course_details/course_2.html')

def course_details3(request):
    return render(request, 'home_page/course_details/course_3.html')

def course_details4(request):
    return render(request, 'home_page/course_details/course_4.html')

def course_details5(request):
    return render(request, 'home_page/course_details/course_5.html')

def course_details6(request):
    return render(request,'home_page/course_details/course_6.html')

def course_details7(request):
    return render(request,'home_page/course_details/course_7.html')






# authentication
def register_view(request):
    return render(request,'auth/sign-up.html')

def login_view(request):
    return render(request,'auth/sign-in.html')

def password_recovery(request):
    return render(request,'auth/forgot-password.html')

def reset_password(request):
    return render(request,'auth/reset-password.html')


# Admin authentication pages
def Admin_register_view(request):
    return render(request,'admin_auth/sign-up.html')


def Admin_login_view(request):
    return render(request,'admin_auth/sign-in.html')    



# dashboard pages
def dash_page(request):
    user = request.user

    # === COURSE PROGRESS ===
    progress_list = (
        CourseProgress.objects
        .filter(user=user)
        .select_related('course', 'course__created_by')
    )

    not_started_courses = progress_list.filter(progress_percent=0.00)
    ongoing_courses     = progress_list.filter(progress_percent__gt=0, progress_percent__lt=100)
    completed_courses   = progress_list.filter(progress_percent=100)

    activity_data = {
        'completed': completed_courses.count(),
        'ongoing': ongoing_courses.count(),
        'pending': not_started_courses.count(),
    }
    total = sum(activity_data.values()) or 1
    percentages = {k: round((v / total) * 100, 1) for k, v in activity_data.items()}

    # === LEARNING HOURS (Dynamic) ===
    # 1) practice_hours: sum watched_duration per month (only completed lessons)
    monthly_practice_qs = (
        LessonProgress.objects
        .filter(user=user, completed_at__isnull=False)
        .annotate(month=TruncMonth('completed_at'))
        .values('month')
        .annotate(total_seconds=Sum('watched_duration'))
        .order_by('month')
    )

    practice_hours = [0.0] * 12
    for entry in monthly_practice_qs:
        m = entry['month'].month - 1
        practice_hours[m] = round((entry['total_seconds'] or 0) / 3600, 1)  # seconds -> hours

    # 2) course_hours: sum hours_of_lessons for courses the user enrolled in, grouped by enrollment month
    monthly_course_qs = (
        Enrollment.objects
        .filter(user=user)
        .annotate(month=TruncMonth('enrolled_at'))
        .values('month')
        .annotate(total_hours=Sum('course__hours_of_lessons'))
        .order_by('month')
    )

    course_hours = [0.0] * 12
    for entry in monthly_course_qs:
        if entry['month'] is None:
            continue
        m = entry['month'].month - 1
        course_hours[m] = round(float(entry['total_hours'] or 0), 1)

    # If you still want a fallback when a user has no enrollments, optionally keep the even distribution:
    if sum(course_hours) == 0:
        # fallback: spread total enrolled course hours evenly (if any)
        total_course_hours = (
            Course.objects.filter(enrollments__user=user)
            .aggregate(total=Sum('hours_of_lessons'))['total'] or 0
        )
        if total_course_hours:
            evenly = round(float(total_course_hours) / 12, 1)
            course_hours = [evenly] * 12

    # compute a y-axis max to avoid tiny bars disappearing on large scale
    max_val = max(max(practice_hours) if practice_hours else 0, max(course_hours) if course_hours else 0)
    y_max = round((max_val * 1.2) if max_val > 0 else 10, 1)  # default min y_max 10

    context = {
        'not_started_courses': not_started_courses,
        'ongoing_courses': ongoing_courses,
        'completed_courses': completed_courses,
        'activities': percentages,
        'learning_hours': {
            'course_hours': course_hours,
            'practice_hours': practice_hours,
        },
        'chart_y_max': y_max,
    }

    return render(request, 'student_dashboard/index.html', context)


def courses_dash(request):
    courses = Course.objects.all().order_by('-created_at')
    context = {
        "courses":courses
    }
    return render(request,'student_dashboard/courses.html',context)



def course_details(request, pk):
    course = get_object_or_404(Course, pk=pk)
    lessons = course.lessons.all() if hasattr(course, 'lessons') else []
    instructor = course.created_by

      # Check if user already purchased or enrolled
    already_purchased = Enrollment.objects.filter(
        user=request.user, course=course
    ).exists()

    context = {
        'course': course,
        'lessons': lessons,
        'instructor': instructor,
        'PAYSTACK_PUBLIC_KEY': settings.PAYSTACK_PUBLIC_KEY,
        'already_purchased': already_purchased,
    }
    return render(request, 'student_dashboard/course-details.html', context)


def admin_course_details(request, pk):
    course = get_object_or_404(Course, pk=pk)
    lessons = course.lessons.all() if hasattr(course, 'lessons') else []
    instructor = course.created_by

      # Check if user already purchased or enrolled
    already_purchased = Enrollment.objects.filter(
        user=request.user, course=course
    ).exists()

    context = {
        'course': course,
        'lessons': lessons,
        'instructor': instructor,
    }
    return render(request, 'admin_dashboard/admin_course_details.html', context)


def admin_delete_course(request, course_id):
    if request.method == "POST":
        course = get_object_or_404(Course, id=course_id)
        course_name = course.name_of_course
        course.delete()

        # Check if request is AJAX
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({
                "status": "success",
                "message": f"Course '{course_name}' has been deleted successfully."
            })
        else:
            # fallback for normal POST requests
            messages.success(request, f"Course '{course_name}' has been deleted successfully.")
            return redirect('Admin_courses')
    
    # fallback for GET requests
    return redirect('Admin_courses')



# -----------------------------------------------------
# LIVE CLASS VIEW
# -----------------------------------------------------
def live_class(request, course_id):
    """
    Main view for the live-class page.
    - Displays lessons in order.
    - Tracks and shows user progress.
    - Supports manual lesson selection (?lesson=UUID).
    """

    # 1️⃣ Get the course or 404
    course = get_object_or_404(Course, id=course_id)

    # 2️⃣ Verify enrollment
    if not course.enrollments.filter(user=request.user, is_active=True).exists():
        return redirect('courses_dash')

    # 3️⃣ Get or create CourseProgress
    course_progress, _ = CourseProgress.objects.get_or_create(
        user=request.user,
        course=course,
        defaults={'status': 'saved', 'progress_percent': 0.00}
    )
    course_progress.last_accessed = timezone.now()
    course_progress.save(update_fields=['last_accessed'])

    # 4️⃣ Fetch all lessons (ordered)
    lessons = course.lessons.all().order_by('order')

    # 5️⃣ Fetch all user's lesson progress
    lesson_progress_qs = LessonProgress.objects.filter(
        user=request.user,
        lesson__course=course
    ).select_related('lesson')
    lesson_progress = {lp.lesson_id: lp for lp in lesson_progress_qs}

    # 6️⃣ Check for manual lesson selection (?lesson=UUID)
    url_lesson_id = request.GET.get('lesson')
    next_lesson = None

    if url_lesson_id:
        try:
            manual_lesson = Lesson.objects.get(id=url_lesson_id, course=course)
            next_lesson = manual_lesson

            # Ensure LessonProgress exists
            LessonProgress.objects.get_or_create(
                user=request.user,
                lesson=manual_lesson,
                defaults={'status': 'not_started'}
            )

            # Refresh progress dict
            lesson_progress[manual_lesson.id] = LessonProgress.objects.get(
                user=request.user, lesson=manual_lesson
            )

        except Lesson.DoesNotExist:
            pass  # Fallback to automatic selection

    # 7️⃣ Auto-select next lesson (if none manually chosen)
    if not next_lesson:
        for lesson in lessons:
            lp = lesson_progress.get(lesson.id)
            if not lp or lp.status != 'completed':
                next_lesson = lesson
                # Create progress entry if none exists
                if not lp:
                    lp = LessonProgress.objects.create(
                        user=request.user,
                        lesson=lesson,
                        status='not_started'
                    )
                    lesson_progress[lesson.id] = lp
                break
        else:
            # All lessons completed → restart from first
            next_lesson = lessons.first()
            if next_lesson and next_lesson.id not in lesson_progress:
                LessonProgress.objects.create(
                    user=request.user,
                    lesson=next_lesson,
                    status='not_started'
                )

    # 8️⃣ Count completed lessons for progress bar
    completed_lessons_count = LessonProgress.objects.filter(
        user=request.user,
        lesson__course=course,
        status='completed'
    ).count()
    
    # In live_class view, after fetching course_questions:
    course_questions = course.questions.select_related('user').order_by('-created_at')

    # 9️⃣ Build context
    context = {
        'course': course,
        'lessons': lessons,
        'lesson_progress': lesson_progress,
        'next_lesson': next_lesson,
        'course_progress': course_progress,
        'completed_lessons_count': completed_lessons_count,
        'course_questions': course_questions,
    }

    return render(request, 'student_dashboard/live-class.html', context)




# -----------------------------
# Helper functions (AVATAR ONLY)
# -----------------------------
from django.conf import settings

def _get_avatar_url(user):
    """
    Returns a valid profile picture URL for the Account model.
    - Uses the `profile_pic` field.
    - Handles missing files, default images, and external URLs.
    """
    if not user:
        return f"{settings.STATIC_URL}dash_assets/images/thumbs/course-placeholder.png"

    # 1. Use the actual field name: profile_pic
    if hasattr(user, 'profile_pic') and user.profile_pic:
        try:
            return user.profile_pic.url
        except (ValueError, OSError):
            # File missing on disk
            pass

    # 2. Fallback to default image defined in model
    default_path = 'dash_assets/images/thumbs/course-placeholder.png'
    return f"{settings.MEDIA_URL}{default_path}"


def _serialize_question(q, request_user=None):
    """Return a JSON-safe dictionary for a Question."""
    avatar = _get_avatar_url(q.user) if q.user else "/static/dash_assets/images/thumbs/course-placeholder.png"
    created_local = timezone.localtime(q.created_at)
    pretty_time = created_local.strftime("%I:%M %p").lstrip("0")
    return {
        "id": str(q.id),
        "question_text": q.question_text,
        "user_full_name": getattr(q.user, "get_full_name", lambda: None)()
            or getattr(q.user, "full_name", None)
            or getattr(q.user, "username", ""),
        "user_avatar": avatar,
        "created_at_iso": created_local.isoformat(),
        "created_at_time": pretty_time,
        "is_me": request_user and q.user_id == request_user.id,
    }


# -----------------------------
# Endpoints
# -----------------------------

def course_questions(request, course_id):
    """
    GET /courses/<uuid:course_id>/questions/?since=<ISO datetime>
    Returns new questions for the course.
    """
    course = get_object_or_404(Course, id=course_id)
    qs = course.questions.select_related("user").order_by("created_at")
    since = request.GET.get("since")

    if since:
        try:
            dt = datetime.datetime.fromisoformat(since)
            if timezone.is_naive(dt):
                dt = timezone.make_aware(dt, timezone.get_default_timezone())
            qs = qs.filter(created_at__gt=dt)
        except Exception:
            pass

    qs = qs.order_by("created_at")[:50]
    data = [_serialize_question(q, request.user) for q in qs]
    return JsonResponse({"questions": data})



def add_question(request, course_id):
    """
    POST /courses/<uuid:course_id>/questions/add/
    Body: question_text
    """
    course = get_object_or_404(Course, id=course_id)
    text = request.POST.get("question_text", "").strip()
    if not text:
        return JsonResponse({"error": "Question text is required."}, status=400)

    q = Question.objects.create(course=course, user=request.user, question_text=text)
    return JsonResponse({"success": True, "question": _serialize_question(q, request.user)})


# -----------------------------------------------------
# LESSON PROGRESS UPDATE (AJAX)
# -----------------------------------------------------
def update_lesson_progress(request):
    """
    AJAX endpoint to update lesson progress:
    - Triggered by 'play', 'pause', 'ended', 'seeked' events.
    - Updates LessonProgress and CourseProgress accordingly.
    """

    lesson_id = request.POST.get('lesson_id')
    action = request.POST.get('action')  # Expected: play, pause, ended, seeked

    if not lesson_id or action not in ['play', 'pause', 'ended', 'seeked']:
        return JsonResponse({'success': False, 'error': 'Invalid data'})

    try:
        lesson = Lesson.objects.get(id=lesson_id)
        progress, _ = LessonProgress.objects.get_or_create(
            user=request.user,
            lesson=lesson,
            defaults={'status': 'not_started'}
        )

        # --- PLAY EVENT ---
        if action == 'play' and progress.status == 'not_started':
            progress.status = 'in_progress'
            progress.save()

            # Update CourseProgress to 'ongoing' if previously 'saved'
            course_progress, _ = CourseProgress.objects.get_or_create(
                user=request.user,
                course=lesson.course
            )
            if course_progress.status == 'saved':
                course_progress.status = 'ongoing'
                course_progress.save()

        # --- ENDED EVENT ---
        elif action == 'ended':
            progress.status = 'completed'
            progress.completed_at = timezone.now()
            progress.save()

            # Update overall course progress
            CourseProgress.update_user_progress(request.user, lesson.course)

        # --- PAUSE or SEEK EVENT ---
        elif action in ['pause', 'seeked']:
            watched = request.POST.get('watched_seconds', 0)
            if watched:
                progress.watched_duration = max(
                    progress.watched_duration,
                    int(float(watched))
                )
                progress.save(update_fields=['watched_duration'])

        return JsonResponse({
            'success': True,
            'next_lesson_id': get_next_lesson_id(lesson)
        })

    except Lesson.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Lesson not found'})


# -----------------------------------------------------
# HELPER FUNCTION
# -----------------------------------------------------
def get_next_lesson_id(current_lesson):
    """
    Returns the next lesson's ID within the same course, or None if last lesson.
    """
    next_lesson = Lesson.objects.filter(
        course=current_lesson.course,
        order__gt=current_lesson.order
    ).order_by('order').first()

    return str(next_lesson.id) if next_lesson else None



def mentors(request):
    # Get unique mentors who created at least one course
    mentors = (
        Course.objects
        .select_related('created_by')
        .values_list('created_by', flat=True)
        .distinct()
    )

    # Fetch full Account objects for these mentors and annotate with their course count
    from accounts.models import Account  # import inside to avoid circular import
    mentors = (
        Account.objects.filter(id__in=mentors)
        .annotate(course_count=Count('created_courses'))
    )

    return render(request, 'student_dashboard/mentors.html', {'mentors': mentors})



def mentor_courses(request, mentor_id):
    mentor = get_object_or_404(Account, id=mentor_id)
    courses = Course.objects.filter(created_by=mentor).order_by('-id')

    return render(request, 'student_dashboard/courses.html', {
        'mentor': mentor,
        'courses': courses
    })



def message(request):
    return render(request,'student_dashboard/message.html') 

def profile(request):
    return render(request,'student_dashboard/profile.html')

def two_step_verification(request):
    return render(request,'student_dashboard/two-step-verification.html') 



# ---------- registeration and login authentication 



# register authentication 
def register_user(request):
    try:
        if request.method != "POST":
            return JsonResponse({"error": "Invalid request method."}, status=405)

        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()
        country = request.POST.get("country", "").strip()
        city = request.POST.get("city", "").strip()
        gender = request.POST.get("gender", "").strip()
        date_of_birth = parse_date(request.POST.get("date_of_birth", ""))
        agree = request.POST.get("agree")

        # ✅ Check for required fields
        if not all([first_name, last_name, country, city, gender, date_of_birth, agree, password]):
            return JsonResponse({"error": "Please fill in all required fields."}, status=400)

        # ✅ Validate email uniqueness
        if Account.objects.filter(email=email).exists():
            return JsonResponse({"error": "An account with this email already exists."}, status=400)

        # ✅ Create user securely
        user = Account.objects.create(
            id=uuid.uuid4(),
            email=email,
            first_name=first_name,
            last_name=last_name,
            country=country,
            city=city,
            gender=gender[0].upper(),
            is_active=True,
        )

        # ✅ Hash and set password
        user.password = make_password(password)
        user.save()

        return JsonResponse({"message": "Account created successfully!"}, status=200)

    except ValidationError as e:
        return JsonResponse({"error": str(e)}, status=400)
    except Exception as e:
        return JsonResponse({"error": f"Unexpected error: {e}"}, status=500)




# Register_admin
def Admin_register(request):
    try:
        if request.method != "POST":
            return JsonResponse({"error": "Invalid request method."}, status=405)

        # Extract fields
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()
        country = request.POST.get("country", "").strip()
        city = request.POST.get("city", "").strip()
        expertise = request.POST.get("expertise", "").strip()
        linkedin = request.POST.get("linkedin", "").strip()
        bio = request.POST.get("bio", "").strip()
        agree = request.POST.get("agree", "").strip()

        # ✅ Required field validation
        if not all([first_name, last_name, email, password, country, city, expertise, linkedin, bio]):
            return JsonResponse({"error": "Please fill in all required fields."}, status=400)

        # ✅ Terms agreement check
        if agree.lower() not in ["on", "true", "yes"]:
            return JsonResponse({"error": "You must agree to the terms and conditions."}, status=400)

        # ✅ Unique email check
        if Account.objects.filter(email=email).exists():
            return JsonResponse({"error": "An account with this email already exists."}, status=400)

        # ✅ Create new account
        user = Account.objects.create(
            id=uuid.uuid4(),
            email=email,
            first_name=first_name,
            last_name=last_name,
            country=country,
            city=city,
            area_of_expertise=expertise,
            linkedin_profile=linkedin,
            bio=bio,
            role='intructor',  # or 'admin' depending on your logic
            is_active=True,
            date_joined=timezone.now(),
        )

        # ✅ Securely set password
        user.password = make_password(password)
        user.save()

        return JsonResponse({"message": "Account created successfully!"}, status=200)

    except ValidationError as e:
        return JsonResponse({"error": str(e)}, status=400)
    except Exception as e:
        return JsonResponse({"error": f"Unexpected error: {e}"}, status=500)
    



# Admin_login:
def Admin_login(request):
    email = request.POST.get("email", "").strip()
    password = request.POST.get("password", "").strip()

    if not email or not password:
        return JsonResponse({"error": "Please enter both email and password."}, status=400)

    user = authenticate(request, email=email, password=password)

    if user is not None:
        if not user.is_active:
            return JsonResponse({"error": "Your account is disabled."}, status=403)

        # ✅ Role check (make sure this matches your model field name)
        if getattr(user, "role", None) != "intructor":
            return JsonResponse({"error": "Access denied. This portal is for instructors only."}, status=403)

        # ✅ Passed all checks → log in
        login(request, user)
        return JsonResponse({
            "message": f"Welcome back, {user.first_name}!",
            "redirect_url": "/Admin_dashboard/",  # or your instructor dashboard URL
        }, status=200)

    # ❌ Authentication failed
    return JsonResponse({"error": "Invalid email or password."}, status=401)





# login authentication
def login_user(request):
    email = request.POST.get("email", "").strip()
    password = request.POST.get("password", "").strip()

    if not email or not password:
        return JsonResponse({"error": "Please enter both email and password."}, status=400)

    user = authenticate(request, email=email, password=password)

    if user is not None:
        if user.is_active:
            login(request, user)
            return JsonResponse({
                "message": f"Welcome back, {user.first_name}!",
                "redirect_url": "/dashboard/",  # change to your preferred page
            }, status=200)
        else:
            return JsonResponse({"error": "Your account is disabled."}, status=403)
    else:
        return JsonResponse({"error": "Invalid email or password."}, status=401)


def logout_view(request):
    """
    Logs out the user and redirects to the login page.
    """
    logout(request)
    return redirect('login')





@login_required
def update_profile_details(request):
    if request.method == "POST":
        user = request.user
        try:
            user.first_name = request.POST.get("first_name", user.first_name)
            user.last_name = request.POST.get("last_name", user.last_name)
            user.phone_number = request.POST.get("phone_number", user.phone_number)
            user.city = request.POST.get("city", user.city)
            user.country = request.POST.get("country", user.country)
            user.bio = request.POST.get("bio", user.bio)
            user.gender = request.POST.get("gender", user.gender)
            user.save()
            return JsonResponse({"success": True, "message": "Profile updated successfully!"})
        except Exception as e:
            print("Error updating profile:", e)
            return JsonResponse({"success": False, "message": "An error occurred while updating profile."})
    return JsonResponse({"success": False, "message": "Invalid request method."})





@login_required
def update_password(request):
    if request.method == "POST":
        user = request.user
        current = request.POST.get("current_password")
        new = request.POST.get("new_password")
        confirm = request.POST.get("confirm_password")

        if not user.check_password(current):
            return JsonResponse({"success": False, "message": "Current password is incorrect."})
        if new != confirm:
            return JsonResponse({"success": False, "message": "New passwords do not match."})
        try:
            validate_password(new, user)
            user.set_password(new)
            user.save()
            update_session_auth_hash(request, user)
            return JsonResponse({"success": True, "message": "Password updated successfully!"})
        except ValidationError as ve:
            return JsonResponse({"success": False, "message": ", ".join(ve.messages)})
        except Exception as e:
            print("Error updating password:", e)
            return JsonResponse({"success": False, "message": "Error updating password."})
    return JsonResponse({"success": False, "message": "Invalid request method."})




@login_required
def update_profile_picture(request):
    if request.method != "POST" or not request.FILES.get("profile_pic"):
        return JsonResponse({"success": False, "message": "No image uploaded."})

    user = request.user
    user.profile_pic = request.FILES["profile_pic"]
    user.save()

    # Return the absolute URL so JS can use it directly
    profile_url = request.build_absolute_uri(user.profile_pic.url)
    return JsonResponse({
        "success": True,
        "message": "Profile picture updated successfully!",
        "profile_url": profile_url
    })



def update_cover_picture(request):
    if request.method != "POST" or not request.FILES.get("cover_pic"):
        return JsonResponse({"success": False, "message": "No image uploaded."})

    user = request.user
    user.cover_pic = request.FILES["cover_pic"]
    user.save()

    # Build the absolute URL that the browser can use
    cover_url = request.build_absolute_uri(user.cover_pic.url)
    return JsonResponse({
        "success": True,
        "message": "Cover photo updated successfully!",
        "cover_url": cover_url
    })



def enroll_course(request):
    if request.method == "POST" and request.user.is_authenticated:
        try:
            data = json.loads(request.body)
            course_id = data.get("course_id")
            reference = data.get("reference")
        except Exception:
            return JsonResponse({"status": "error", "message": "Invalid data."})

        course = Course.objects.filter(id=course_id).first()
        if not course:
            return JsonResponse({"status": "error", "message": "Course not found."})

        # Verify Paystack if paid course
        if reference and course.price > 0:
            url = f"https://api.paystack.co/transaction/verify/{reference}"
            headers = {"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"}
            try:
                resp = requests.get(url, headers=headers, timeout=10)
                resp.raise_for_status()
                data = resp.json().get("data", {})
                if data.get("status") != "success":
                    return JsonResponse({"status": "error", "message": "Payment verification failed."})
            except Exception as e:
                return JsonResponse({"status": "error", "message": f"Payment verification error: {e}"})

        # Create Enrollment and Progress
        Enrollment.objects.get_or_create(user=request.user, course=course)
        CourseProgress.objects.get_or_create(
            user=request.user, course=course, defaults={"status": "saved"}
        )

        redirect_url = reverse("live_class", kwargs={"course_id": course.id})
        return JsonResponse({"status": "success", "redirect_url": redirect_url})

    return JsonResponse({"status": "error", "message": "Invalid request."})




# admin views
def admin_dash(request):
    return render(request,'admin_dashboard/index.html')



def admin_profile(request):
    return render(request,'admin_dashboard/admin_profile.html')



def Admin_courses(request):
    # Only show courses created by the currently logged-in user
    courses = Course.objects.filter(created_by=request.user).order_by('-created_at')

    context = {
        "courses": courses
    }
    return render(request, 'admin_dashboard/courses.html', context)


def create_course_page(request):
    return render(request,'admin_dashboard/create_course.html')




def create_course_api(request):
    if request.method == "POST":
        try:
            course = Course.objects.create(
                name_of_course=request.POST.get('name_of_course'),
                course_type=request.POST.get('course_type'),
                hours_of_lessons=request.POST.get('hours_of_lessons', 0),
                description=request.POST.get('description', ''),
                price=request.POST.get('price', 0),
                is_promoted=request.POST.get('is_promoted') in ['true', 'True', True],
                created_by=request.user,
                promotion_image=request.FILES.get('promotion_image')
            )

            # Lessons
            lessons = []
            for key in request.FILES:
                if key.startswith('lessons'):
                    idx = key.split('[')[1].split(']')[0]
                    title = request.POST.get(f'lessons[{idx}][title]')
                    video = request.FILES.get(f'lessons[{idx}][video]')
                    if title and video:
                        lesson = Lesson.objects.create(course=course, title=title, video=video)
                        lessons.append(lesson)

            course.number_of_lessons = len(lessons)
            course.save()

            return JsonResponse({"success": True, "message": "Course created successfully!", "course_id": str(course.id)})

        except Exception as e:
            print(f"⚠️ Developer error: {e}")
            return JsonResponse({"success": False, "message": "Failed to create course", "error": str(e)})

    return JsonResponse({"success": False, "message": "Invalid request"})




def Admin_notification(request):
    """Display all questions related to admin's courses along with answers."""
    admin_courses = Course.objects.filter(created_by=request.user)

    notifications = (
        Question.objects.filter(course__in=admin_courses)
        .select_related("user", "course")
        .prefetch_related("answers__user")
        .order_by("-created_at")
    )

    return render(
        request,
        "admin_dashboard/notification.html",
        {"notifications": notifications},
    )



def reply_to_question(request, question_id):
    """Admin replies to a user's question."""
    if request.method != "POST":
        return JsonResponse({"status": "error", "message": "Invalid request method."}, status=400)

    reply_text = request.POST.get("reply_message", "").strip()
    if not reply_text:
        return JsonResponse({"status": "error", "message": "Reply cannot be empty."}, status=400)

    question = get_object_or_404(Question, id=question_id)

    # Authorization: Only course owner (admin) can reply
    if question.course.created_by != request.user:
        return JsonResponse({"status": "error", "message": "You are not authorized to reply to this question."}, status=403)

    # Create the answer
    answer = Answer.objects.create(
        question=question,
        user=request.user,
        answer_text=reply_text
    )

    # === Render the reply using the same partial template ===
    reply_html = render_to_string("admin_dashboard/partials/_reply_item.html", {
        "reply": answer
    })

    return JsonResponse({
        "status": "success",
        "message": "Reply sent!",
        "reply_html": reply_html
    })



def notifications_view(request):
    user = request.user  # current logged-in student

    # Get answers to questions posted by this user
    user_answers = Answer.objects.filter(
        question__user=user
    ).select_related("question", "user").order_by('-created_at')

    notifications = []

    # Only ANSWERS go into notifications
    for answer in user_answers:
        notifications.append({
            "id": answer.id,
            "type": "answer",
            "title": "New Answer to Your Question",
            "message": answer.answer_text,
            "question": answer.question.question_text,
            "created_at": answer.created_at,
        })

    # Sort newest → oldest
    notifications = sorted(notifications, key=lambda x: x["created_at"], reverse=True)

    # ---- FILTER: view few / view all ----
    limit = request.GET.get("limit", "all")  # default: show all

    if limit == "few":
        notifications = notifications[:5]

    return render(request, "student_dashboard/notifications.html", {
        "notifications": notifications,
        "limit": limit,
    })



def delete_all_notifications(request):
    """Delete all answer notifications for the current user."""
    user = request.user

    # Delete all answers to this user's questions
    Answer.objects.filter(question__user=user).delete()

    messages.success(request, "All notifications deleted successfully.")
    return redirect("notifications")


def delete_single_notification(request, notification_id):
    """Delete a single answer notification for the current user."""
    user = request.user
    Answer.objects.filter(id=notification_id, question__user=user).delete()
    messages.success(request, "Notification deleted successfully.")
    return redirect("notifications")
