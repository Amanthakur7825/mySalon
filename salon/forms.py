"""Forms for appointment booking, lookup, and client inquiries."""
from datetime import date

from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm

from .booking import get_studio_hours, is_slot_available
from .models import (
    Appointment,
    ContactInquiry,
    GalleryItem,
    Service,
    Stylist,
    Testimonial,
)


class AppointmentForm(forms.ModelForm):
    """Client booking form with studio hours and stylist conflict validation."""

    appointment_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}),
    )
    appointment_time = forms.TimeField(
        input_formats=['%H:%M', '%H:%M:%S', '%I:%M %p'],
        widget=forms.HiddenInput(),
    )

    class Meta:
        model = Appointment
        fields = [
            'service',
            'stylist',
            'appointment_date',
            'appointment_time',
            'customer_name',
            'customer_email',
            'customer_phone',
            'notes',
        ]
        widgets = {
            'service': forms.Select(attrs={'class': 'form-input'}),
            'stylist': forms.Select(attrs={'class': 'form-input'}),
            'customer_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Riya Chatterjee',
            }),
            'customer_email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'riya@example.com',
            }),
            'customer_phone': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': '+91 98765 43210',
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-input',
                'rows': 3,
                'placeholder': 'Hair history, inspiration notes, or beverage preference...',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['service'].queryset = Service.objects.filter(is_active=True).select_related('category')
        self.fields['stylist'].queryset = Stylist.objects.filter(is_active=True)
        self.fields['stylist'].required = False
        self.fields['stylist'].empty_label = 'First Available Senior Artist'
        self.fields['appointment_date'].widget.attrs['min'] = date.today().isoformat()

    def clean_appointment_date(self):
        target_date = self.cleaned_data['appointment_date']
        if target_date < date.today():
            raise forms.ValidationError('Please choose today or a future date.')
        if get_studio_hours(target_date) is None:
            raise forms.ValidationError('The studio is closed on the selected date.')
        return target_date

    def clean(self):
        cleaned = super().clean()
        service = cleaned.get('service')
        stylist = cleaned.get('stylist')
        target_date = cleaned.get('appointment_date')
        target_time = cleaned.get('appointment_time')

        if service and target_date and target_time:
            if not is_slot_available(target_date, target_time, service, stylist):
                raise forms.ValidationError(
                    'That time slot is no longer available for the selected treatment and artist. '
                    'Please select another highlighted time.'
                )
        return cleaned


class AppointmentLookupForm(forms.Form):
    """Lookup form allowing clients to check or cancel an existing reservation."""

    reference_code = forms.CharField(
        max_length=16,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'e.g. ES-DEMO01',
        }),
    )
    customer_email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-input',
            'placeholder': 'Email used when booking',
        }),
    )

    def clean_reference_code(self):
        return self.cleaned_data['reference_code'].strip().upper()


class ContactInquiryForm(forms.ModelForm):
    """General concierge / bridal / press inquiry form."""

    class Meta:
        model = ContactInquiry
        fields = ['name', 'email', 'phone', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Your full name'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'you@example.com'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Optional phone number'}),
            'subject': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Bridal consultation, color match, or press'}),
            'message': forms.Textarea(attrs={'class': 'form-input', 'rows': 4, 'placeholder': 'Tell us how we can tailor your visit...'}),
        }


class OwnerLoginForm(AuthenticationForm):
    """Styled owner authentication form using Django's built-in password verification."""

    username = forms.CharField(
        label='Owner ID',
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter Owner ID',
            'autocomplete': 'username',
        }),
    )
    password = forms.CharField(
        label='Password',
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter password',
            'autocomplete': 'current-password',
        }),
    )


class OwnerPasswordForm(PasswordChangeForm):
    """Styled password update form for the owner security panel."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-input'


class ServiceManageForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['category', 'name', 'duration_minutes', 'price', 'short_tagline', 'description', 'is_featured', 'is_active']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-input'}),
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Signature Hair Spa'}),
            'duration_minutes': forms.NumberInput(attrs={'class': 'form-input', 'min': 15, 'max': 360}),
            'price': forms.NumberInput(attrs={'class': 'form-input', 'step': '1', 'min': 0}),
            'short_tagline': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'One-line summary'}),
            'description': forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Full treatment details...'}),
        }


class StylistManageForm(forms.ModelForm):
    class Meta:
        model = Stylist
        fields = ['name', 'role', 'specialty', 'experience_years', 'bio', 'photo', 'instagram_handle', 'is_featured', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Artist full name'}),
            'role': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Senior Stylist'}),
            'specialty': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Core specialties'}),
            'experience_years': forms.NumberInput(attrs={'class': 'form-input', 'min': 1, 'max': 50}),
            'bio': forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Short artist bio...'}),
            'photo': forms.ClearableFileInput(attrs={'class': 'form-input'}),
            'instagram_handle': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '@handle'}),
        }


class GalleryManageForm(forms.ModelForm):
    class Meta:
        model = GalleryItem
        fields = ['title', 'category', 'stylist', 'caption', 'image', 'is_featured']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Lookbook title'}),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'stylist': forms.Select(attrs={'class': 'form-input'}),
            'caption': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Caption shown on hover & lightbox'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-input'}),
        }


class TestimonialManageForm(forms.ModelForm):
    class Meta:
        model = Testimonial
        fields = ['client_name', 'service_taken', 'rating', 'quote', 'is_featured']
        widgets = {
            'client_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Client name'}),
            'service_taken': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Treatment received'}),
            'rating': forms.NumberInput(attrs={'class': 'form-input', 'min': 1, 'max': 5}),
            'quote': forms.Textarea(attrs={'class': 'form-input', 'rows': 2, 'placeholder': 'Client review...'}),
        }
