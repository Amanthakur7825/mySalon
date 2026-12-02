"""Views and JSON endpoints for Lumière Atelier."""
from datetime import date, datetime, timedelta

from django.contrib import messages
from django.db.models import Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .booking import get_day_slots, get_studio_hours
from .forms import AppointmentForm, AppointmentLookupForm, ContactInquiryForm
from .models import (
    Appointment,
    GalleryItem,
    Service,
    ServiceCategory,
    Stylist,
    Testimonial,
)


def _next_open_date() -> date:
    """Return today if the studio is open today, otherwise the next open date."""
    candidate = date.today()
    for _ in range(7):
        if get_studio_hours(candidate) is not None:
            return candidate
        candidate += timedelta(days=1)
    return date.today()


def home(request):
    """Editorial landing page showcasing hero, featured treatments, team, lookbook, and reviews."""
    categories = ServiceCategory.objects.prefetch_related(
        Prefetch('services', queryset=Service.objects.filter(is_active=True))
    )
    featured_services = Service.objects.filter(is_active=True, is_featured=True).select_related('category')[:6]
    stylists = Stylist.objects.filter(is_active=True, is_featured=True)[:3]
    gallery_items = GalleryItem.objects.filter(is_featured=True).select_related('stylist')[:6]
    testimonials = Testimonial.objects.filter(is_featured=True)[:3]

    return render(request, 'salon/home.html', {
        'categories': categories,
        'featured_services': featured_services,
        'stylists': stylists,
        'gallery_items': gallery_items,
        'testimonials': testimonials,
    })


def services_list(request):
    """Full interactive treatment menu with category & keyword filtering."""
    active_category_slug = request.GET.get('category', '').strip()
    search_query = request.GET.get('q', '').strip()

    all_categories = list(ServiceCategory.objects.all())
    services_qs = Service.objects.filter(is_active=True).select_related('category')

    if active_category_slug:
        services_qs = services_qs.filter(category__slug=active_category_slug)
    if search_query:
        services_qs = services_qs.filter(
            Q(name__icontains=search_query)
            | Q(short_tagline__icontains=search_query)
            | Q(description__icontains=search_query)
        )

    grouped_categories = []
    services_by_category: dict[int, list[Service]] = {}
    for service in services_qs:
        services_by_category.setdefault(service.category_id, []).append(service)

    for category in all_categories:
        cat_services = services_by_category.get(category.id, [])
        if cat_services:
            grouped_categories.append({
                'category': category,
                'services': cat_services,
            })

    return render(request, 'salon/services.html', {
        'all_categories': all_categories,
        'grouped_categories': grouped_categories,
        'active_category_slug': active_category_slug,
        'search_query': search_query,
        'total_count': services_qs.count(),
    })


def stylists_list(request):
    """Meet the creative directors, colorists, and holistic aestheticians."""
    stylists = Stylist.objects.filter(is_active=True).prefetch_related('gallery_items')
    return render(request, 'salon/stylists.html', {
        'stylists': stylists,
    })


def gallery_list(request):
    """Editorial lookbook with category filtering."""
    selected_category = request.GET.get('category', '').strip()
    items = GalleryItem.objects.select_related('stylist')
    valid_categories = {choice[0] for choice in GalleryItem.Category.choices}
    if selected_category in valid_categories:
        items = items.filter(category=selected_category)
    else:
        selected_category = ''

    return render(request, 'salon/gallery.html', {
        'gallery_items': items,
        'category_choices': GalleryItem.Category.choices,
        'selected_category': selected_category,
    })


def book_appointment(request):
    """Interactive booking flow with live slot availability and confirmation state."""
    initial = {'appointment_date': _next_open_date()}

    service_slug = request.GET.get('service', '').strip()
    if service_slug:
        preselected_service = Service.objects.filter(slug=service_slug, is_active=True).first()
        if preselected_service:
            initial['service'] = preselected_service

    stylist_slug = request.GET.get('stylist', '').strip()
    if stylist_slug:
        preselected_stylist = Stylist.objects.filter(slug=stylist_slug, is_active=True).first()
        if preselected_stylist:
            initial['stylist'] = preselected_stylist

    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save()
            request.session['last_appointment_ref'] = appointment.reference_code
            messages.success(
                request,
                f"Reservation {appointment.reference_code} is confirmed. We look forward to welcoming you.",
            )
            return redirect('salon:booking_confirmation', reference_code=appointment.reference_code)
    else:
        if 'service' not in initial:
            default_service = Service.objects.filter(is_active=True, is_featured=True).first() or Service.objects.filter(is_active=True).first()
            if default_service:
                initial['service'] = default_service
        form = AppointmentForm(initial=initial)

    services = list(Service.objects.filter(is_active=True).select_related('category'))
    service_catalog = {
        str(svc.pk): {
            'name': svc.name,
            'duration': svc.duration_display,
            'price': f"{svc.price:.0f}",
        }
        for svc in services
    }

    return render(request, 'salon/book.html', {
        'form': form,
        'services': services,
        'service_catalog': service_catalog,
        'stylists': Stylist.objects.filter(is_active=True),
        'slots_api_url': reverse('salon:api_available_slots'),
    })


def booking_confirmation(request, reference_code: str):
    """Display confirmed appointment summary."""
    appointment = get_object_or_404(
        Appointment.objects.select_related('service', 'service__category', 'stylist'),
        reference_code=reference_code.upper(),
    )
    return render(request, 'salon/booking_confirmation.html', {
        'appointment': appointment,
    })


def appointment_lookup(request):
    """Allow clients to look up or cancel an existing reservation by reference code + email."""
    appointment = None
    form = AppointmentLookupForm(request.GET if 'reference_code' in request.GET else None)

    if form.is_bound and form.is_valid():
        ref = form.cleaned_data['reference_code']
        email = form.cleaned_data['customer_email']
        appointment = (
            Appointment.objects.select_related('service', 'stylist')
            .filter(reference_code=ref, customer_email__iexact=email)
            .first()
        )
        if appointment is None:
            messages.error(request, 'No reservation matched that reference code and email address.')

    return render(request, 'salon/lookup.html', {
        'form': form,
        'appointment': appointment,
    })


@require_POST
def cancel_appointment(request, reference_code: str):
    """Cancel an appointment after verifying matching email."""
    email = request.POST.get('customer_email', '').strip()
    appointment = get_object_or_404(
        Appointment,
        reference_code=reference_code.upper(),
        customer_email__iexact=email,
    )
    if appointment.status in (Appointment.Status.PENDING, Appointment.Status.CONFIRMED):
        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Reservation {appointment.reference_code} has been cancelled.')
    else:
        messages.info(request, f'Reservation {appointment.reference_code} is already {appointment.get_status_display().lower()}.')
    return redirect(f"{reverse('salon:appointment_lookup')}?reference_code={appointment.reference_code}&customer_email={appointment.customer_email}")


@require_GET
def api_available_slots(request):
    """Return available booking slots as JSON for the selected date, service, and optional stylist."""
    date_str = request.GET.get('date', '').strip()
    service_id = request.GET.get('service_id', '').strip()
    stylist_id = request.GET.get('stylist_id', '').strip()

    try:
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return JsonResponse({'error': 'Invalid date format. Expected YYYY-MM-DD.'}, status=400)

    service = Service.objects.filter(pk=service_id, is_active=True).first()
    if service is None:
        return JsonResponse({'error': 'Please select a valid treatment.'}, status=400)

    stylist = None
    if stylist_id:
        stylist = Stylist.objects.filter(pk=stylist_id, is_active=True).first()

    if target_date < date.today():
        return JsonResponse({'closed': False, 'past': True, 'slots': []})

    hours = get_studio_hours(target_date)
    if hours is None:
        return JsonResponse({
            'closed': True,
            'past': False,
            'message': 'The studio is closed on Mondays.',
            'slots': [],
        })

    slots = get_day_slots(target_date, service, stylist)
    return JsonResponse({
        'closed': False,
        'past': False,
        'service_duration': service.duration_display,
        'service_price': f"{service.price:.0f}",
        'slots': slots,
    })


def contact_view(request):
    """Studio location, opening hours, and concierge inquiry form."""
    if request.method == 'POST':
        form = ContactInquiryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Thank you for reaching out. Our studio concierge will reply within one business day.',
            )
            return redirect('salon:contact')
    else:
        form = ContactInquiryForm()

    return render(request, 'salon/contact.html', {
        'form': form,
    })
