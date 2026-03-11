from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from datetime import date, timedelta


class UniversityUser(AbstractUser):
    university_id = models.CharField(max_length=20, unique=True)
    photo = models.ImageField(upload_to='student_photos/', null=True, blank=True)
    department = models.CharField(max_length=100, default='CS')
    year_of_study = models.IntegerField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    last_scan_time = models.DateTimeField(null=True, blank=True)
    scan_count_today = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.username} - {self.university_id}"

    def can_scan_id(self):
        if self.last_scan_time:
            time_diff = timezone.now() - self.last_scan_time
            if time_diff < timedelta(minutes=30):
                return False, "ID is locked. Please wait 30 minutes between scans."

        if self.scan_count_today >= 3:
            return False, "Daily meal limit reached."

        return True, "Scan allowed"

    def record_scan(self):
        self.last_scan_time = timezone.now()
        self.scan_count_today += 1
        self.save()


class IDScanLog(models.Model):
    user = models.ForeignKey(UniversityUser, on_delete=models.CASCADE)
    scan_time = models.DateTimeField(auto_now_add=True)
    meal_type = models.CharField(max_length=20, choices=[
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner')
    ], default='lunch')
    is_successful = models.BooleanField(default=True)
    audio_announcement = models.TextField(null=True, blank=True)

    def generate_announcement(self):
        return f"ID verified for {self.user.get_full_name() or self.user.username}. Meal type: {self.meal_type}"


class MenuCategory(models.Model):
    name = models.CharField(max_length=50)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    name = models.CharField(max_length=200)
    category = models.ForeignKey(MenuCategory, on_delete=models.CASCADE)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_available = models.BooleanField(default=True)
    preparation_time = models.IntegerField(help_text="Preparation time in minutes", null=True, blank=True)
    image = models.ImageField(upload_to='menu_items/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class DailyMenu(models.Model):
    MEAL_TYPES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
    ]

    date = models.DateField(default=date.today)
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPES)
    normal_meals = models.ManyToManyField(MenuItem, related_name='normal_meals', blank=True)
    special_meals = models.ManyToManyField(MenuItem, related_name='special_meals', blank=True)
    non_special_meals = models.ManyToManyField(MenuItem, related_name='non_special_meals', blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['date', 'meal_type']

    def __str__(self):
        return f"{self.date} - {self.get_meal_type_display()}"


class Feedback(models.Model):
    RATING_CHOICES = [
        (1, '1 - Very Poor'),
        (2, '2 - Poor'),
        (3, '3 - Average'),
        (4, '4 - Good'),
        (5, '5 - Excellent'),
    ]

    user = models.ForeignKey(UniversityUser, on_delete=models.CASCADE, null=True, blank=True)
    is_anonymous = models.BooleanField(default=False)
    menu = models.ForeignKey(DailyMenu, on_delete=models.CASCADE, null=True, blank=True)
    rating = models.IntegerField(choices=RATING_CHOICES)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_responded = models.BooleanField(default=False)
    admin_response = models.TextField(blank=True, null=True)
    response_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        if self.is_anonymous:
            return f"Anonymous Feedback - Rating: {self.rating}"
        return f"{self.user.username if self.user else 'Unknown'} - Rating: {self.rating}"


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('event', 'University Event'),
        ('menu', 'Menu Update'),
        ('feedback', 'Feedback Response'),
        ('system', 'System Notification'),
    ]

    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    created_by = models.ForeignKey(UniversityUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    scheduled_for = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_public = models.BooleanField(default=True)
    target_departments = models.JSONField(default=list, blank=True)
    image = models.ImageField(upload_to='notifications/', null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.created_at.date()}"


class NotificationRead(models.Model):
    notification = models.ForeignKey(Notification, on_delete=models.CASCADE)
    user = models.ForeignKey(UniversityUser, on_delete=models.CASCADE)
    read_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['notification', 'user']
