import os
import random
from datetime import datetime
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.validators import RegexValidator
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.utils import timezone
from django.contrib.auth.hashers import make_password
from django.utils.translation import gettext_lazy as _
import uuid
from PIL import Image
import uuid
import io
import os
from django.core.files.base import ContentFile


# ---------------------- #
#  File Upload Functions #
# ---------------------- #
def user_profile_upload_path(instance, filename):
    """
    Stores profile pictures in a structured path.
    Example: profile_pics/account_<uuid>/<filename>
    """
    return os.path.join('profile_pics', f"account_{instance.id or 'temp'}", filename)

def user_cover_upload_path(instance, filename):
    """
    Stores cover pictures in a structured path.
    Example: cover_pics/account_<uuid>/<filename>
    """
    return os.path.join('cover_pics', f"account_{instance.id or 'temp'}", filename)


# ---------------------- #
#  Account Manager       #
# ---------------------- #
class AccountManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        """Create and return a regular user"""
        if not email:
            raise ValueError("Users must have an email address")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)

        if password:
            user.set_password(password)
        else:
            # Always hash a default random password even if not provided
            user.set_password(self.make_random_password())

        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Create and return a superuser"""
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if not password:
            raise ValueError("Superusers must have a password")

        user = self.create_user(email, password, **extra_fields)
        return user


# ---------------------- #
#  Gender Choices        #
# ---------------------- #
GENDER_CHOICES = (
    ('M', 'Male'),
    ('F', 'Female'),
    ('O', 'Other'),
)

ROLE = (
    ('student', 'Student'),
    ('instructor','Instructor'),
)


# ---------------------- #
#  Account Model         #
# ---------------------- #
class Account(AbstractBaseUser, PermissionsMixin):
    """Custom User Model for Academy"""
    id = models.UUIDField(primary_key=True, default=None, editable=False)
    email = models.EmailField(_('email address'), unique=True, max_length=100)
    username = models.CharField(_('username'), max_length=20, blank=True, unique=True)
    first_name = models.CharField(_('first name'), max_length=100, blank=True)
    last_name = models.CharField(_('last name'), max_length=100, blank=True)

    phone_number = models.CharField(
        _('phone number'),
        max_length=15,
        blank=True,
        validators=[RegexValidator(r'^\+?1?\d{9,15}$', 'Enter a valid phone number.')],
    )

    country = models.CharField(_('country'), max_length=100, blank=True)
    city = models.CharField(_('city'), max_length=100, blank=True)
    area_of_expertise = models.CharField(_('area of expertise'), max_length=150, blank=True)
    linkedin_profile = models.URLField(_('LinkedIn profile'), max_length=255, blank=True)
    gender = models.CharField(_('gender'), max_length=1, choices=GENDER_CHOICES,default='O')
    role = models.CharField(_('role'), max_length=20, choices=ROLE, default='student')
    two_factor_enabled = models.BooleanField(default=False)
    email_notification = models.BooleanField(default=False)
    inapp_notification = models.BooleanField(default=True)
    bio = models.CharField(_('bio'), max_length=300, blank=True)

    profile_pic = models.ImageField(
        upload_to=user_profile_upload_path,
        blank=True,
        null=True,
        help_text=_("User profile picture")
    )

    cover_pic = models.ImageField(
        upload_to=user_cover_upload_path,
        blank=True,
        null=True,  # you can add a default cover image in your static folder
        help_text=_("User cover picture")
    )

    # System fields
    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(auto_now=True)

    # Access Control
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    objects = AccountManager()

    class Meta:
        verbose_name = "Account"
        verbose_name_plural = "Accounts"
        ordering = ['-date_joined']

    def __str__(self):
        return self.email


    # ---------------------- #
    #  Username Generator    #
    # ---------------------- #
    def generate_username(self):
        """Generates a unique username like 'Aj234@'."""
        import string
        first_initial = (self.first_name[:1].upper() if self.first_name else random.choice(string.ascii_uppercase))
        last_initial = (self.last_name[:1].lower() if self.last_name else random.choice(string.ascii_lowercase))

        for _ in range(10):
            random_number = random.randint(100, 999)
            candidate = f"{first_initial}{last_initial}{random_number}@"
            if not Account.objects.filter(username=candidate).exists():
                self.username = candidate
                return candidate

        # fallback: add timestamp to ensure uniqueness
        self.username = f"{first_initial}{last_initial}{int(datetime.now().timestamp())}@"
        return self.username


    # ---------------------- #
    #  Save Override         #
    # ---------------------- #
    def save(self, *args, **kwargs):
        """
        Ensure secure password hashing and default username generation.
        """
        # Hash plain passwords if provided (safety against raw saves)
        if self.pk and hasattr(self, "_password") and self._password:
            self.password = make_password(self._password)

        # Ensure a unique username exists
        if not self.username:
            self.generate_username()

        # Create UUID if missing (for safety)
        if not self.id:
            self.id = uuid.uuid4()

        super().save(*args, **kwargs)




# --------------------------------------------
# ENROLLMENT: Track course purchases
# --------------------------------------------
class Enrollment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False,blank=True)
    user = models.ForeignKey("accounts.Account", on_delete=models.CASCADE, related_name="enrollments",blank=True)
    course = models.ForeignKey("Course", on_delete=models.CASCADE, related_name="enrollments")
    enrolled_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('user', 'course')

    def __str__(self):
        return f"{self.user.username} enrolled in {self.course.name_of_course}"


# --------------------------------------------
# courses model
class Course(models.Model):
    COURSE_TYPES = [
        ('marketing', 'Marketing'),
        ('development', 'Development'),
        ('design', 'Design'),
        ('photography', 'Photography'),
        ('business', 'Business'),
        ('finance', 'Finance'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course_type = models.CharField(max_length=50, choices=COURSE_TYPES)
    name_of_course = models.CharField(max_length=255)
    created_by = models.ForeignKey("accounts.Account", on_delete=models.CASCADE, related_name="created_courses")
    promotion_image = models.ImageField(upload_to='course_images/', blank=True, null=True)
    number_of_lessons = models.PositiveIntegerField(default=0)
    hours_of_lessons = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0.0)
    description = models.TextField(blank=True, null=True)
    is_promoted = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Price in USD")


    purchased_users = models.ManyToManyField(
        "accounts.Account",
        through="Enrollment",
        related_name="purchased_courses",
        blank=True
    )

    def __str__(self):
        return self.name_of_course

    # --------------------------
    # IMAGE HANDLING METHODS
    # --------------------------
    def optimize_image(self):
        """Resize and optimize promotion image to 130x131px."""
        if not self.promotion_image:
            return

        try:
            # Open image
            img = Image.open(self.promotion_image)

            # Convert mode if needed (e.g. RGBA → RGB)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")

            # Resize
            img = img.resize((500, 504), Image.LANCZOS)

            # Save optimized image to memory
            img_io = io.BytesIO()
            img.save(img_io, format="JPEG", quality=85, optimize=True)
            img_content = ContentFile(img_io.getvalue(), name=self.promotion_image.name)

            # Replace file
            self.promotion_image.save(self.promotion_image.name, img_content, save=False)
        except Exception as e:
            print(f"⚠️ Image optimization failed: {e}")

    def delete_old_image(self):
        """Delete old image from media folder if replaced."""
        if not self.pk:
            return
        try:
            old = Course.objects.get(pk=self.pk)
        except Course.DoesNotExist:
            return
        old_image = old.promotion_image
        new_image = self.promotion_image
        if old_image and old_image != new_image and os.path.isfile(old_image.path):
            os.remove(old_image.path)

    # --------------------------
    # SAVE OVERRIDE
    # --------------------------
    def save(self, *args, **kwargs):
        # Delete old image (if any)
        self.delete_old_image()
        super().save(*args, **kwargs)
        # Optimize new image after saving
        self.optimize_image()
        super().save(update_fields=['promotion_image'])

    # --------------------------
    # PROPERTIES
    # --------------------------
    @property
    def total_questions(self):
        return self.questions.count()

    @property
    def average_rating(self):
        return round(self.rating, 1)

    @property
    def total_lessons(self):
        return self.lessons.count()

class Lesson(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=255)
    video = models.FileField(upload_to='lesson_videos/', blank=True, null=True)
    duration_minutes = models.PositiveIntegerField(default=0)
    order = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.course.name_of_course} - {self.title}"

    class Meta:
        ordering = ['order']


class Question(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="questions")
    user = models.ForeignKey("accounts.Account", on_delete=models.CASCADE, related_name="questions",blank=True,null=True)
    question_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}: {self.question_text[:60]}"



class Answer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers")
    user = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="answers",blank=True,null=True)
    answer_text = models.TextField()
    is_correct = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Answer by {self.user.username} to Q{self.question.id}"


# --------------------------------------------
# New Model for Per-Lesson Tracking
# --------------------------------------------
class LessonProgress(models.Model):
    STATUS_CHOICES = [
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="lesson_progress")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="progress")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started')
    completed_at = models.DateTimeField(blank=True, null=True)
    watched_duration = models.PositiveIntegerField(default=0)  # In seconds

    class Meta:
        unique_together = ('user', 'lesson')

    def __str__(self):
        return f"{self.user.username} - {self.lesson.title} ({self.status})"

    def mark_completed(self):
        """Mark this lesson as completed and update the related course progress."""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
        CourseProgress.update_user_progress(self.user, self.lesson.course)


# --------------------------------------------
# Updated Course Progress (auto syncs with lessons)
# --------------------------------------------
class CourseProgress(models.Model):
    STATUS_CHOICES = [
        ('saved', 'Saved'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('favorite', 'Favorite'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="course_progress")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="progress")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='saved')
    progress_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    last_accessed = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'course')

    def __str__(self):
        return f"{self.user.username} - {self.course.name_of_course} ({self.status})"

    @staticmethod
    def update_user_progress(user, course):
        """Recalculate and update user's course progress based on completed lessons."""
        total_lessons = course.lessons.count()
        if total_lessons == 0:
            return

        completed = LessonProgress.objects.filter(
            user=user,
            lesson__course=course,
            status='completed'
        ).count()

        percent = (completed / total_lessons) * 100

        progress, _ = CourseProgress.objects.get_or_create(user=user, course=course)
        progress.progress_percent = round(percent, 2)
        progress.status = 'completed' if percent == 100 else 'ongoing'
        progress.save()