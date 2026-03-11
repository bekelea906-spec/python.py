#!/usr/bin/env python3
"""
Cafeteria Menu and Feedback System - Complete Single File Django Application
Mekdela Amba University
Run with: python run.py
"""

import os
import sys
import django
from django.conf import settings
from datetime import date, timedelta, datetime
import json
import hashlib
import base64
from gtts import gTTS
import os
import tempfile

# ============================================================================
# CONFIGURATION
# ============================================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Django Settings
settings.configure(
    DEBUG=True,
    SECRET_KEY='django-insecure-cafeteria-system-mekdela-university-2024',
    ALLOWED_HOSTS=['*'],
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[
        'django.middleware.security.SecurityMiddleware',
        'django.contrib.sessions.middleware.SessionMiddleware',
        'django.middleware.common.CommonMiddleware',
        'django.middleware.csrf.CsrfViewMiddleware',
        'django.contrib.auth.middleware.AuthenticationMiddleware',
        'django.contrib.messages.middleware.MessageMiddleware',
        'django.middleware.clickjacking.XFrameOptionsMiddleware',
    ],
    INSTALLED_APPS=[
        'django.contrib.admin',
        'django.contrib.auth',
        'django.contrib.contenttypes',
        'django.contrib.sessions',
        'django.contrib.messages',
        'django.contrib.staticfiles',
        'rest_framework',
        'core',
    ],
    TEMPLATES=[
        {
            'BACKEND': 'django.template.backends.django.DjangoTemplates',
            'DIRS': [os.path.join(BASE_DIR, 'templates')],
            'APP_DIRS': True,
            'OPTIONS': {
                'context_processors': [
                    'django.template.context_processors.debug',
                    'django.template.context_processors.request',
                    'django.contrib.auth.context_processors.auth',
                    'django.contrib.messages.context_processors.messages',
                ],
            },
        },
    ],
    DATABASES={
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': os.path.join(BASE_DIR, 'cafeteria_db.sqlite3'),
        }
    },
    STATIC_URL = '/static/',
    STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')],
    STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles'),
    MEDIA_URL = '/media/',
    MEDIA_ROOT = os.path.join(BASE_DIR, 'media'),
    LOGIN_URL = '/accounts/login/',
    LOGIN_REDIRECT_URL = '/',
    AUTH_USER_MODEL = 'core.UniversityUser',
    AUTHENTICATION_BACKENDS = [
        'django.contrib.auth.backends.ModelBackend',
    ],
    USE_TZ = True,
    TIME_ZONE = 'Africa/Addis_Ababa',
)

# Create necessary directories
os.makedirs(os.path.join(BASE_DIR, 'templates/accounts'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'templates/menu'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'templates/feedback'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'templates/notifications'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'static/css'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'static/js'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'static/audio'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'media/student_photos'), exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'media/menu_items'), exist_ok=True)

django.setup()

# Import models from core app
from core.models import (
    UniversityUser,
    IDScanLog,
    MenuCategory,
    MenuItem,
    DailyMenu,
    Feedback,
    Notification,
    NotificationRead,
)

# Django view/helpers imports (must be after setup)
from django.core.management import execute_from_command_line
from django.urls import path
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.db import IntegrityError
from django.db import models
from django.utils import timezone
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import admin
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import FileSystemStorage

# ============================================================================
# VIEWS - ACCOUNTS
# ============================================================================

def home_view(request):
    return render(request, 'index.html')

def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        university_id = request.POST.get('university_id')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        department = request.POST.get('department')
        year_of_study = request.POST.get('year_of_study')
        
        # ensure unique university ID and username before attempting to create
        if UniversityUser.objects.filter(university_id=university_id).exists():
            messages.error(request, 'University ID already exists')
            return render(request, 'accounts/register.html')
        if UniversityUser.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken')
            return render(request, 'accounts/register.html')
        
        try:
            user = UniversityUser.objects.create_user(
                username=username,
                university_id=university_id,
                password=password,
                first_name=first_name,
                last_name=last_name,
                email=email,
                department=department,
                year_of_study=year_of_study
            )
        except IntegrityError:
            # fallback catch-all in case of race condition or other unique constraint
            messages.error(request, 'Could not register user; please choose a different username or ID.')
            return render(request, 'accounts/register.html')
        
        if 'photo' in request.FILES:
            user.photo = request.FILES['photo']
            user.save()
        
        login(request, user)
        messages.success(request, 'Registration successful!')
        return redirect('home')
    
    return render(request, 'accounts/register.html')

def login_view(request):
    if request.method == 'POST':
        university_id = request.POST.get('university_id')
        password = request.POST.get('password')
        
        try:
            user = UniversityUser.objects.get(university_id=university_id)
            if user.check_password(password):
                login(request, user)
                messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
                return redirect('home')
            else:
                messages.error(request, 'Invalid password')
        except UniversityUser.DoesNotExist:
            messages.error(request, 'University ID not found')
        
        return render(request, 'accounts/login.html')
    
    return render(request, 'accounts/login.html')

def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out')
    return redirect('home')

@login_required
def profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.department = request.POST.get('department', user.department)
        user.year_of_study = request.POST.get('year_of_study', user.year_of_study)
        
        if 'photo' in request.FILES:
            user.photo = request.FILES['photo']
        
        user.save()
        messages.success(request, 'Profile updated successfully')
        return redirect('profile')
    
    return render(request, 'accounts/profile.html', {'user': request.user})

@csrf_exempt
def scan_id_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            university_id = data.get('university_id')
            meal_type = data.get('meal_type', 'lunch')
            
            try:
                user = UniversityUser.objects.get(university_id=university_id)
            except UniversityUser.DoesNotExist:
                return JsonResponse({'success': False, 'message': 'User not found'})
            
            allowed, message = user.can_scan_id()
            if not allowed:
                return JsonResponse({'success': False, 'message': message})
            
            today_menu = DailyMenu.objects.filter(date=date.today()).first()
            
            scan_log = IDScanLog.objects.create(
                user=user,
                meal_type=meal_type,
                is_successful=True
            )
            
            announcement_text = scan_log.generate_announcement()
            scan_log.audio_announcement = announcement_text
            scan_log.save()
            
            # Generate audio file
            tts = gTTS(text=announcement_text, lang='en')
            audio_file = f"scan_{scan_log.id}.mp3"
            audio_path = os.path.join(BASE_DIR, 'static', 'audio', audio_file)
            tts.save(audio_path)
            
            user.record_scan()
            
            response_data = {
                'success': True,
                'message': 'Scan successful',
                'user_name': user.get_full_name() or user.username,
                'meal_type': meal_type,
                'audio_url': f"/static/audio/{audio_file}",
                'scan_count': user.scan_count_today,
                'menu': {
                    'normal': [{'id': m.id, 'name': m.name} for m in today_menu.normal_meals.all()] if today_menu else [],
                    'special': [{'id': m.id, 'name': m.name} for m in today_menu.special_meals.all()] if today_menu else [],
                    'non_special': [{'id': m.id, 'name': m.name} for m in today_menu.non_special_meals.all()] if today_menu else []
                } if today_menu else None
            }
            
            return JsonResponse(response_data)
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid method'})

# ============================================================================
# VIEWS - MENU
# ============================================================================

@login_required
def menu_list_view(request):
    today = date.today()
    
    breakfast = DailyMenu.objects.filter(date=today, meal_type='breakfast', is_published=True).first()
    lunch = DailyMenu.objects.filter(date=today, meal_type='lunch', is_published=True).first()
    dinner = DailyMenu.objects.filter(date=today, meal_type='dinner', is_published=True).first()
    
    context = {
        'breakfast': breakfast,
        'lunch': lunch,
        'dinner': dinner,
        'today': today
    }
    
    return render(request, 'menu/menu_list.html', context)

@staff_member_required
def manage_menu_view(request):
    if request.method == 'POST':
        date_str = request.POST.get('date')
        meal_type = request.POST.get('meal_type')
        normal_meals = request.POST.getlist('normal_meals')
        special_meals = request.POST.getlist('special_meals')
        non_special_meals = request.POST.getlist('non_special_meals')
        
        menu, created = DailyMenu.objects.update_or_create(
            date=date_str,
            meal_type=meal_type,
            defaults={'is_published': True}
        )
        
        menu.normal_meals.set(normal_meals)
        menu.special_meals.set(special_meals)
        menu.non_special_meals.set(non_special_meals)
        
        messages.success(request, 'Menu updated successfully')
        return redirect('manage_menu')
    
    menu_items = MenuItem.objects.filter(is_available=True)
    categories = MenuCategory.objects.all()
    
    today = date.today()
    week_menus = DailyMenu.objects.filter(
        date__range=[today, today + timedelta(days=7)]
    ).order_by('date', 'meal_type')
    
    context = {
        'menu_items': menu_items,
        'categories': categories,
        'week_menus': week_menus
    }
    
    return render(request, 'menu/menu_form.html', context)

@staff_member_required
def add_menu_item_view(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        category_id = request.POST.get('category')
        description = request.POST.get('description')
        price = request.POST.get('price')
        preparation_time = request.POST.get('preparation_time')
        
        category = MenuCategory.objects.get(id=category_id)
        
        menu_item = MenuItem.objects.create(
            name=name,
            category=category,
            description=description,
            price=price if price else None,
            preparation_time=preparation_time if preparation_time else None
        )
        
        if 'image' in request.FILES:
            menu_item.image = request.FILES['image']
            menu_item.save()
        
        messages.success(request, 'Menu item added successfully')
        return redirect('manage_menu')
    
    categories = MenuCategory.objects.all()
    return render(request, 'menu/add_item.html', {'categories': categories})

def menu_api(request, date_str=None):
    if date_str:
        menu_date = date.fromisoformat(date_str)
    else:
        menu_date = date.today()
    
    menus = DailyMenu.objects.filter(date=menu_date, is_published=True)
    
    data = []
    for menu in menus:
        data.append({
            'id': menu.id,
            'meal_type': menu.meal_type,
            'meal_type_display': menu.get_meal_type_display(),
            'normal_meals': [{'id': m.id, 'name': m.name} for m in menu.normal_meals.all()],
            'special_meals': [{'id': m.id, 'name': m.name} for m in menu.special_meals.all()],
            'non_special_meals': [{'id': m.id, 'name': m.name} for m in menu.non_special_meals.all()],
        })
    
    return JsonResponse(data, safe=False)

# ============================================================================
# VIEWS - FEEDBACK
# ============================================================================

@login_required
def submit_feedback_view(request):
    if request.method == 'POST':
        menu_id = request.POST.get('menu_id')
        rating = request.POST.get('rating')
        comment = request.POST.get('comment')
        is_anonymous = request.POST.get('is_anonymous') == 'on'
        
        menu = DailyMenu.objects.filter(id=menu_id).first() if menu_id else None
        
        Feedback.objects.create(
            user=None if is_anonymous else request.user,
            is_anonymous=is_anonymous,
            menu=menu,
            rating=rating,
            comment=comment
        )
        
        messages.success(request, 'Thank you for your feedback!')
        return redirect('feedback_list')
    
    today = date.today()
    menus = DailyMenu.objects.filter(date=today, is_published=True)
    
    return render(request, 'feedback/feedback_form.html', {'menus': menus})

@login_required
def feedback_list_view(request):
    if request.user.is_staff:
        feedbacks = Feedback.objects.all().order_by('-created_at')
    else:
        feedbacks = Feedback.objects.all().order_by('-created_at')[:50]
    
    # Calculate stats
    today_feedback = Feedback.objects.filter(created_at__date=date.today())
    avg_rating = today_feedback.aggregate(models.Avg('rating'))['rating__avg'] or 0
    total_feedback = today_feedback.count()
    
    rating_distribution = {}
    for i in range(1, 6):
        rating_distribution[str(i)] = today_feedback.filter(rating=i).count()
    
    context = {
        'feedbacks': feedbacks,
        'stats': {
            'average_rating': avg_rating,
            'total_feedback': total_feedback,
            'rating_distribution': rating_distribution
        },
        'is_staff': request.user.is_staff
    }
    
    return render(request, 'feedback/feedback_list.html', context)

@staff_member_required
def respond_feedback_view(request, feedback_id):
    if request.method == 'POST':
        feedback = Feedback.objects.get(id=feedback_id)
        response_text = request.POST.get('response')
        
        feedback.admin_response = response_text
        feedback.is_responded = True
        feedback.response_date = timezone.now()
        feedback.save()
        
        messages.success(request, 'Response submitted successfully')
        return redirect('feedback_list')
    
    feedback = Feedback.objects.get(id=feedback_id)
    return render(request, 'feedback/respond.html', {'feedback': feedback})

@staff_member_required
def export_feedback_view(request):
    import csv
    from django.http import HttpResponse
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="feedback_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Date', 'User', 'Rating', 'Comment', 'Admin Response', 'Is Responded'])
    
    feedbacks = Feedback.objects.all().order_by('-created_at')
    for fb in feedbacks:
        writer.writerow([
            fb.created_at.date(),
            'Anonymous' if fb.is_anonymous else fb.user.username if fb.user else 'Unknown',
            fb.rating,
            fb.comment,
            fb.admin_response or '',
            'Yes' if fb.is_responded else 'No'
        ])
    
    return response

def feedback_api(request):
    if request.method == 'GET':
        feedbacks = Feedback.objects.all().order_by('-created_at')[:100]
        data = []
        for fb in feedbacks:
            data.append({
                'id': fb.id,
                'user_name': 'Anonymous' if fb.is_anonymous else (fb.user.get_full_name() or fb.user.username) if fb.user else 'Unknown',
                'rating': fb.rating,
                'comment': fb.comment,
                'created_at': fb.created_at.isoformat(),
                'is_responded': fb.is_responded,
                'admin_response': fb.admin_response
            })
        return JsonResponse(data, safe=False)
    
    elif request.method == 'POST':
        data = json.loads(request.body)
        
        user = None if data.get('is_anonymous') else (request.user if request.user.is_authenticated else None)
        menu = DailyMenu.objects.filter(id=data.get('menu_id')).first() if data.get('menu_id') else None
        
        feedback = Feedback.objects.create(
            user=user,
            is_anonymous=data.get('is_anonymous', False),
            menu=menu,
            rating=data['rating'],
            comment=data['comment']
        )
        
        return JsonResponse({'success': True, 'id': feedback.id})

def feedback_stats_api(request):
    days = int(request.GET.get('days', 7))
    start_date = date.today() - timedelta(days=days)
    
    stats = []
    for i in range(days):
        current_date = start_date + timedelta(days=i)
        day_feedback = Feedback.objects.filter(created_at__date=current_date)
        
        if day_feedback.exists():
            avg_rating = day_feedback.aggregate(models.Avg('rating'))['rating__avg']
            total = day_feedback.count()
            
            distribution = {}
            for r in range(1, 6):
                distribution[str(r)] = day_feedback.filter(rating=r).count()
            
            stats.append({
                'date': current_date.isoformat(),
                'average_rating': float(avg_rating),
                'total_feedback': total,
                'rating_distribution': distribution
            })
    
    return JsonResponse(stats, safe=False)

# ============================================================================
# VIEWS - NOTIFICATIONS
# ============================================================================

@login_required
def notification_list_view(request):
    now = timezone.now()
    notifications = Notification.objects.filter(
        is_active=True
    ).filter(
        models.Q(scheduled_for__isnull=True) | models.Q(scheduled_for__lte=now)
    ).filter(
        models.Q(expires_at__isnull=True) | models.Q(expires_at__gte=now)
    ).order_by('-created_at')
    
    if not request.user.is_staff:
        # SQLite's JSONField doesn't support the ``contains`` lookup, so
        # perform department filtering in Python after fetching the base set.
        notifications = list(notifications)  # evaluate queryset
        def visible(n):
            return n.is_public or request.user.department in (n.target_departments or [])
        notifications = [n for n in notifications if visible(n)]
    else:
        # for staff, keep queryset as-is (they see all)
        notifications = list(notifications)
    
    read_notifications = NotificationRead.objects.filter(
        user=request.user
    ).values_list('notification_id', flat=True)
    
    context = {
        'notifications': notifications,
        'read_notifications': list(read_notifications)
    }
    
    return render(request, 'notifications/notifications.html', context)

@login_required
def mark_notification_read(request, notification_id):
    notification = Notification.objects.get(id=notification_id)
    
    NotificationRead.objects.get_or_create(
        notification=notification,
        user=request.user
    )
    
    return JsonResponse({'success': True})

@staff_member_required
def create_notification_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        message = request.POST.get('message')
        notification_type = request.POST.get('notification_type')
        scheduled_for = request.POST.get('scheduled_for')
        expires_at = request.POST.get('expires_at')
        is_public = request.POST.get('is_public') == 'on'
        target_departments = request.POST.getlist('target_departments')
        
        notification = Notification.objects.create(
            title=title,
            message=message,
            notification_type=notification_type,
            created_by=request.user,
            scheduled_for=scheduled_for if scheduled_for else None,
            expires_at=expires_at if expires_at else None,
            is_public=is_public,
            target_departments=target_departments
        )
        
        if 'image' in request.FILES:
            notification.image = request.FILES['image']
            notification.save()
        
        messages.success(request, 'Notification created successfully')
        return redirect('notification_list')
    
    return render(request, 'notifications/create.html')

def notifications_api(request):
    now = timezone.now()
    notifications = Notification.objects.filter(
        is_active=True
    ).filter(
        models.Q(scheduled_for__isnull=True) | models.Q(scheduled_for__lte=now)
    ).filter(
        models.Q(expires_at__isnull=True) | models.Q(expires_at__gte=now)
    ).order_by('-created_at')[:10]
    
    data = []
    for notification in notifications:
        is_read = False
        if request.user.is_authenticated:
            is_read = NotificationRead.objects.filter(
                notification=notification,
                user=request.user
            ).exists()
        
        data.append({
            'id': notification.id,
            'title': notification.title,
            'message': notification.message,
            'type': notification.notification_type,
            'created_at': notification.created_at.isoformat(),
            'is_read': is_read
        })
    
    return JsonResponse(data, safe=False)

# ============================================================================
# URLS
# ============================================================================

from django.urls import path, include
from django.conf.urls.static import static
from django.contrib import admin

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Home
    path('', home_view, name='home'),
    
    # Accounts
    path('accounts/register/', register_view, name='register'),
    path('accounts/login/', login_view, name='login'),
    path('accounts/logout/', logout_view, name='logout'),
    path('accounts/profile/', profile_view, name='profile'),
    path('accounts/api/scan/', scan_id_api, name='scan_api'),
    
    # Menu
    path('menu/', menu_list_view, name='menu_list'),
    path('menu/manage/', manage_menu_view, name='manage_menu'),
    path('menu/add-item/', add_menu_item_view, name='add_menu_item'),
    path('menu/api/', menu_api, name='menu_api'),
    path('menu/api/<str:date_str>/', menu_api, name='menu_api_date'),
    
    # Feedback
    path('feedback/submit/', submit_feedback_view, name='submit_feedback'),
    path('feedback/list/', feedback_list_view, name='feedback_list'),
    path('feedback/respond/<int:feedback_id>/', respond_feedback_view, name='respond_feedback'),
    path('feedback/export/', export_feedback_view, name='export_feedback'),
    path('feedback/api/', feedback_api, name='feedback_api'),
    path('feedback/api/stats/', feedback_stats_api, name='feedback_stats_api'),
    
    # Notifications
    path('notifications/', notification_list_view, name='notification_list'),
    path('notifications/create/', create_notification_view, name='create_notification'),
    path('notifications/mark-read/<int:notification_id>/', mark_notification_read, name='mark_notification_read'),
    path('notifications/api/', notifications_api, name='notifications_api'),
]

# Serve media files in development
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# ============================================================================
# TEMPLATES (Embedded as strings)
# ============================================================================

# base.html
BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}MAU Cafeteria{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <style>
        :root {
            --primary-color: #0d6efd;
            --secondary-color: #6c757d;
            --success-color: #198754;
        }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #f8f9fa;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
        }
        .navbar {
            box-shadow: 0 2px 4px rgba(0,0,0,.1);
        }
        .navbar-brand {
            font-weight: bold;
            font-size: 1.5rem;
        }
        .card {
            border: none;
            border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0,0,0,.1);
            transition: transform 0.3s ease;
        }
        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 4px 8px rgba(0,0,0,.15);
        }
        .btn {
            border-radius: 5px;
            padding: 10px 20px;
            font-weight: 500;
            transition: all 0.3s ease;
        }
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 2px 4px rgba(0,0,0,.2);
        }
        .rating .fas.fa-star, .rating .far.fa-star {
            font-size: 1.2rem;
        }
        .progress {
            height: 10px;
            border-radius: 5px;
        }
        footer {
            margin-top: auto;
            background: white;
            box-shadow: 0 -2px 4px rgba(0,0,0,.05);
        }
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .fade-in {
            animation: fadeIn 0.5s ease;
        }
    </style>
    {% block extra_css %}{% endblock %}
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
        <div class="container">
            <a class="navbar-brand" href="{% url 'home' %}">
                <i class="fas fa-utensils"></i> MAU Cafeteria
            </a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">
                <span class="navbar-toggler-icon"></span>
            </button>
            <div class="collapse navbar-collapse" id="navbarNav">
                <ul class="navbar-nav me-auto">
                    <li class="nav-item">
                        <a class="nav-link" href="{% url 'menu_list' %}">
                            <i class="fas fa-book-open"></i> Today's Menu
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="{% url 'feedback_list' %}">
                            <i class="fas fa-comments"></i> Feedback
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="{% url 'notification_list' %}">
                            <i class="fas fa-bell"></i> Notifications
                        </a>
                    </li>
                    {% if user.is_staff %}
                    <li class="nav-item dropdown">
                        <a class="nav-link dropdown-toggle" href="#" id="adminDropdown" role="button" data-bs-toggle="dropdown">
                            <i class="fas fa-cog"></i> Admin
                        </a>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="{% url 'manage_menu' %}">Manage Menu</a></li>
                            <li><a class="dropdown-item" href="{% url 'create_notification' %}">Create Notification</a></li>
                            <li><a class="dropdown-item" href="{% url 'export_feedback' %}">Export Feedback</a></li>
                        </ul>
                    </li>
                    {% endif %}
                </ul>
                <ul class="navbar-nav">
                    {% if user.is_authenticated %}
                    <li class="nav-item dropdown">
                        <a class="nav-link dropdown-toggle" href="#" id="userDropdown" role="button" data-bs-toggle="dropdown">
                            <i class="fas fa-user"></i> {{ user.get_full_name|default:user.username }}
                        </a>
                        <ul class="dropdown-menu dropdown-menu-end">
                            <li><a class="dropdown-item" href="{% url 'profile' %}">Profile</a></li>
                            <li><hr class="dropdown-divider"></li>
                            <li><a class="dropdown-item" href="{% url 'logout' %}">Logout</a></li>
                        </ul>
                    </li>
                    {% else %}
                    <li class="nav-item">
                        <a class="nav-link" href="{% url 'login' %}">Login</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="{% url 'register' %}">Register</a>
                    </li>
                    {% endif %}
                </ul>
            </div>
        </div>
    </nav>

    <main class="container my-4">
        {% if messages %}
            {% for message in messages %}
                <div class="alert alert-{{ message.tags }} alert-dismissible fade show" role="alert">
                    {{ message }}
                    <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                </div>
            {% endfor %}
        {% endif %}
        
        {% block content %}
        {% endblock %}
    </main>

    <footer class="bg-light text-center text-lg-start mt-5">
        <div class="text-center p-3" style="background-color: rgba(0,0,0,0.05);">
            &copy; 2024 Mekdela Amba University - Cafeteria Menu and Feedback System
        </div>
    </footer>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <script>
        // Auto-hide alerts
        setTimeout(function() {
            document.querySelectorAll('.alert').forEach(function(alert) {
                alert.style.transition = 'opacity 0.5s';
                alert.style.opacity = '0';
                setTimeout(function() { alert.remove(); }, 500);
            });
        }, 5000);
        
        // Add fade-in to cards
        document.addEventListener('DOMContentLoaded', function() {
            document.querySelectorAll('.card').forEach(function(card, index) {
                card.style.animation = `fadeIn 0.5s ease ${index * 0.1}s forwards`;
                card.style.opacity = '0';
            });
        });
        
        // Format date function
        function formatDate(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric', month: 'long', day: 'numeric',
                hour: '2-digit', minute: '2-digit'
            });
        }
        
        // Play audio function
        function playAnnouncement(audioUrl) {
            new Audio(audioUrl).play().catch(e => console.log('Audio play failed:', e));
        }
        
        // CSRF token
        function getCsrfToken() {
            return document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
        }
    </script>
    {% block extra_js %}{% endblock %}
</body>
</html>
"""

# index.html
INDEX_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row">
    <div class="col-md-12 text-center mb-5">
        <h1 class="display-4">Welcome to MAU Cafeteria System</h1>
        <p class="lead">Mekdela Amba University - Digital Cafeteria Management</p>
    </div>
</div>

<div class="row">
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <div class="card-body text-center">
                <i class="fas fa-book-open fa-3x text-primary mb-3"></i>
                <h5 class="card-title">Today's Menu</h5>
                <p class="card-text">View daily cafeteria menus including normal, special, and non-special meals.</p>
                <a href="{% url 'menu_list' %}" class="btn btn-primary">View Menu</a>
            </div>
        </div>
    </div>
    
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <div class="card-body text-center">
                <i class="fas fa-star fa-3x text-warning mb-3"></i>
                <h5 class="card-title">Rate & Feedback</h5>
                <p class="card-text">Share your experience and help us improve our service quality.</p>
                <a href="{% url 'submit_feedback' %}" class="btn btn-warning">Give Feedback</a>
            </div>
        </div>
    </div>
    
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <div class="card-body text-center">
                <i class="fas fa-id-card fa-3x text-success mb-3"></i>
                <h5 class="card-title">ID Scan</h5>
                <p class="card-text">Quick ID verification with audio confirmation for meal access.</p>
                {% if user.is_authenticated %}
                <button class="btn btn-success" onclick="simulateScan()">Scan ID</button>
                {% else %}
                <a href="{% url 'login' %}" class="btn btn-success">Login to Scan</a>
                {% endif %}
            </div>
        </div>
    </div>
</div>

<div class="row mt-4">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header bg-info text-white">
                <h5 class="mb-0"><i class="fas fa-bell"></i> Latest Notifications</h5>
            </div>
            <div class="card-body" id="latest-notifications">
                <div class="text-center">
                    <div class="spinner-border text-primary" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="col-md-6">
        <div class="card">
            <div class="card-header bg-success text-white">
                <h5 class="mb-0"><i class="fas fa-chart-bar"></i> Today's Feedback Stats</h5>
            </div>
            <div class="card-body" id="feedback-stats">
                <div class="text-center">
                    <div class="spinner-border text-success" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>

<script>
function simulateScan() {
    const universityId = prompt("Enter your University ID:");
    if (universityId) {
        fetch('/accounts/api/scan/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': '{{ csrf_token }}'
            },
            body: JSON.stringify({
                university_id: universityId,
                meal_type: 'lunch'
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Scan successful! ' + data.message);
                if (data.audio_url) {
                    playAnnouncement(data.audio_url);
                }
            } else {
                alert('Scan failed: ' + data.message);
            }
        });
    }
}

// Load latest notifications
fetch('/notifications/api/')
    .then(response => response.json())
    .then(data => {
        const container = document.getElementById('latest-notifications');
        if (data.length > 0) {
            let html = '<div class="list-group">';
            data.slice(0, 3).forEach(notification => {
                html += `
                    <div class="list-group-item">
                        <h6 class="mb-1">${notification.title}</h6>
                        <p class="mb-1 small">${notification.message.substring(0, 100)}...</p>
                        <small class="text-muted">${new Date(notification.created_at).toLocaleDateString()}</small>
                    </div>
                `;
            });
            html += '</div>';
            container.innerHTML = html;
        } else {
            container.innerHTML = '<p class="text-center text-muted">No notifications</p>';
        }
    });

// Load feedback stats
fetch('/feedback/api/stats/')
    .then(response => response.json())
    .then(data => {
        const container = document.getElementById('feedback-stats');
        if (data.length > 0) {
            const today = data[data.length - 1];
            let html = `
                <div class="row text-center">
                    <div class="col-6">
                        <h3>${today.average_rating.toFixed(1)}</h3>
                        <p>Average Rating</p>
                    </div>
                    <div class="col-6">
                        <h3>${today.total_feedback}</h3>
                        <p>Total Feedback</p>
                    </div>
                </div>
                <div class="mt-3">
                    <h6>Rating Distribution:</h6>
            `;
            for (let i = 5; i >= 1; i--) {
                const count = today.rating_distribution[i.toString()] || 0;
                const percentage = today.total_feedback > 0 ? (count / today.total_feedback * 100) : 0;
                html += `
                    <div class="mb-2">
                        <div class="d-flex justify-content-between">
                            <span>${i} Star</span>
                            <span>${count}</span>
                        </div>
                        <div class="progress">
                            <div class="progress-bar bg-warning" style="width: ${percentage}%"></div>
                        </div>
                    </div>
                `;
            }
            html += '</div>';
            container.innerHTML = html;
        } else {
            container.innerHTML = '<p class="text-center text-muted">No feedback data</p>';
        }
    });
</script>
{% endblock %}
"""

# Login template
LOGIN_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <h4 class="mb-0"><i class="fas fa-sign-in-alt"></i> Login</h4>
            </div>
            <div class="card-body">
                <form method="post">
                    {% csrf_token %}
                    
                    <div class="mb-3">
                        <label for="university_id" class="form-label">University ID</label>
                        <input type="text" class="form-control" id="university_id" name="university_id" required>
                    </div>
                    
                    <div class="mb-3">
                        <label for="password" class="form-label">Password</label>
                        <input type="password" class="form-control" id="password" name="password" required>
                    </div>
                    
                    <button type="submit" class="btn btn-primary w-100">Login</button>
                </form>
                
                <hr>
                
                <p class="text-center mb-0">
                    Don't have an account? <a href="{% url 'register' %}">Register here</a>
                </p>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# Register template
REGISTER_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header bg-success text-white">
                <h4 class="mb-0"><i class="fas fa-user-plus"></i> Student Registration</h4>
            </div>
            <div class="card-body">
                <form method="post" enctype="multipart/form-data">
                    {% csrf_token %}
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="username" class="form-label">Username</label>
                            <input type="text" class="form-control" id="username" name="username" required>
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="university_id" class="form-label">University ID</label>
                            <input type="text" class="form-control" id="university_id" name="university_id" required>
                        </div>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="first_name" class="form-label">First Name</label>
                            <input type="text" class="form-control" id="first_name" name="first_name" required>
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="last_name" class="form-label">Last Name</label>
                            <input type="text" class="form-control" id="last_name" name="last_name" required>
                        </div>
                    </div>
                    
                    <div class="mb-3">
                        <label for="email" class="form-label">Email</label>
                        <input type="email" class="form-control" id="email" name="email" required>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="department" class="form-label">Department</label>
                            <select class="form-control" id="department" name="department" required>
                                <option value="">Select Department</option>
                                <option value="CS">Computer Science</option>
                                <option value="IT">Information Technology</option>
                                <option value="SWE">Software Engineering</option>
                                <option value="Other">Other</option>
                            </select>
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="year_of_study" class="form-label">Year of Study</label>
                            <input type="number" class="form-control" id="year_of_study" name="year_of_study" min="1" max="5" required>
                        </div>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="password" class="form-label">Password</label>
                            <input type="password" class="form-control" id="password" name="password" required>
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="photo" class="form-label">Profile Photo</label>
                            <input type="file" class="form-control" id="photo" name="photo" accept="image/*">
                        </div>
                    </div>
                    
                    <button type="submit" class="btn btn-success w-100">Register</button>
                </form>
                
                <hr>
                
                <p class="text-center mb-0">
                    Already have an account? <a href="{% url 'login' %}">Login here</a>
                </p>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# Profile template
PROFILE_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <h4 class="mb-0"><i class="fas fa-user"></i> My Profile</h4>
            </div>
            <div class="card-body">
                <div class="row mb-4">
                    <div class="col-md-4 text-center">
                        {% if user.photo %}
                            <img src="{{ user.photo.url }}" class="img-fluid rounded-circle mb-3" style="max-width: 150px;">
                        {% else %}
                            <i class="fas fa-user-circle fa-5x text-secondary mb-3"></i>
                        {% endif %}
                    </div>
                    <div class="col-md-8">
                        <h5>{{ user.get_full_name|default:user.username }}</h5>
                        <p class="text-muted">University ID: {{ user.university_id }}</p>
                        <p>Department: {{ user.department }}</p>
                        <p>Year: {{ user.year_of_study }}</p>
                        <p>Email: {{ user.email }}</p>
                        <p>Scans Today: {{ user.scan_count_today }}/3</p>
                        <p>Last Scan: {{ user.last_scan_time|timesince|default:"Never" }} ago</p>
                    </div>
                </div>
                
                <hr>
                
                <h5 class="mb-3">Update Profile</h5>
                <form method="post" enctype="multipart/form-data">
                    {% csrf_token %}
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="first_name" class="form-label">First Name</label>
                            <input type="text" class="form-control" id="first_name" name="first_name" value="{{ user.first_name }}">
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="last_name" class="form-label">Last Name</label>
                            <input type="text" class="form-control" id="last_name" name="last_name" value="{{ user.last_name }}">
                        </div>
                    </div>
                    
                    <div class="mb-3">
                        <label for="email" class="form-label">Email</label>
                        <input type="email" class="form-control" id="email" name="email" value="{{ user.email }}">
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="department" class="form-label">Department</label>
                            <select class="form-control" id="department" name="department">
                                <option value="CS" {% if user.department == 'CS' %}selected{% endif %}>Computer Science</option>
                                <option value="IT" {% if user.department == 'IT' %}selected{% endif %}>Information Technology</option>
                                <option value="SWE" {% if user.department == 'SWE' %}selected{% endif %}>Software Engineering</option>
                                <option value="Other" {% if user.department == 'Other' %}selected{% endif %}>Other</option>
                            </select>
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="year_of_study" class="form-label">Year of Study</label>
                            <input type="number" class="form-control" id="year_of_study" name="year_of_study" value="{{ user.year_of_study }}" min="1" max="5">
                        </div>
                    </div>
                    
                    <div class="mb-3">
                        <label for="photo" class="form-label">New Profile Photo</label>
                        <input type="file" class="form-control" id="photo" name="photo" accept="image/*">
                    </div>
                    
                    <button type="submit" class="btn btn-primary">Update Profile</button>
                </form>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# Menu list template
MENU_LIST_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row mb-4">
    <div class="col-12">
        <h2><i class="fas fa-book-open"></i> Today's Menu - {{ today|date:"F d, Y" }}</h2>
    </div>
</div>

<div class="row">
    <!-- Breakfast -->
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <div class="card-header bg-warning text-dark">
                <h5 class="mb-0"><i class="fas fa-sun"></i> Breakfast</h5>
            </div>
            <div class="card-body">
                {% if breakfast %}
                    <h6 class="text-success">Normal Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in breakfast.normal_meals.all %}
                            <li><i class="fas fa-check-circle text-success"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No normal meals</li>
                        {% endfor %}
                    </ul>
                    
                    <h6 class="text-primary">Special Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in breakfast.special_meals.all %}
                            <li><i class="fas fa-star text-warning"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No special meals</li>
                        {% endfor %}
                    </ul>
                    
                    <h6 class="text-secondary">Non-Special Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in breakfast.non_special_meals.all %}
                            <li><i class="fas fa-utensils"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No non-special meals</li>
                        {% endfor %}
                    </ul>
                {% else %}
                    <p class="text-muted text-center">Menu not available</p>
                {% endif %}
            </div>
        </div>
    </div>
    
    <!-- Lunch -->
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <div class="card-header bg-success text-white">
                <h5 class="mb-0"><i class="fas fa-cloud-sun"></i> Lunch</h5>
            </div>
            <div class="card-body">
                {% if lunch %}
                    <h6 class="text-success">Normal Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in lunch.normal_meals.all %}
                            <li><i class="fas fa-check-circle text-success"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No normal meals</li>
                        {% endfor %}
                    </ul>
                    
                    <h6 class="text-primary">Special Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in lunch.special_meals.all %}
                            <li><i class="fas fa-star text-warning"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No special meals</li>
                        {% endfor %}
                    </ul>
                    
                    <h6 class="text-secondary">Non-Special Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in lunch.non_special_meals.all %}
                            <li><i class="fas fa-utensils"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No non-special meals</li>
                        {% endfor %}
                    </ul>
                {% else %}
                    <p class="text-muted text-center">Menu not available</p>
                {% endif %}
            </div>
        </div>
    </div>
    
    <!-- Dinner -->
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <div class="card-header bg-info text-white">
                <h5 class="mb-0"><i class="fas fa-moon"></i> Dinner</h5>
            </div>
            <div class="card-body">
                {% if dinner %}
                    <h6 class="text-success">Normal Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in dinner.normal_meals.all %}
                            <li><i class="fas fa-check-circle text-success"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No normal meals</li>
                        {% endfor %}
                    </ul>
                    
                    <h6 class="text-primary">Special Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in dinner.special_meals.all %}
                            <li><i class="fas fa-star text-warning"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No special meals</li>
                        {% endfor %}
                    </ul>
                    
                    <h6 class="text-secondary">Non-Special Meals:</h6>
                    <ul class="list-unstyled">
                        {% for meal in dinner.non_special_meals.all %}
                            <li><i class="fas fa-utensils"></i> {{ meal.name }}</li>
                        {% empty %}
                            <li class="text-muted">No non-special meals</li>
                        {% endfor %}
                    </ul>
                {% else %}
                    <p class="text-muted text-center">Menu not available</p>
                {% endif %}
            </div>
        </div>
    </div>
</div>

{% if user.is_authenticated %}
<div class="row mt-4">
    <div class="col-12 text-center">
        <a href="{% url 'submit_feedback' %}" class="btn btn-primary btn-lg">
            <i class="fas fa-star"></i> Rate Today's Meals
        </a>
    </div>
</div>
{% endif %}
{% endblock %}
"""

# Feedback form template
FEEDBACK_FORM_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <h4 class="mb-0"><i class="fas fa-star"></i> Submit Feedback</h4>
            </div>
            <div class="card-body">
                <form method="post">
                    {% csrf_token %}
                    
                    <div class="mb-3">
                        <label for="menu" class="form-label">Select Meal (Optional)</label>
                        <select class="form-control" id="menu" name="menu_id">
                            <option value="">General Feedback</option>
                            {% for menu in menus %}
                                <option value="{{ menu.id }}">{{ menu.get_meal_type_display }} - {{ menu.date }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    
                    <div class="mb-3">
                        <label class="form-label">Rating</label>
                        <div class="rating">
                            {% for i in "54321"|make_list %}
                            <div class="form-check form-check-inline">
                                <input class="form-check-input" type="radio" name="rating" id="rating{{ i }}" value="{{ i }}" required>
                                <label class="form-check-label" for="rating{{ i }}">
                                    {% for star in "12345"|make_list %}
                                        {% if forloop.counter <= i|add:0 %}
                                            <i class="fas fa-star text-warning"></i>
                                        {% else %}
                                            <i class="far fa-star text-warning"></i>
                                        {% endif %}
                                    {% endfor %}
                                </label>
                            </div>
                            {% endfor %}
                        </div>
                    </div>
                    
                    <div class="mb-3">
                        <label for="comment" class="form-label">Your Feedback</label>
                        <textarea class="form-control" id="comment" name="comment" rows="5" required placeholder="Share your experience..."></textarea>
                    </div>
                    
                    <div class="mb-3 form-check">
                        <input type="checkbox" class="form-check-input" id="anonymous" name="is_anonymous">
                        <label class="form-check-label" for="anonymous">Submit anonymously</label>
                    </div>
                    
                    <button type="submit" class="btn btn-primary w-100">Submit Feedback</button>
                </form>
            </div>
        </div>
    </div>
</div>

<script>
document.querySelectorAll('input[name="rating"]').forEach(radio => {
    radio.addEventListener('change', function() {
        const rating = this.value;
        document.querySelectorAll('.rating label').forEach(label => {
            label.innerHTML = '';
            for (let i = 1; i <= 5; i++) {
                if (i <= rating) {
                    label.innerHTML += '<i class="fas fa-star text-warning"></i>';
                } else {
                    label.innerHTML += '<i class="far fa-star text-warning"></i>';
                }
            }
        });
    });
});
</script>
{% endblock %}
"""

# Feedback list template
FEEDBACK_LIST_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row mb-4">
    <div class="col-12">
        <h2><i class="fas fa-comments"></i> Feedback & Reviews</h2>
    </div>
</div>

<!-- Stats Overview -->
{% if stats %}
<div class="row mb-4">
    <div class="col-md-4">
        <div class="card bg-primary text-white">
            <div class="card-body text-center">
                <h3>{{ stats.average_rating|floatformat:1 }}</h3>
                <p>Average Rating</p>
                <div>
                    {% for i in "12345"|make_list %}
                        {% if forloop.counter <= stats.average_rating %}
                            <i class="fas fa-star"></i>
                        {% else %}
                            <i class="far fa-star"></i>
                        {% endif %}
                    {% endfor %}
                </div>
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card bg-success text-white">
            <div class="card-body text-center">
                <h3>{{ stats.total_feedback }}</h3>
                <p>Total Feedback Today</p>
                <i class="fas fa-users fa-2x"></i>
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card bg-info text-white">
            <div class="card-body text-center">
                <h3>{{ stats.rating_distribution.5|default:0 }}</h3>
                <p>5-Star Reviews</p>
                <i class="fas fa-star fa-2x"></i>
            </div>
        </div>
    </div>
</div>
{% endif %}

<!-- Feedback List -->
<div class="row">
    <div class="col-12">
        {% for feedback in feedbacks %}
        <div class="card mb-3">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-start">
                    <div>
                        <h5 class="card-title">
                            {% if feedback.is_anonymous %}
                                <i class="fas fa-user-secret"></i> Anonymous Student
                            {% else %}
                                <i class="fas fa-user"></i> {{ feedback.user.get_full_name|default:feedback.user.username }}
                            {% endif %}
                        </h5>
                        <div class="mb-2">
                            {% for i in "12345"|make_list %}
                                {% if forloop.counter <= feedback.rating %}
                                    <i class="fas fa-star text-warning"></i>
                                {% else %}
                                    <i class="far fa-star text-warning"></i>
                                {% endif %}
                            {% endfor %}
                        </div>
                        <p class="card-text">{{ feedback.comment }}</p>
                        
                        {% if feedback.menu %}
                            <small class="text-muted">
                                <i class="fas fa-utensils"></i> 
                                {{ feedback.menu.get_meal_type_display }} - {{ feedback.menu.date }}
                            </small>
                        {% endif %}
                    </div>
                    <small class="text-muted">{{ feedback.created_at|timesince }} ago</small>
                </div>
                
                {% if feedback.admin_response %}
                <div class="mt-3 p-3 bg-light rounded">
                    <strong><i class="fas fa-reply"></i> Admin Response:</strong>
                    <p class="mb-0">{{ feedback.admin_response }}</p>
                    <small class="text-muted">{{ feedback.response_date|timesince }} ago</small>
                </div>
                {% endif %}
                
                {% if is_staff and not feedback.is_responded %}
                <div class="mt-3">
                    <a href="{% url 'respond_feedback' feedback.id %}" class="btn btn-sm btn-primary">
                        <i class="fas fa-reply"></i> Respond
                    </a>
                </div>
                {% endif %}
            </div>
        </div>
        {% empty %}
        <div class="alert alert-info">
            No feedback yet. Be the first to share your experience!
        </div>
        {% endfor %}
    </div>
</div>

{% if is_staff %}
<div class="row mt-4">
    <div class="col-12">
        <a href="{% url 'export_feedback' %}" class="btn btn-success">
            <i class="fas fa-download"></i> Export Feedback
        </a>
    </div>
</div>
{% endif %}
{% endblock %}
"""

# Notification list template
NOTIFICATION_LIST_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row mb-4">
    <div class="col-12">
        <h2><i class="fas fa-bell"></i> Notifications</h2>
    </div>
</div>

<div class="row">
    <div class="col-12">
        {% for notification in notifications %}
        <div class="card mb-3 {% if notification.id in read_notifications %}border-secondary{% else %}border-primary{% endif %}">
            <div class="card-body">
                <div class="d-flex justify-content-between align-items-start">
                    <div>
                        <h5 class="card-title">
                            {% if notification.notification_type == 'event' %}
                                <i class="fas fa-calendar-alt text-success"></i>
                            {% elif notification.notification_type == 'menu' %}
                                <i class="fas fa-utensils text-warning"></i>
                            {% elif notification.notification_type == 'feedback' %}
                                <i class="fas fa-comment text-info"></i>
                            {% else %}
                                <i class="fas fa-info-circle text-primary"></i>
                            {% endif %}
                            {{ notification.title }}
                            {% if notification.id not in read_notifications %}
                                <span class="badge bg-danger">New</span>
                            {% endif %}
                        </h5>
                        <p class="card-text">{{ notification.message }}</p>
                        <small class="text-muted">
                            Posted {{ notification.created_at|timesince }} ago by {{ notification.created_by.get_full_name|default:notification.created_by.username }}
                        </small>
                    </div>
                </div>
                
                {% if notification.id not in read_notifications %}
                <div class="mt-3">
                    <button class="btn btn-sm btn-primary mark-read" data-id="{{ notification.id }}">
                        Mark as Read
                    </button>
                </div>
                {% endif %}
            </div>
        </div>
        {% empty %}
        <div class="alert alert-info">
            No notifications available.
        </div>
        {% endfor %}
    </div>
</div>

<script>
document.querySelectorAll('.mark-read').forEach(button => {
    button.addEventListener('click', function() {
        const notificationId = this.dataset.id;
        fetch(`/notifications/mark-read/${notificationId}/`)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    location.reload();
                }
            });
    });
});
</script>
{% endblock %}
"""

# Menu form template
MENU_FORM_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row">
    <div class="col-12">
        <h2><i class="fas fa-cog"></i> Manage Menu</h2>
    </div>
</div>

<div class="row mt-4">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <h5 class="mb-0">Create/Update Daily Menu</h5>
            </div>
            <div class="card-body">
                <form method="post">
                    {% csrf_token %}
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="date" class="form-label">Date</label>
                            <input type="date" class="form-control" id="date" name="date" value="{{ today|date:'Y-m-d' }}" required>
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="meal_type" class="form-label">Meal Type</label>
                            <select class="form-control" id="meal_type" name="meal_type" required>
                                <option value="breakfast">Breakfast</option>
                                <option value="lunch">Lunch</option>
                                <option value="dinner">Dinner</option>
                            </select>
                        </div>
                    </div>
                    
                    <div class="mb-3">
                        <label for="normal_meals" class="form-label">Normal Meals</label>
                        <select class="form-control" id="normal_meals" name="normal_meals" multiple size="5">
                            {% for item in menu_items %}
                                <option value="{{ item.id }}">{{ item.name }} ({{ item.category.name }})</option>
                            {% endfor %}
                        </select>
                        <small class="text-muted">Hold Ctrl to select multiple</small>
                    </div>
                    
                    <div class="mb-3">
                        <label for="special_meals" class="form-label">Special Meals</label>
                        <select class="form-control" id="special_meals" name="special_meals" multiple size="5">
                            {% for item in menu_items %}
                                <option value="{{ item.id }}">{{ item.name }} ({{ item.category.name }})</option>
                            {% endfor %}
                        </select>
                    </div>
                    
                    <div class="mb-3">
                        <label for="non_special_meals" class="form-label">Non-Special Meals</label>
                        <select class="form-control" id="non_special_meals" name="non_special_meals" multiple size="5">
                            {% for item in menu_items %}
                                <option value="{{ item.id }}">{{ item.name }} ({{ item.category.name }})</option>
                            {% endfor %}
                        </select>
                    </div>
                    
                    <button type="submit" class="btn btn-primary">Save Menu</button>
                </form>
            </div>
        </div>
    </div>
    
    <div class="col-md-4">
        <div class="card">
            <div class="card-header bg-success text-white">
                <h5 class="mb-0">Quick Actions</h5>
            </div>
            <div class="card-body">
                <a href="{% url 'add_menu_item' %}" class="btn btn-success w-100 mb-2">
                    <i class="fas fa-plus"></i> Add New Menu Item
                </a>
                <a href="{% url 'menu_list' %}" class="btn btn-info w-100">
                    <i class="fas fa-eye"></i> View Today's Menu
                </a>
            </div>
        </div>
        
        <div class="card mt-3">
            <div class="card-header bg-warning">
                <h5 class="mb-0">This Week's Menus</h5>
            </div>
            <div class="card-body">
                <div class="list-group">
                    {% for menu in week_menus %}
                        <div class="list-group-item">
                            <strong>{{ menu.date }}</strong> - {{ menu.get_meal_type_display }}
                            <br>
                            <small>Normal: {{ menu.normal_meals.count }} items</small>
                        </div>
                    {% empty %}
                        <p class="text-muted">No menus scheduled</p>
                    {% endfor %}
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# Add menu item template
ADD_MENU_ITEM_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header bg-success text-white">
                <h4 class="mb-0"><i class="fas fa-plus"></i> Add Menu Item</h4>
            </div>
            <div class="card-body">
                <form method="post" enctype="multipart/form-data">
                    {% csrf_token %}
                    
                    <div class="mb-3">
                        <label for="name" class="form-label">Item Name</label>
                        <input type="text" class="form-control" id="name" name="name" required>
                    </div>
                    
                    <div class="mb-3">
                        <label for="category" class="form-label">Category</label>
                        <select class="form-control" id="category" name="category" required>
                            {% for category in categories %}
                                <option value="{{ category.id }}">{{ category.name }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    
                    <div class="mb-3">
                        <label for="description" class="form-label">Description</label>
                        <textarea class="form-control" id="description" name="description" rows="3"></textarea>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="price" class="form-label">Price (ETB)</label>
                            <input type="number" class="form-control" id="price" name="price" step="0.01">
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="preparation_time" class="form-label">Prep Time (minutes)</label>
                            <input type="number" class="form-control" id="preparation_time" name="preparation_time">
                        </div>
                    </div>
                    
                    <div class="mb-3">
                        <label for="image" class="form-label">Item Image</label>
                        <input type="file" class="form-control" id="image" name="image" accept="image/*">
                    </div>
                    
                    <button type="submit" class="btn btn-success w-100">Add Item</button>
                </form>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# Respond feedback template
RESPOND_FEEDBACK_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <h4 class="mb-0"><i class="fas fa-reply"></i> Respond to Feedback</h4>
            </div>
            <div class="card-body">
                <div class="mb-4 p-3 bg-light rounded">
                    <h6>Original Feedback:</h6>
                    <div class="mb-2">
                        {% for i in "12345"|make_list %}
                            {% if forloop.counter <= feedback.rating %}
                                <i class="fas fa-star text-warning"></i>
                            {% else %}
                                <i class="far fa-star text-warning"></i>
                            {% endif %}
                        {% endfor %}
                    </div>
                    <p>{{ feedback.comment }}</p>
                    <small class="text-muted">
                        From: {% if feedback.is_anonymous %}Anonymous{% else %}{{ feedback.user.get_full_name|default:feedback.user.username }}{% endif %}
                        - {{ feedback.created_at|timesince }} ago
                    </small>
                </div>
                
                <form method="post">
                    {% csrf_token %}
                    
                    <div class="mb-3">
                        <label for="response" class="form-label">Your Response</label>
                        <textarea class="form-control" id="response" name="response" rows="5" required placeholder="Write your response here..."></textarea>
                    </div>
                    
                    <button type="submit" class="btn btn-primary">Submit Response</button>
                    <a href="{% url 'feedback_list' %}" class="btn btn-secondary">Cancel</a>
                </form>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# Create notification template
CREATE_NOTIFICATION_TEMPLATE = """
{% extends 'base.html' %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-8">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <h4 class="mb-0"><i class="fas fa-bell"></i> Create Notification</h4>
            </div>
            <div class="card-body">
                <form method="post" enctype="multipart/form-data">
                    {% csrf_token %}
                    
                    <div class="mb-3">
                        <label for="title" class="form-label">Title</label>
                        <input type="text" class="form-control" id="title" name="title" required>
                    </div>
                    
                    <div class="mb-3">
                        <label for="message" class="form-label">Message</label>
                        <textarea class="form-control" id="message" name="message" rows="4" required></textarea>
                    </div>
                    
                    <div class="mb-3">
                        <label for="notification_type" class="form-label">Type</label>
                        <select class="form-control" id="notification_type" name="notification_type" required>
                            <option value="event">University Event</option>
                            <option value="menu">Menu Update</option>
                            <option value="feedback">Feedback Response</option>
                            <option value="system">System Notification</option>
                        </select>
                    </div>
                    
                    <div class="row">
                        <div class="col-md-6 mb-3">
                            <label for="scheduled_for" class="form-label">Schedule For (Optional)</label>
                            <input type="datetime-local" class="form-control" id="scheduled_for" name="scheduled_for">
                        </div>
                        
                        <div class="col-md-6 mb-3">
                            <label for="expires_at" class="form-label">Expires At (Optional)</label>
                            <input type="datetime-local" class="form-control" id="expires_at" name="expires_at">
                        </div>
                    </div>
                    
                    <div class="mb-3">
                        <label for="target_departments" class="form-label">Target Departments (Optional)</label>
                        <select class="form-control" id="target_departments" name="target_departments" multiple>
                            <option value="CS">Computer Science</option>
                            <option value="IT">Information Technology</option>
                            <option value="SWE">Software Engineering</option>
                        </select>
                        <small class="text-muted">Leave empty for all departments</small>
                    </div>
                    
                    <div class="mb-3 form-check">
                        <input type="checkbox" class="form-check-input" id="is_public" name="is_public" checked>
                        <label class="form-check-label" for="is_public">Public Notification</label>
                    </div>
                    
                    <div class="mb-3">
                        <label for="image" class="form-label">Image (Optional)</label>
                        <input type="file" class="form-control" id="image" name="image" accept="image/*">
                    </div>
                    
                    <button type="submit" class="btn btn-primary">Create Notification</button>
                    <a href="{% url 'notification_list' %}" class="btn btn-secondary">Cancel</a>
                </form>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# Write templates to files
def write_templates():
    template_files = {
        'base.html': BASE_TEMPLATE,
        'index.html': INDEX_TEMPLATE,
        'accounts/login.html': LOGIN_TEMPLATE,
        'accounts/register.html': REGISTER_TEMPLATE,
        'accounts/profile.html': PROFILE_TEMPLATE,
        'menu/menu_list.html': MENU_LIST_TEMPLATE,
        'menu/menu_form.html': MENU_FORM_TEMPLATE,
        'menu/add_item.html': ADD_MENU_ITEM_TEMPLATE,
        'feedback/feedback_form.html': FEEDBACK_FORM_TEMPLATE,
        'feedback/feedback_list.html': FEEDBACK_LIST_TEMPLATE,
        'feedback/respond.html': RESPOND_FEEDBACK_TEMPLATE,
        'notifications/notifications.html': NOTIFICATION_LIST_TEMPLATE,
        'notifications/create.html': CREATE_NOTIFICATION_TEMPLATE,
    }
    
    for filepath, content in template_files.items():
        full_path = os.path.join(BASE_DIR, 'templates', filepath)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        # ensure we write files using UTF-8 encoding, avoiding default cp1252 on Windows
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Created template: {filepath}")

# ============================================================================
# ADMIN SETUP
# ============================================================================

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

class UniversityUserAdmin(UserAdmin):
    list_display = ('username', 'university_id', 'email', 'department', 'scan_count_today')
    search_fields = ('username', 'university_id', 'email')
    list_filter = ('department', 'is_staff', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('University Info', {'fields': ('university_id', 'photo', 'department', 'year_of_study', 
                                        'last_scan_time', 'scan_count_today', 'is_verified')}),
    )

# Register models with admin
admin.site.register(UniversityUser, UniversityUserAdmin)
admin.site.register(MenuCategory)
admin.site.register(MenuItem)
admin.site.register(DailyMenu)
admin.site.register(Feedback)
admin.site.register(Notification)
admin.site.register(IDScanLog)
admin.site.register(NotificationRead)

# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == '__main__':
    print("=" * 60)
    print("CAFETERIA MENU AND FEEDBACK SYSTEM")
    print("Mekdela Amba University")
    print("=" * 60)
    
    # Write template files
    print("\nCreating template files...")
    write_templates()
    
    # Run migrations
    print("\nRunning database migrations...")
    execute_from_command_line(['manage.py', 'makemigrations', 'core'])
    execute_from_command_line(['manage.py', 'migrate'])
    
    # Create superuser if not exists
    print("\nChecking for admin user...")
    from django.contrib.auth import get_user_model
    User = get_user_model()
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
        print("Created admin user: admin / admin123")
    
    # Create sample data
    print("\nCreating sample data...")
    try:
        # Create categories
        breakfast_cat, _ = MenuCategory.objects.get_or_create(name='Breakfast', defaults={'description': 'Morning meals'})
        lunch_cat, _ = MenuCategory.objects.get_or_create(name='Lunch', defaults={'description': 'Afternoon meals'})
        dinner_cat, _ = MenuCategory.objects.get_or_create(name='Dinner', defaults={'description': 'Evening meals'})
        
        # Create sample menu items
        sample_items = [
            {'name': 'Injera with Shiro', 'category': lunch_cat, 'price': 50.00},
            {'name': 'Rice with Doro Wat', 'category': lunch_cat, 'price': 80.00},
            {'name': 'Pasta with Meat', 'category': lunch_cat, 'price': 65.00},
            {'name': 'Bread with Tea', 'category': breakfast_cat, 'price': 25.00},
            {'name': 'Firfir', 'category': breakfast_cat, 'price': 30.00},
            {'name': 'Vegetable Curry', 'category': dinner_cat, 'price': 45.00},
        ]
        
        for item_data in sample_items:
            MenuItem.objects.get_or_create(
                name=item_data['name'],
                defaults={
                    'category': item_data['category'],
                    'price': item_data['price'],
                    'is_available': True
                }
            )
        
        print("Sample data created successfully!")
    except Exception as e:
        print(f"Note: Sample data creation skipped ({e})")
    
    print("\n" + "=" * 60)
    print("✅ SETUP COMPLETE!")
    print("=" * 60)
    print("\nTo start the server:")
    print("  python run.py runserver")
    print("\nAccess the application:")
    print("  http://localhost:8000")
    print("\nAdmin login:")
    print("  Username: admin")
    print("  Password: admin123")
    print("\n" + "=" * 60)
    
    # Run server if requested
    if len(sys.argv) > 1 and sys.argv[1] == 'runserver':
        print("\nStarting development server...")
        execute_from_command_line(sys.argv)