from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import (
    Account,
    Course,
    Lesson,
    LessonProgress,
    CourseProgress,
    Question,
    Answer,
    Enrollment,  # ✅ newly added
)
from django.utils.html import format_html
from django.templatetags.static import static



@admin.register(Account)
class AccountAdmin(ModelAdmin):
    list_display = (
        "profile_thumbnail",  # profile pic   # 👈 new cover pic thumbnail
        "email",
        "username",
        "role",
        "country",
        "city",
        "gender",
        "is_active",
    )
    search_fields = ("email", "username", "first_name", "last_name", "country", "city")
    list_filter = ("gender", "is_active", "is_staff", "country")
    ordering = ("-date_joined",)
    readonly_fields = ("date_joined", "last_login", "profile_preview", "cover_preview")  # 👈 new

    fieldsets = (
        ("Personal Info", {
            "fields": (
                "email",
                "username",
                "first_name",
                "last_name",
                "bio",
                "profile_pic",
                "profile_preview",   # profile pic preview
                  # cover pic preview
            )
        }),
        ("Contact Info", {
            "fields": ("phone_number", "country", "city", "gender")
        }),
        ("Permissions", {
            "fields": ("is_active", "is_staff", "is_superuser")
        }),
        ("Security", {
            "fields": ("password","role", "two_factor_enabled","email_notification","inapp_notification")
        }),
        ("Activity", {
            "fields": ("last_login", "date_joined")
        }),
    )

     # ------------------------------------------------------------------
    #  Profile pic thumbnail (list view)
    # ------------------------------------------------------------------
    def profile_thumbnail(self, obj):
        if obj.profile_pic and obj.profile_pic.name:
            url = obj.profile_pic.url
        else:
            url = static('assets/images/course-placeholder.png')  # <-- your default
        return format_html(
            '<img src="{}" width="50" height="50" '
            'style="border-radius:50%; object-fit:cover;" />',
            url
        )
    profile_thumbnail.short_description = "Profile"

    # ------------------------------------------------------------------
    #  Cover pic thumbnail (list view)
    # ------------------------------------------------------------------
    def cover_thumbnail(self, obj):
        if obj.cover_pic and obj.cover_pic.name:
            url = obj.cover_pic.url
        else:
            url = static('dash_assets/images/thumbs/default-profile.png')  # <-- your default
        return format_html(
            '<img src="{}" width="50" height="50" '
            'style="border-radius:8px; object-fit:cover;" />',
            url
        )
    cover_thumbnail.short_description = "Cover"

    # ------------------------------------------------------------------
    #  Profile pic larger preview (detail form)
    # ------------------------------------------------------------------
    def profile_preview(self, obj):
        if obj.profile_pic and obj.profile_pic.name:
            url = obj.profile_pic.url
            txt = "Profile picture"
        else:
            url = static('assets/images/course-placeholder.png')
            txt = "No profile picture uploaded"
        return format_html(
            '<img src="{}" width="100" height="100" '
            'style="border-radius:8px; object-fit:cover;" /><br>{}',
            url, txt
        )
    profile_preview.short_description = "Profile Preview"

    # ------------------------------------------------------------------
    #  Cover pic larger preview (detail form)
    # ------------------------------------------------------------------
    def cover_preview(self, obj):
        if obj.cover_pic and obj.cover_pic.name:
            url = obj.cover_pic.url
            txt = "Cover picture"
        else:
            url = static('dash_assets/images/thumbs/default-profile.png')
            txt = "No cover uploaded"
        return format_html(
            '<img src="{}" width="200" height="100" '
            'style="border-radius:8px; object-fit:cover;" /><br>{}',
            url, txt
        )
    cover_preview.short_description = "Cover Preview"



# ----------------------
# Course Admin
# ----------------------
@admin.register(Course)
class CourseAdmin(ModelAdmin):
    list_display = (
        "name_of_course",
        "course_type",
        "created_by",
        "number_of_lessons",
        "hours_of_lessons",
        "price",              # ✅ Added here
        "rating",
        "is_promoted",
        "created_at",
    )

    search_fields = ("name_of_course", "description", "created_by__email")
    list_filter = ("course_type", "is_promoted", "created_at")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)

    fieldsets = (
        ("Course Information", {
            "fields": (
                "name_of_course",
                "course_type",
                "created_by",
                "promotion_image",
                "description",
            )
        }),
        ("Course Details", {
            "fields": (
                "number_of_lessons",
                "hours_of_lessons",
                "price",            # ✅ Added here
                "rating",
                "is_promoted",
            )
        }),
        ("Metadata", {
            "fields": ("created_at",)
        }),
    )





# ----------------------
# Enrollment Admin (New)
# ----------------------
@admin.register(Enrollment)
class EnrollmentAdmin(ModelAdmin):
    list_display = ("user", "course", "is_active", "enrolled_at")
    list_filter = ("is_active", "enrolled_at", "course")
    search_fields = ("user__email", "course__name_of_course")
    ordering = ("-enrolled_at",)
    readonly_fields = ("enrolled_at",)
    fieldsets = (
        ("Enrollment Info", {
            "fields": ("user", "course", "is_active", "enrolled_at")
        }),
    )


# ----------------------
# Lesson Admin
# ----------------------
@admin.register(Lesson)
class LessonAdmin(ModelAdmin):
    list_display = ("title", "course", "duration_minutes", "order")
    search_fields = ("title", "course__name_of_course")
    list_filter = ("course",)
    ordering = ("order",)
    fieldsets = (
        ("Lesson Info", {
            "fields": ("course", "title", "video", "duration_minutes", "order")
        }),
    )


# ----------------------
# Lesson Progress Admin
# ----------------------
@admin.register(LessonProgress)
class LessonProgressAdmin(ModelAdmin):
    list_display = ("user", "lesson", "status", "watched_duration", "completed_at")
    list_filter = ("status", "lesson__course")
    search_fields = ("user__email", "lesson__title", "lesson__course__name_of_course")
    ordering = ("-completed_at",)
    fieldsets = (
        ("Lesson Progress Info", {
            "fields": ("user", "lesson", "status", "watched_duration", "completed_at")
        }),
    )


# ----------------------
# Course Progress Admin
# ----------------------
@admin.register(CourseProgress)
class CourseProgressAdmin(ModelAdmin):
    list_display = ("user", "course", "status", "progress_percent", "last_accessed")
    list_filter = ("status", "course")
    search_fields = ("user__email", "course__name_of_course")
    ordering = ("-last_accessed",)
    readonly_fields = ("last_accessed",)
    fieldsets = (
        ("Progress Info", {
            "fields": ("user", "course", "status", "progress_percent", "last_accessed")
        }),
    )


# ----------------------
# Question Admin (Updated)
# ----------------------
@admin.register(Question)
class QuestionAdmin(ModelAdmin):
    list_display = ("question_text", "user", "course", "created_at")
    list_filter = ("course",)
    search_fields = ("question_text", "course__name_of_course", "user__email")
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)
    fieldsets = (
        ("Question Info", {
            "fields": ("course", "user", "question_text", "created_at")
        }),
    )


# ----------------------
# Answer Admin
# ----------------------
@admin.register(Answer)
class AnswerAdmin(ModelAdmin):
    list_display = ("user", "question", "is_correct", "created_at")
    list_filter = ("is_correct", "question__course")
    search_fields = ("user__email", "question__question_text")
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)
    fieldsets = (
        ("Answer Info", {
            "fields": ("user", "question", "answer_text", "is_correct", "created_at")
        }),
    )
