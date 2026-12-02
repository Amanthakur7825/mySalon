"""Owner authentication and unified studio data dashboard views."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import ProtectedError, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import (
    GalleryManageForm,
    OwnerLoginForm,
    OwnerPasswordForm,
    ServiceManageForm,
    StylistManageForm,
    TestimonialManageForm,
)
from .models import (
    Appointment,
    ContactInquiry,
    GalleryItem,
    Service,
    ServiceCategory,
    Stylist,
    Testimonial,
)


def owner_required(view_func):
    """Require an authenticated staff/owner account and disable browser caching."""

    @never_cache
    @login_required(login_url='salon:owner_login')
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not (request.user.is_active and request.user.is_staff):
            raise PermissionDenied('Owner privileges are required to access this dashboard.')
        return view_func(request, *args, **kwargs)

    return _wrapped


@never_cache
def owner_login(request):
    """Secure Owner ID + Password sign-in view."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('salon:owner_dashboard')

    if request.method == 'POST':
        form = OwnerLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_staff:
                form.add_error(None, 'This account does not have owner permissions.')
            else:
                login(request, user)
                request.session['owner_dashboard_active'] = True
                messages.success(request, f"Welcome back, {user.get_username()}.")
                next_url = request.POST.get('next') or request.GET.get('next')
                if next_url and next_url.startswith('/'):
                    return redirect(next_url)
                return redirect('salon:owner_dashboard')
    else:
        form = OwnerLoginForm(request)

    return render(request, 'salon/owner_login.html', {
        'form': form,
        'next': request.GET.get('next', ''),
    })


@require_POST
def owner_logout(request):
    """Sign out the current owner safely via POST."""
    logout(request)
    messages.info(request, 'You have been signed out of the Owner Dashboard.')
    return redirect('salon:owner_login')


@owner_required
def owner_dashboard(request):
    """Centralized owner dashboard covering appointments, services, artists, lookbook, reviews, and inquiries."""
    active_tab = request.GET.get('tab', 'appointments').strip()
    valid_tabs = {'appointments', 'services', 'stylists', 'gallery', 'testimonials', 'inquiries', 'security'}
    if active_tab not in valid_tabs:
        active_tab = 'appointments'

    status_filter = request.GET.get('status', '').strip()
    search_q = request.GET.get('q', '').strip()

    appointments_qs = Appointment.objects.select_related('service', 'stylist')
    if status_filter in dict(Appointment.Status.choices):
        appointments_qs = appointments_qs.filter(status=status_filter)
    if search_q:
        appointments_qs = appointments_qs.filter(
            Q(reference_code__icontains=search_q)
            | Q(customer_name__icontains=search_q)
            | Q(customer_email__icontains=search_q)
            | Q(customer_phone__icontains=search_q)
        )

    today = timezone.localdate()
    all_appointments = Appointment.objects.select_related('service')
    today_appointments_count = all_appointments.filter(appointment_date=today).exclude(
        status=Appointment.Status.CANCELLED
    ).count()
    upcoming_confirmed_count = all_appointments.filter(
        appointment_date__gte=today,
        status__in=[Appointment.Status.CONFIRMED, Appointment.Status.PENDING],
    ).count()
    revenue_estimate = (
        all_appointments.filter(
            status__in=[Appointment.Status.CONFIRMED, Appointment.Status.COMPLETED]
        ).aggregate(total=Sum('service__price'))['total']
        or 0
    )

    inquiries = ContactInquiry.objects.all()
    unresolved_inquiries_count = inquiries.filter(is_resolved=False).count()

    services = Service.objects.select_related('category').all()
    categories = ServiceCategory.objects.all()
    stylists = Stylist.objects.all()
    gallery_items = GalleryItem.objects.select_related('stylist').all()
    testimonials = Testimonial.objects.all()

    return render(request, 'salon/owner_dashboard.html', {
        'active_tab': active_tab,
        'status_filter': status_filter,
        'search_q': search_q,
        'status_choices': Appointment.Status.choices,
        'appointments': appointments_qs,
        'services': services,
        'categories': categories,
        'stylists': stylists,
        'gallery_items': gallery_items,
        'testimonials': testimonials,
        'inquiries': inquiries,
        'kpis': {
            'total_appointments': all_appointments.count(),
            'today_appointments': today_appointments_count,
            'upcoming_confirmed': upcoming_confirmed_count,
            'revenue_estimate': revenue_estimate,
            'active_services': services.filter(is_active=True).count(),
            'active_stylists': stylists.filter(is_active=True).count(),
            'gallery_count': gallery_items.count(),
            'unresolved_inquiries': unresolved_inquiries_count,
        },
        'service_form': ServiceManageForm(),
        'stylist_form': StylistManageForm(),
        'gallery_form': GalleryManageForm(),
        'testimonial_form': TestimonialManageForm(),
        'password_form': OwnerPasswordForm(request.user),
    })


def _dashboard_redirect(tab: str):
    return redirect(f"{reverse('salon:owner_dashboard')}?tab={tab}")


@owner_required
@require_POST
def owner_update_appointment_status(request, pk: int):
    appointment = get_object_or_404(Appointment, pk=pk)
    new_status = request.POST.get('status', '').strip()
    if new_status in dict(Appointment.Status.choices):
        appointment.status = new_status
        appointment.save(update_fields=['status', 'updated_at'])
        messages.success(
            request,
            f"Appointment {appointment.reference_code} marked as {appointment.get_status_display()}.",
        )
    return _dashboard_redirect('appointments')


@owner_required
@require_POST
def owner_create_service(request):
    form = ServiceManageForm(request.POST)
    if form.is_valid():
        service = form.save()
        messages.success(request, f"Added treatment: {service.name}.")
    else:
        messages.error(request, 'Could not add treatment. Please verify all fields.')
    return _dashboard_redirect('services')


@owner_required
@require_POST
def owner_toggle_service(request, pk: int):
    service = get_object_or_404(Service, pk=pk)
    field = request.POST.get('field', 'is_active')
    if field == 'is_featured':
        service.is_featured = not service.is_featured
        service.save(update_fields=['is_featured'])
    else:
        service.is_active = not service.is_active
        service.save(update_fields=['is_active'])
    messages.success(request, f"Updated {service.name}.")
    return _dashboard_redirect('services')


@owner_required
@require_POST
def owner_create_stylist(request):
    form = StylistManageForm(request.POST, request.FILES)
    if form.is_valid():
        stylist = form.save()
        if not stylist.photo and not stylist.static_image_path:
            stylist.static_image_path = 'studio/WhatsApp Image 2026-12-01 at 20.55.23 (1).jpeg'
            stylist.save(update_fields=['static_image_path'])
        messages.success(request, f"Added artist: {stylist.name}.")
    else:
        messages.error(request, 'Could not add artist. Please check the form inputs.')
    return _dashboard_redirect('stylists')


@owner_required
@require_POST
def owner_toggle_stylist(request, pk: int):
    stylist = get_object_or_404(Stylist, pk=pk)
    stylist.is_active = not stylist.is_active
    stylist.save(update_fields=['is_active'])
    messages.success(request, f"Updated status for {stylist.name}.")
    return _dashboard_redirect('stylists')


@owner_required
@require_POST
def owner_create_gallery(request):
    form = GalleryManageForm(request.POST, request.FILES)
    if form.is_valid():
        item = form.save()
        if not item.image and not item.static_image_path:
            item.static_image_path = 'studio/WhatsApp Image 2026-12-01 at 20.55.21 (1).jpeg'
            item.save(update_fields=['static_image_path'])
        messages.success(request, f"Added lookbook entry: {item.title}.")
    else:
        messages.error(request, 'Could not add lookbook entry.')
    return _dashboard_redirect('gallery')


@owner_required
@require_POST
def owner_delete_gallery(request, pk: int):
    item = get_object_or_404(GalleryItem, pk=pk)
    title = item.title
    item.delete()
    messages.success(request, f"Removed lookbook entry: {title}.")
    return _dashboard_redirect('gallery')


@owner_required
@require_POST
def owner_create_testimonial(request):
    form = TestimonialManageForm(request.POST)
    if form.is_valid():
        review = form.save()
        messages.success(request, f"Added client review from {review.client_name}.")
    else:
        messages.error(request, 'Could not add testimonial.')
    return _dashboard_redirect('testimonials')


@owner_required
@require_POST
def owner_toggle_testimonial(request, pk: int):
    review = get_object_or_404(Testimonial, pk=pk)
    review.is_featured = not review.is_featured
    review.save(update_fields=['is_featured'])
    messages.success(request, f"Updated review from {review.client_name}.")
    return _dashboard_redirect('testimonials')


@owner_required
@require_POST
def owner_toggle_inquiry(request, pk: int):
    inquiry = get_object_or_404(ContactInquiry, pk=pk)
    inquiry.is_resolved = not inquiry.is_resolved
    inquiry.save(update_fields=['is_resolved'])
    state = 'resolved' if inquiry.is_resolved else 'reopened'
    messages.success(request, f"Inquiry '{inquiry.subject}' marked as {state}.")
    return _dashboard_redirect('inquiries')


@owner_required
@require_POST
def owner_change_password(request):
    form = OwnerPasswordForm(request.user, request.POST)
    if form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        messages.success(request, 'Owner password updated successfully.')
    else:
        for err_list in form.errors.values():
            for err in err_list:
                messages.error(request, err)
    return _dashboard_redirect('security')


@owner_required
@require_POST
def owner_delete_appointment(request, pk: int):
    appointment = get_object_or_404(Appointment, pk=pk)
    ref = appointment.reference_code
    appointment.delete()
    messages.success(request, f"Deleted appointment {ref}.")
    return _dashboard_redirect('appointments')


@owner_required
@require_POST
def owner_delete_service(request, pk: int):
    service = get_object_or_404(Service, pk=pk)
    name = service.name
    try:
        service.delete()
        messages.success(request, f"Deleted treatment: {name}.")
    except ProtectedError:
        messages.error(
            request,
            f"Cannot delete '{name}' because existing appointments reference it. Delete those appointments or hide the treatment instead.",
        )
    return _dashboard_redirect('services')


@owner_required
@require_POST
def owner_delete_stylist(request, pk: int):
    stylist = get_object_or_404(Stylist, pk=pk)
    name = stylist.name
    stylist.delete()
    messages.success(request, f"Deleted artist: {name}.")
    return _dashboard_redirect('stylists')


@owner_required
@require_POST
def owner_delete_testimonial(request, pk: int):
    review = get_object_or_404(Testimonial, pk=pk)
    name = review.client_name
    review.delete()
    messages.success(request, f"Deleted review from {name}.")
    return _dashboard_redirect('testimonials')


@owner_required
@require_POST
def owner_delete_inquiry(request, pk: int):
    inquiry = get_object_or_404(ContactInquiry, pk=pk)
    subject = inquiry.subject
    inquiry.delete()
    messages.success(request, f"Deleted inquiry: {subject}.")
    return _dashboard_redirect('inquiries')


@owner_required
@require_POST
def owner_clear_data(request):
    """Bulk-delete previous transactional or all salon data while keeping the owner login."""
    scope = request.POST.get('scope', 'bookings').strip()
    if scope == 'all':
        Appointment.objects.all().delete()
        ContactInquiry.objects.all().delete()
        GalleryItem.objects.all().delete()
        Testimonial.objects.all().delete()
        Stylist.objects.all().delete()
        Service.objects.all().delete()
        ServiceCategory.objects.all().delete()
        messages.success(request, 'All salon dashboard data has been deleted (owner account preserved).')
        return _dashboard_redirect('appointments')

    Appointment.objects.all().delete()
    ContactInquiry.objects.all().delete()
    messages.success(request, 'All appointments and client inquiries have been deleted.')
    return _dashboard_redirect('appointments')
