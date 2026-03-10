from django.urls import path, re_path
from django.conf import settings
from django.conf.urls.static import static
from . import views
from django.views.static import serve
from django.views.generic import TemplateView
from django.contrib.auth.decorators import login_required


urlpatterns = [

    # Public pages
    path('', views.home, name="home"),        
    path('home/', views.home, name="home"),  
    path('about_us/', views.about_view, name="about_us"),
    path('courses/', views.courses_view, name='courses'),
    path('blog/', views.blog_view, name='blog'), 
    path('Course/UI/UXDesign/',views.course_details1,name='Course/UI/UXDesign'),
    path('Course/Graphics/Design/',views.course_details2,name='Course/Graphics/Design'),
    path('Course/Photography/',views.course_details3,name='Course/Photography'),
    path('Course/Front_End/Development/',views.course_details4,name='Course/Front_End/Development'),
    path('Course/Back_End/Development/',views.course_details5,name='Course/Back_End/Development'),
    path('Course/App/Development/',views.course_details6,name='Course/App/Development'),
    path('Course/Social_media/content_creation/',views.course_details7,name='Course/Social_media/content_creation'),

    # Authentication pages
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('password_recovery/', views.password_recovery, name='password_recovery'),
    path('reset_password/', views.reset_password, name='reset_password'),

    # Authentication pages for Admin
    path('Admin_registeration_page/', views.Admin_register_view, name='Admin_registeration_page'),
    path('Admin_login/', views.Admin_login_view, name='Admin_login'),
    path('Admin_password_recovery/', views.password_recovery, name='Admin_password_recovery'),
    path('Admin_reset_password/', views.reset_password, name='Admin_reset_password'),



    # Protected Student dashboard pages
    path('dashboard/', login_required(views.dash_page), name='dashboard'),
    path('courses_dash/', login_required(views.courses_dash), name='courses_dash'),
    path('course_details/<uuid:pk>/', login_required(views.course_details), name='course_details'),
    path('live-class/<uuid:course_id>/', login_required(views.live_class), name='live_class'),
    path('mentors/', login_required(views.mentors), name='mentors'),
    path('profile/', login_required(views.profile), name='profile'),
    path('two_step_verification/', login_required(views.two_step_verification), name='two_step_verification'),

    # Register/Login actions
    path("register_user/", views.register_user, name="register_user"),
    path("login_user/", views.login_user, name="login_user"),
    path('logout/', views.logout_view, name='logout'),

    # Admin regiseration/login actions
    path("Admin_register/", views.Admin_register, name="Admin_register"),
    path("Admin_auth_login/", views.Admin_login, name="Admin_auth_login"),
 



    # Lesson progress / questions (protected)
    path('ajax/update-lesson-progress/', login_required(views.update_lesson_progress), name='update_lesson_progress'),
    path("<uuid:course_id>/questions/", login_required(views.course_questions), name="course_questions"),
    path("<uuid:course_id>/questions/add/", login_required(views.add_question), name="add_question"),
    path('mentors/<uuid:mentor_id>/courses/', login_required(views.mentor_courses), name='mentor_courses'),

    path('update_profile/', views.update_profile_details, name='update_profile_details'),
    path('update_password/', views.update_password, name='update_password'),
    path('update_profile-picture/', views.update_profile_picture, name='update_profile_picture'),
    path('update_cover-picture/', views.update_cover_picture, name='update_cover_picture'),
    path("enroll_course/",views.enroll_course, name="enroll_course"),

    # Admin urls
    path('Admin_dashboard/',views.admin_dash,name='Admin_dashboard'),
    path('Admin_courses/',views.Admin_courses,name='Admin_courses'),
    path('create_course_page/',views.create_course_page,name='create_course_page'),
    path('create_course_api/',views.create_course_api,name='create_course_api'),
    path('admin_course_details/<uuid:pk>/',views.admin_course_details, name='admin_course_details'),
    path('courses/delete/<uuid:course_id>/', views.admin_delete_course, name='admin_delete_course'),
    path('admin_profile/',views.admin_profile,name='admin_profile'),
    path('Admin_notification/',views.Admin_notification,name='Admin_notification'),
    path("reply-to-question/<uuid:question_id>/", views.reply_to_question, name="reply_to_question"),
    path("notifications/",views.notifications_view, name="notifications"),
    path(
    "delete_single_notification/<uuid:notification_id>/",
    views.delete_single_notification,
    name="delete_single_notification"
),
    path("notifications/delete-all/", views.delete_all_notifications, name="delete_all_notifications"),

    # Media/Static serving (dev only)
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
]
