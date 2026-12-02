"""Template context processor exposing studio metadata across all pages."""


def salon_info(request):
    return {
        'SALON': {
            'name': 'Elite Shine Studio',
            'subtitle': 'Unisex Family Salon',
            'tagline': 'Look Good, Feel Great! Hair Experts · Skin Care · Relax & Unwind',
            'logo_static': 'studio/WhatsApp Image 2026-12-01 at 22.52.35.png',
            'currency': '₹',
            'address': 'Sector 4, Bokaro Steel City, Jharkhand',
            'phone': '+91 98765 43210',
            'email': 'concierge@eliteshinestudio.in',
            'instagram': '@elite.shinestudio',
            'instagram_url': 'https://www.instagram.com/elite.shinestudio/',
            'reel_url': 'https://www.instagram.com/reel/Df8euW6hRaS/?cnvx=MWpobm55cm0zbDl2ZQ==',
            'reel_embed_url': 'https://www.instagram.com/reel/Df8euW6hRaS/embed/',
            'hours': [
                ('Monday – Sunday', '10:00 AM – 10:00 PM'),
                ('Open All Week', 'Walk-ins & Appointments Welcome'),
            ],
        }
    }
