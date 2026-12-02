"""Domain models for the Lumière Atelier salon platform."""
import uuid
from datetime import datetime, timedelta

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify


def generate_reference_code() -> str:
    """Return a short, readable uppercase booking reference code."""
    return f"ES-{uuid.uuid4().hex[:6].upper()}"


class ServiceCategory(models.Model):
    """Grouping for salon treatments (e.g. Hair Architecture, Color Atelier, Scalp & Skin)."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    subtitle = models.CharField(max_length=160, blank=True)
    description = models.TextField(blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'name']
        verbose_name_plural = 'Service categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Service(models.Model):
    """Individual bookable treatment or ritual offered at the salon."""

    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.CASCADE,
        related_name='services',
    )
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=135, unique=True, blank=True)
    duration_minutes = models.PositiveSmallIntegerField(
        default=60,
        validators=[MinValueValidator(15), MaxValueValidator(360)],
    )
    price = models.DecimalField(max_digits=8, decimal_places=2)
    short_tagline = models.CharField(max_length=160, blank=True)
    description = models.TextField()
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['category__display_order', 'display_order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def duration_display(self) -> str:
        hours, minutes = divmod(self.duration_minutes, 60)
        if hours and minutes:
            return f"{hours}h {minutes}m"
        if hours:
            return f"{hours}h"
        return f"{minutes} min"

    def __str__(self) -> str:
        return f"{self.name} ({self.duration_display} · ₹{self.price:.0f})"


class Stylist(models.Model):
    """Salon artist, colorist, or holistic aesthetician."""

    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=115, unique=True, blank=True)
    role = models.CharField(max_length=100)
    specialty = models.CharField(max_length=160)
    bio = models.TextField()
    experience_years = models.PositiveSmallIntegerField(default=5)
    static_image_path = models.CharField(
        max_length=255,
        blank=True,
        help_text="Static asset path relative to static/, e.g. 'salon/images/stylist-1.png'.",
    )
    photo = models.ImageField(upload_to='stylists/', blank=True, null=True)
    instagram_handle = models.CharField(max_length=60, blank=True)
    is_featured = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def first_name(self) -> str:
        return self.name.split()[0] if self.name else self.name

    def __str__(self) -> str:
        return f"{self.name} — {self.role}"


class Appointment(models.Model):
    """Client reservation with automatic reference code and overlap helpers."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending Confirmation'
        CONFIRMED = 'confirmed', 'Confirmed'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    reference_code = models.CharField(
        max_length=16,
        unique=True,
        default=generate_reference_code,
        editable=False,
    )
    customer_name = models.CharField(max_length=120)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=32)
    service = models.ForeignKey(
        Service,
        on_delete=models.PROTECT,
        related_name='appointments',
    )
    stylist = models.ForeignKey(
        Stylist,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='appointments',
        help_text="Leave blank for first available senior artist.",
    )
    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-appointment_date', '-appointment_time']

    @property
    def end_time(self):
        start_dt = datetime.combine(self.appointment_date, self.appointment_time)
        return (start_dt + timedelta(minutes=self.service.duration_minutes)).time()

    def overlaps_with(self, target_time, duration_minutes: int) -> bool:
        """Return True if [target_time, target_time + duration] intersects this appointment."""
        if self.status == self.Status.CANCELLED:
            return False
        existing_start = datetime.combine(self.appointment_date, self.appointment_time)
        existing_end = existing_start + timedelta(minutes=self.service.duration_minutes)
        candidate_start = datetime.combine(self.appointment_date, target_time)
        candidate_end = candidate_start + timedelta(minutes=duration_minutes)
        return existing_start < candidate_end and candidate_start < existing_end

    def __str__(self) -> str:
        return f"{self.reference_code} · {self.customer_name} ({self.appointment_date})"


class GalleryItem(models.Model):
    """Lookbook / editorial portfolio entry."""

    class Category(models.TextChoices):
        CUT_STYLE = 'cut-style', 'Cut & Styling'
        COLOR = 'color', 'Dimensional Color'
        BRIDAL = 'bridal', 'Bridal & Editorial'
        RITUALS = 'rituals', 'Scalp & Skin Rituals'

    title = models.CharField(max_length=120)
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.CUT_STYLE,
    )
    caption = models.CharField(max_length=220, blank=True)
    static_image_path = models.CharField(
        max_length=255,
        blank=True,
        help_text="Static asset path relative to static/, e.g. 'salon/images/service-hair.png'.",
    )
    image = models.ImageField(upload_to='gallery/', blank=True, null=True)
    stylist = models.ForeignKey(
        Stylist,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gallery_items',
    )
    is_featured = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['display_order', '-created_at']

    def __str__(self) -> str:
        return f"{self.title} ({self.get_category_display()})"


class Testimonial(models.Model):
    """Curated client review displayed on the home page."""

    client_name = models.CharField(max_length=100)
    service_taken = models.CharField(max_length=120)
    rating = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    quote = models.TextField()
    is_featured = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"{self.client_name} ({self.rating}/5)"


class ContactInquiry(models.Model):
    """Message submitted through the Contact / Consultation form."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True)
    subject = models.CharField(max_length=140)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Contact inquiries'

    def __str__(self) -> str:
        return f"{self.subject} — {self.name}"
