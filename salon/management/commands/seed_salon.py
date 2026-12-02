"""Populate Elite Shine Studio with curated services, stylists, lookbook items, and reviews."""
from datetime import date, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from salon.booking import get_studio_hours
from salon.models import (
    Appointment,
    GalleryItem,
    Service,
    ServiceCategory,
    Stylist,
    Testimonial,
)


class Command(BaseCommand):
    help = 'Seed the database with Elite Shine Studio salon data using photos from the image/ folder.'

    def handle(self, *args, **options):
        categories_data = [
            {
                'name': 'Hair Styling & Grooming',
                'slug': 'hair-styling-grooming',
                'subtitle': 'Precision unisex haircuts, beard sculpting, and signature blowouts.',
                'display_order': 1,
            },
            {
                'name': 'Color & Texture',
                'slug': 'color-texture',
                'subtitle': 'Global color, balayage highlights, keratin smoothing, and hair spa.',
                'display_order': 2,
            },
            {
                'name': 'Skin Care & Facials',
                'slug': 'skin-care-facials',
                'subtitle': 'Raaga & Lotus herbal glow rituals, detan, and deep pore cleansing.',
                'display_order': 3,
            },
            {
                'name': 'Bridal & Occasion',
                'slug': 'bridal-occasion',
                'subtitle': 'HD bridal makeup, pre-bridal glow packages, and party styling.',
                'display_order': 4,
            },
        ]

        categories = {}
        for item in categories_data:
            cat, _ = ServiceCategory.objects.update_or_create(
                slug=item['slug'],
                defaults=item,
            )
            categories[item['slug']] = cat

        services_data = [
            # Hair Styling & Grooming
            {
                'category': categories['hair-styling-grooming'],
                'name': 'Signature Haircut & Blowdry',
                'slug': 'signature-haircut-blowdry',
                'duration_minutes': 45,
                'price': Decimal('499.00'),
                'short_tagline': 'Consultative unisex haircut with wash and finished styling.',
                'description': 'Tailored haircut designed for your face shape and hair texture, complete with a relaxing wash, conditioning rinse, and crisp blowdry finish.',
                'is_featured': True,
                'display_order': 1,
            },
            {
                'category': categories['hair-styling-grooming'],
                'name': 'Executive Cut & Beard Sculpt',
                'slug': 'executive-cut-beard-sculpt',
                'duration_minutes': 60,
                'price': Decimal('699.00'),
                'short_tagline': 'Precision fade or classic scissor cut paired with hot-towel beard trim.',
                'description': 'Includes consultation, precision haircut, razor-sharp beard line-up, soothing foam shave finish, and refreshing post-grooming balm.',
                'is_featured': True,
                'display_order': 2,
            },
            {
                'category': categories['hair-styling-grooming'],
                'name': 'Kids & Family Haircut',
                'slug': 'kids-family-haircut',
                'duration_minutes': 30,
                'price': Decimal('299.00'),
                'short_tagline': 'Gentle, patient styling for children and teens in our family studio.',
                'description': 'Comfortable, friendly haircut session tailored for young guests in a welcoming family atmosphere.',
                'is_featured': False,
                'display_order': 3,
            },
            # Color & Texture
            {
                'category': categories['color-texture'],
                'name': 'Dimensional Balayage & Highlights',
                'slug': 'dimensional-balayage-highlights',
                'duration_minutes': 150,
                'price': Decimal('3499.00'),
                'short_tagline': 'Custom sunlit ribbons with ammonia-free gloss and moisture mask.',
                'description': 'Hand-painted highlights tailored to your skin tone, finished with bond-protecting gloss and smooth salon blowout.',
                'is_featured': True,
                'display_order': 1,
            },
            {
                'category': categories['color-texture'],
                'name': 'Keratin & Smooth Shine Therapy',
                'slug': 'keratin-smooth-shine-therapy',
                'duration_minutes': 150,
                'price': Decimal('3999.00'),
                'short_tagline': 'Frizz-control protein infusion for mirror-smooth, manageable hair.',
                'description': 'Restores softness and eliminates humidity frizz for up to 12 weeks while preserving natural volume and movement.',
                'is_featured': True,
                'display_order': 2,
            },
            {
                'category': categories['color-texture'],
                'name': 'Botanical Hair Spa & Steam',
                'slug': 'botanical-hair-spa-steam',
                'duration_minutes': 60,
                'price': Decimal('999.00'),
                'short_tagline': 'Deep nourishing cream mask, scalp massage, and warm mist steamer.',
                'description': 'Revitalizes dry or chemically treated strands using deep hydration serums, acupressure scalp massage, and warm hood steaming.',
                'is_featured': False,
                'display_order': 3,
            },
            # Skin Care & Facials
            {
                'category': categories['skin-care-facials'],
                'name': 'Raaga Express Glow Facial',
                'slug': 'raaga-express-glow-facial',
                'duration_minutes': 60,
                'price': Decimal('1299.00'),
                'short_tagline': 'Multi-step cleansing, exfoliation, massage cream, and radiance mask.',
                'description': 'Powered by Raaga Professional actives to brighten dull skin, gently decongest pores, and leave an immediate fresh glow.',
                'is_featured': True,
                'display_order': 1,
            },
            {
                'category': categories['skin-care-facials'],
                'name': 'Lotus Herbal Botanical Cleanup',
                'slug': 'lotus-herbal-botanical-cleanup',
                'duration_minutes': 45,
                'price': Decimal('899.00'),
                'short_tagline': 'Soothing herbal pore purification, detan pack, and hydration mist.',
                'description': 'Gentle botanical cleansing ritual designed to calm sensitivity, remove urban tan, and restore healthy moisture balance.',
                'is_featured': False,
                'display_order': 2,
            },
            {
                'category': categories['skin-care-facials'],
                'name': 'Detan & De-Stress Ritual',
                'slug': 'detan-de-stress-ritual',
                'duration_minutes': 45,
                'price': Decimal('749.00'),
                'short_tagline': 'Targeted sun-tan removal with cooling botanical compress.',
                'description': 'Even-tones sun-exposed skin on the face and neck while calming redness with soothing herbal extracts.',
                'is_featured': False,
                'display_order': 3,
            },
            # Bridal & Occasion
            {
                'category': categories['bridal-occasion'],
                'name': 'Bridal Couture Facial & Glow Kit',
                'slug': 'bridal-couture-facial-glow-kit',
                'duration_minutes': 90,
                'price': Decimal('2499.00'),
                'short_tagline': 'Pre-wedding luminosity ritual for camera-ready skin.',
                'description': 'Comprehensive bridal skin prep combining brightening ampoules, lymphatic facial sculpting, and hydrating gold-glow mask.',
                'is_featured': True,
                'display_order': 1,
            },
            {
                'category': categories['bridal-occasion'],
                'name': 'HD Bridal Hair & Makeup',
                'slug': 'hd-bridal-hair-makeup',
                'duration_minutes': 180,
                'price': Decimal('8999.00'),
                'short_tagline': 'Full bridal hairstyling, saree/dupatta draping, and long-wear HD finish.',
                'description': 'Bespoke bridal look crafted with skin-prep priming, waterproof HD complexion artistry, and floral or veil hair placement.',
                'is_featured': False,
                'display_order': 2,
            },
        ]

        created_services = {}
        for item in services_data:
            svc, _ = Service.objects.update_or_create(
                slug=item['slug'],
                defaults=item,
            )
            created_services[item['slug']] = svc

        stylists_data = [
            {
                'name': 'Aarav Verma',
                'slug': 'aarav-verma',
                'role': 'Founder & Senior Hair Director',
                'specialty': 'Unisex Haircuts, Precision Fades & Beard Architecture',
                'bio': 'Leading the styling floor at Elite Shine Studio with a keen eye for modern silhouettes, textured crops, and effortless everyday styling for men and women.',
                'experience_years': 10,
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.23 (1).jpeg',
                'instagram_handle': '@elite.shinestudio',
                'is_featured': True,
                'display_order': 1,
            },
            {
                'name': 'Priya Sharma',
                'slug': 'priya-sharma',
                'role': 'Bridal & Skin Care Specialist',
                'specialty': 'Bridal Facials, Raaga & Lotus Glow Rituals & HD Makeup',
                'bio': 'Dedicated to radiant skin prep and bridal transformations, combining clinical hygiene with calming salon hospitality.',
                'experience_years': 8,
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.22.jpeg',
                'instagram_handle': '@elite.shinestudio',
                'is_featured': True,
                'display_order': 2,
            },
            {
                'name': 'Rohan Kapoor',
                'slug': 'rohan-kapoor',
                'role': 'Master Colorist & Texture Lead',
                'specialty': 'Balayage Highlights, Keratin Therapy & Hair Spa',
                'bio': 'Specializing in glossy, damage-free hair color and smoothing treatments tailored for Indian hair textures and humid climates.',
                'experience_years': 7,
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.21.jpeg',
                'instagram_handle': '@elite.shinestudio',
                'is_featured': True,
                'display_order': 3,
            },
        ]

        created_stylists = {}
        for item in stylists_data:
            st, _ = Stylist.objects.update_or_create(
                slug=item['slug'],
                defaults=item,
            )
            created_stylists[item['slug']] = st

        gallery_data = [
            {
                'title': 'Main Styling Floor',
                'category': GalleryItem.Category.CUT_STYLE,
                'caption': 'Ergonomic styling chairs, backlit LED mirrors, and fluted architectural walls.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.21 (1).jpeg',
                'stylist': created_stylists['aarav-verma'],
                'is_featured': True,
                'display_order': 1,
            },
            {
                'title': 'Illuminated Studio Mirrors',
                'category': GalleryItem.Category.CUT_STYLE,
                'caption': 'Signature Elite Shine Studio backlit mirrors and lounge seating.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.21 (2).jpeg',
                'stylist': created_stylists['aarav-verma'],
                'is_featured': True,
                'display_order': 2,
            },
            {
                'title': 'Skin Care & Facial Bar',
                'category': GalleryItem.Category.RITUALS,
                'caption': 'Curated Raaga Professional and Lotus Herbals treatment shelves.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.22.jpeg',
                'stylist': created_stylists['priya-sharma'],
                'is_featured': True,
                'display_order': 3,
            },
            {
                'title': 'Relax & Unwind Lounge',
                'category': GalleryItem.Category.RITUALS,
                'caption': 'Plush waiting lounge and botanical skincare prep station.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.22 (1).jpeg',
                'stylist': created_stylists['priya-sharma'],
                'is_featured': True,
                'display_order': 4,
            },
            {
                'title': 'Bridal & Color Station',
                'category': GalleryItem.Category.BRIDAL,
                'caption': 'Dedicated bridal facial kits and professional styling essentials.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.21.jpeg',
                'stylist': created_stylists['rohan-kapoor'],
                'is_featured': True,
                'display_order': 5,
            },
            {
                'title': 'Studio Welcome Entrance',
                'category': GalleryItem.Category.COLOR,
                'caption': 'Elite Shine Studio — Unisex Family Salon storefront.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.23.jpeg',
                'stylist': created_stylists['aarav-verma'],
                'is_featured': True,
                'display_order': 6,
            },
            {
                'title': 'Full Studio View & Ceiling Cove Lighting',
                'category': GalleryItem.Category.CUT_STYLE,
                'caption': 'Warm recessed lighting and dual styling stations.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.22 (2).jpeg',
                'stylist': created_stylists['aarav-verma'],
                'is_featured': False,
                'display_order': 7,
            },
            {
                'title': 'Signature Mirror Craft',
                'category': GalleryItem.Category.COLOR,
                'caption': 'Tailored men’s and women’s styling zones.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.23 (1).jpeg',
                'stylist': created_stylists['rohan-kapoor'],
                'is_featured': False,
                'display_order': 8,
            },
            {
                'title': 'Storefront Facade',
                'category': GalleryItem.Category.BRIDAL,
                'caption': 'Elite Shine Studio exterior signage and entrance.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 20.55.23 (2).jpeg',
                'stylist': created_stylists['priya-sharma'],
                'is_featured': False,
                'display_order': 9,
            },
            {
                'title': 'Building Exterior',
                'category': GalleryItem.Category.RITUALS,
                'caption': 'Easy-access street-level salon location.',
                'static_image_path': 'studio/WhatsApp Image 2026-12-01 at 21.03.21.jpeg',
                'stylist': created_stylists['aarav-verma'],
                'is_featured': False,
                'display_order': 10,
            },
        ]

        for item in gallery_data:
            GalleryItem.objects.update_or_create(
                title=item['title'],
                defaults=item,
            )

        testimonials_data = [
            {
                'client_name': 'Ananya Sinha',
                'service_taken': 'Bridal Couture Facial & Glow Kit',
                'rating': 5,
                'quote': 'Spotlessly clean studio, warm lighting, and Priya took so much care with my pre-bridal skin prep. My glow lasted all week.',
                'is_featured': True,
            },
            {
                'client_name': 'Vikram Raj',
                'service_taken': 'Executive Cut & Beard Sculpt',
                'rating': 5,
                'quote': 'Best unisex salon experience in town. Aarav nailed the fade and beard line-up without rushing a single detail.',
                'is_featured': True,
            },
            {
                'client_name': 'Meera & Kabir Nair',
                'service_taken': 'Keratin & Smooth Shine Therapy',
                'rating': 5,
                'quote': 'We came together as a family and everyone felt right at home. The hair spa and keratin finish are genuinely top-tier.',
                'is_featured': True,
            },
        ]

        for item in testimonials_data:
            Testimonial.objects.update_or_create(
                client_name=item['client_name'],
                defaults=item,
            )

        if not Appointment.objects.exists():
            next_open = date.today() + timedelta(days=1)
            while get_studio_hours(next_open) is None:
                next_open += timedelta(days=1)

            Appointment.objects.create(
                reference_code='ES-DEMO01',
                customer_name='Riya Chatterjee',
                customer_email='riya@example.com',
                customer_phone='+91 98765 01012',
                service=created_services['signature-haircut-blowdry'],
                stylist=created_stylists['aarav-verma'],
                appointment_date=next_open,
                appointment_time=time(11, 0),
                notes='Looking for soft layers and a bouncy blowdry.',
                status=Appointment.Status.CONFIRMED,
            )
            Appointment.objects.create(
                reference_code='ES-DEMO02',
                customer_name='Arjun Malhotra',
                customer_email='arjun@example.com',
                customer_phone='+91 98765 02024',
                service=created_services['executive-cut-beard-sculpt'],
                stylist=created_stylists['aarav-verma'],
                appointment_date=next_open,
                appointment_time=time(14, 0),
                notes='Sharp taper fade with light beard trim.',
                status=Appointment.Status.CONFIRMED,
            )

        User = get_user_model()
        if not User.objects.filter(username='owner').exists():
            User.objects.create_superuser(
                username='owner',
                email='owner@eliteshinestudio.in',
                password='EliteShine@2026',
            )

        self.stdout.write(self.style.SUCCESS('Elite Shine Studio database seeded successfully.'))
