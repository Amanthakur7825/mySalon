"""URL routing for the salon application."""
from django.urls import path

from . import dashboard_views, views

app_name = 'salon'

urlpatterns = [
    path('', views.home, name='home'),
    path('services/', views.services_list, name='services'),
    path('stylists/', views.stylists_list, name='stylists'),
    path('lookbook/', views.gallery_list, name='gallery'),
    path('book/', views.book_appointment, name='book'),
    path('book/confirmed/<str:reference_code>/', views.booking_confirmation, name='booking_confirmation'),
    path('reservations/', views.appointment_lookup, name='appointment_lookup'),
    path('reservations/<str:reference_code>/cancel/', views.cancel_appointment, name='cancel_appointment'),
    path('contact/', views.contact_view, name='contact'),
    path('api/slots/', views.api_available_slots, name='api_available_slots'),

    # Owner Authentication & Unified Studio Dashboard
    path('owner/login/', dashboard_views.owner_login, name='owner_login'),
    path('owner/logout/', dashboard_views.owner_logout, name='owner_logout'),
    path('owner/', dashboard_views.owner_dashboard, name='owner_dashboard'),
    path('owner/appointments/<int:pk>/status/', dashboard_views.owner_update_appointment_status, name='owner_update_appointment_status'),
    path('owner/appointments/<int:pk>/delete/', dashboard_views.owner_delete_appointment, name='owner_delete_appointment'),
    path('owner/services/create/', dashboard_views.owner_create_service, name='owner_create_service'),
    path('owner/services/<int:pk>/toggle/', dashboard_views.owner_toggle_service, name='owner_toggle_service'),
    path('owner/services/<int:pk>/delete/', dashboard_views.owner_delete_service, name='owner_delete_service'),
    path('owner/stylists/create/', dashboard_views.owner_create_stylist, name='owner_create_stylist'),
    path('owner/stylists/<int:pk>/toggle/', dashboard_views.owner_toggle_stylist, name='owner_toggle_stylist'),
    path('owner/stylists/<int:pk>/delete/', dashboard_views.owner_delete_stylist, name='owner_delete_stylist'),
    path('owner/gallery/create/', dashboard_views.owner_create_gallery, name='owner_create_gallery'),
    path('owner/gallery/<int:pk>/delete/', dashboard_views.owner_delete_gallery, name='owner_delete_gallery'),
    path('owner/testimonials/create/', dashboard_views.owner_create_testimonial, name='owner_create_testimonial'),
    path('owner/testimonials/<int:pk>/toggle/', dashboard_views.owner_toggle_testimonial, name='owner_toggle_testimonial'),
    path('owner/testimonials/<int:pk>/delete/', dashboard_views.owner_delete_testimonial, name='owner_delete_testimonial'),
    path('owner/inquiries/<int:pk>/toggle/', dashboard_views.owner_toggle_inquiry, name='owner_toggle_inquiry'),
    path('owner/inquiries/<int:pk>/delete/', dashboard_views.owner_delete_inquiry, name='owner_delete_inquiry'),
    path('owner/security/password/', dashboard_views.owner_change_password, name='owner_change_password'),
    path('owner/security/clear/', dashboard_views.owner_clear_data, name='owner_clear_data'),
]
