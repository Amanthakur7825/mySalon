"""Django admin configuration for Lumière Atelier."""
from django.contrib import admin

from .models import (
    Appointment,
    ContactInquiry,
    GalleryItem,
    Service,
    ServiceCategory,
    Stylist,
    Testimonial,
)


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'display_order', 'slug')
    list_editable = ('display_order',)
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'duration_minutes', 'price', 'is_featured', 'is_active')
    list_filter = ('category', 'is_featured', 'is_active')
    list_editable = ('price', 'is_featured', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')


@admin.register(Stylist)
class StylistAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'experience_years', 'is_featured', 'is_active', 'display_order')
    list_filter = ('is_featured', 'is_active')
    list_editable = ('is_featured', 'is_active', 'display_order')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'role', 'specialty')


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'reference_code',
        'customer_name',
        'service',
        'stylist',
        'appointment_date',
        'appointment_time',
        'status',
    )
    list_filter = ('status', 'appointment_date', 'stylist', 'service__category')
    search_fields = ('reference_code', 'customer_name', 'customer_email', 'customer_phone')
    readonly_fields = ('reference_code', 'created_at', 'updated_at')
    actions = ('mark_confirmed', 'mark_completed', 'mark_cancelled')

    @admin.action(description='Mark selected appointments as Confirmed')
    def mark_confirmed(self, request, queryset):
        queryset.update(status=Appointment.Status.CONFIRMED)

    @admin.action(description='Mark selected appointments as Completed')
    def mark_completed(self, request, queryset):
        queryset.update(status=Appointment.Status.COMPLETED)

    @admin.action(description='Mark selected appointments as Cancelled')
    def mark_cancelled(self, request, queryset):
        queryset.update(status=Appointment.Status.CANCELLED)


@admin.register(GalleryItem)
class GalleryItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'stylist', 'is_featured', 'display_order')
    list_filter = ('category', 'is_featured')
    list_editable = ('is_featured', 'display_order')
    search_fields = ('title', 'caption')


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ('client_name', 'service_taken', 'rating', 'is_featured', 'created_at')
    list_filter = ('rating', 'is_featured')
    list_editable = ('is_featured',)


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = ('subject', 'name', 'email', 'is_resolved', 'created_at')
    list_filter = ('is_resolved', 'created_at')
    list_editable = ('is_resolved',)
    search_fields = ('name', 'email', 'subject', 'message')
