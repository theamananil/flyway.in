import os
import sys
import urllib.request
import random
from datetime import date, timedelta
import django
from django.core.files.base import ContentFile

# Setup Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'flyway.settings')
django.setup()

from django.contrib.auth.models import User
from django.utils import timezone
from about.models import TeamMember, Career, JobApplication, PartnerEnquiry, EmploymentType, ApplicationStatus
from services.models import (
    ServiceCategory,
    DestinationSectionHeader,
    DestinationCategory,
    Destination,
    HolidayPackage,
    HotelCategory,
    VisaCountry,
    CharterAircraft,
    CargoServiceOption,
    ServiceEnquiry,
)
from app.models import ContactEnquiry, NewsletterSubscriber
from system.models import (
    Role,
    EmploymentStatus,
    AvailabilityStatus,
    Department,
    SubDepartment,
    Team,
    EmployeeProfile,
    Customer,
    VIPTier,
    CustomerEnquiry,
    EnquiryType,
    EnquiryPriority,
    EnquiryStatus,
    EnquiryNote,
    Task,
    TaskStatus,
    TransferRequest,
    TransferRequestStatus,
    Notification,
    NotificationType,
    AuditLog,
    AssignmentLog,
    SystemSetting,
)


def create_fallback_image(label="Flyway", width=800, height=600, bg_color="#0f172a", text_color="#c5a038", filename="fallback.svg"):
    """
    Creates a valid SVG image file as a ContentFile fallback when offline or when downloads fail.
    """
    svg_content = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="100%" height="100%" fill="{bg_color}"/>
  <circle cx="{width//2}" cy="{height//2 - 30}" r="60" fill="{text_color}" fill-opacity="0.15"/>
  <path d="M{width//2 - 30} {height//2 - 20} L{width//2 + 30} {height//2 - 20} L{width//2} {height//2 - 60} Z" fill="{text_color}"/>
  <text x="50%" y="{height//2 + 60}" font-family="system-ui, -apple-system, sans-serif" font-size="28" font-weight="bold" fill="{text_color}" text-anchor="middle">{label}</text>
  <text x="50%" y="{height//2 + 95}" font-family="system-ui, -apple-system, sans-serif" font-size="14" fill="#94a3b8" text-anchor="middle">Flyway Premium Aviation &amp; Travel</text>
</svg>"""
    return ContentFile(svg_content.encode('utf-8'), name=filename)


def get_image_content(image_source, filename, fallback_label="Flyway"):
    """
    Retrieves image content from local path, web URL, or generates a clean fallback SVG.
    Guaranteed to always succeed and never throw an unhandled exception.
    """
    # 1. Local file
    if image_source and os.path.exists(image_source) and os.path.isfile(image_source):
        try:
            with open(image_source, 'rb') as f:
                return ContentFile(f.read(), name=filename)
        except Exception as e:
            print(f"    [!] Error reading local image {image_source}: {e}")

    # 2. Remote URL (fast timeout)
    if image_source and image_source.startswith(('http://', 'https://')):
        try:
            req = urllib.request.Request(image_source, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            with urllib.request.urlopen(req, timeout=3) as resp:
                return ContentFile(resp.read(), name=filename)
        except Exception:
            pass  # Fall back gracefully

    # 3. Guaranteed clean SVG fallback
    svg_filename = os.path.splitext(filename)[0] + ".svg"
    return create_fallback_image(label=fallback_label, filename=svg_filename)


def seed_database():
    print("================================================================")
    print("      FLYWAY INDIA — COMPLETE DATABASE SEEDING ENGINE           ")
    print("================================================================")

    from django.conf import settings
    if not settings.DEBUG and os.environ.get('FLYWAY_ALLOW_PROD_SEED', 'False').lower() not in ('true', '1', 'yes'):
        print("\n[!] SECURITY BLOCKED: Seeding demo accounts is blocked when DEBUG=False.")
        print("[!] To seed in production, explicitly set FLYWAY_ALLOW_PROD_SEED=1 and provide FLYWAY_SEED_PASSWORD.")
        return

    DEFAULT_PASSWORD = os.environ.get('FLYWAY_SEED_PASSWORD')
    if not DEFAULT_PASSWORD:
        if not settings.DEBUG:
            print("\n[!] ERROR: In production mode, FLYWAY_SEED_PASSWORD must be configured via environment variable.")
            return
        DEFAULT_PASSWORD = "FlywayDevDemo#2026"

    # =========================================================
    # 1. ABOUT APP: LEADERSHIP & TEAMS
    # =========================================================
    print("\n[*] 1/12 Seeding Leadership & Team Members...")
    TeamMember.objects.all().delete()

    teams_data = [
        {
            'name': 'Rajesh Sharma',
            'role': 'Founder & Managing Director',
            'department': 'Operations',
            'bio': '15+ years of leadership in aviation management, DGCA compliance, and global corporate travel solutions.',
            'source_url': 'https://images.unsplash.com/photo-1560250097-0b93528c311a?auto=format&fit=crop&w=600&q=80',
            'linkedin_url': 'https://linkedin.com/in/rajesh-sharma-flyway',
            'twitter_url': 'https://x.com/rajesh_flyway',
            'email': 'rajesh.sharma@flyway.in',
            'is_leadership': True,
            'sort_order': 1,
        },
        {
            'name': 'Ananya Roy',
            'role': 'Chief Operating Officer',
            'department': 'Operations',
            'bio': 'Expert in international flight operations, aviation safety protocols, and strategic organizational scaling.',
            'source_url': 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&w=600&q=80',
            'linkedin_url': 'https://linkedin.com/in/ananya-roy-flyway',
            'twitter_url': 'https://x.com/ananya_flyway',
            'email': 'ananya.roy@flyway.in',
            'is_leadership': True,
            'sort_order': 2,
        },
        {
            'name': 'Vikramaditya Verma',
            'role': 'Chief Commercial Officer',
            'department': 'Marketing',
            'bio': 'Driving global airline partnerships, air cargo networks, and enterprise enterprise travel across APAC.',
            'source_url': 'https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?auto=format&fit=crop&w=600&q=80',
            'linkedin_url': 'https://linkedin.com/in/vikram-verma-flyway',
            'twitter_url': 'https://x.com/vikram_flyway',
            'email': 'vikram.verma@flyway.in',
            'is_leadership': True,
            'sort_order': 3,
        },
        {
            'name': 'Priya Nair',
            'role': 'Vice President — Technology',
            'department': 'Technology',
            'bio': 'Pioneering next-gen travel-tech cloud platforms, intelligent automated dispatch, and reservation systems.',
            'source_url': 'https://images.unsplash.com/photo-1580489944761-15a19d654956?auto=format&fit=crop&w=600&q=80',
            'linkedin_url': 'https://linkedin.com/in/priya-nair-flyway',
            'twitter_url': 'https://x.com/priya_flyway',
            'email': 'priya.nair@flyway.in',
            'is_leadership': True,
            'sort_order': 4,
        },
        {
            'name': 'Rohan Gupta',
            'role': 'Senior Flight Operations Lead',
            'department': 'Operations',
            'bio': 'Oversees daily flight operations, slot clearance, and DGCA coordination across domestic and international sectors.',
            'source_url': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=600&q=80',
            'linkedin_url': 'https://linkedin.com/in/rohan-gupta-flyway',
            'email': 'rohan.gupta@flyway.in',
            'is_leadership': False,
            'sort_order': 5,
        },
        {
            'name': 'Sneha Kulkarni',
            'role': 'Lead Client Relations Manager',
            'department': 'Client Relations',
            'bio': 'Dedicated to delivering VIP guest services, corporate account desk support, and 24/7 care.',
            'source_url': 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=600&q=80',
            'linkedin_url': 'https://linkedin.com/in/sneha-kulkarni-flyway',
            'email': 'sneha.kulkarni@flyway.in',
            'is_leadership': False,
            'sort_order': 6,
        },
        {
            'name': 'Amit Patel',
            'role': 'Air Cargo Operations Lead',
            'department': 'Cargo & Logistics',
            'bio': 'Specialist in express air freight handling, pharmaceutical cold chain, and customs clearance.',
            'source_url': 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=600&q=80',
            'linkedin_url': 'https://linkedin.com/in/amit-patel-flyway',
            'email': 'amit.patel@flyway.in',
            'is_leadership': False,
            'sort_order': 7,
        },
        {
            'name': 'Deepak Malhotra',
            'role': 'Principal Software Architect',
            'department': 'Technology',
            'bio': 'Architects high-performance booking engines, microservices, and travel management APIs.',
            'source_url': 'https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?auto=format&fit=crop&w=600&q=80',
            'linkedin_url': 'https://linkedin.com/in/deepak-malhotra-flyway',
            'email': 'deepak.malhotra@flyway.in',
            'is_leadership': False,
            'sort_order': 8,
        },
    ]

    for item in teams_data:
        img_src = item.pop('source_url', '')
        member = TeamMember.objects.create(**item)
        slug_name = member.name.lower().replace(' ', '_')
        content = get_image_content(img_src, f"{slug_name}.jpg", fallback_label=member.name)
        if content:
            member.image.save(f"{slug_name}.svg" if "svg" in content.name else f"{slug_name}.jpg", content, save=True)
    print(f"  [+] Created {TeamMember.objects.count()} Team Members.")

    # =========================================================
    # 2. ABOUT APP: CAREER LISTINGS
    # =========================================================
    print("\n[*] 2/12 Seeding Career Openings...")
    Career.objects.all().delete()

    careers_data = [
        {
            'title': 'Senior Flight Operations Manager',
            'department': 'Operations',
            'location': 'Bengaluru, India (On-site)',
            'experience': '5-8 yrs exp',
            'employment_type': EmploymentType.FULL_TIME,
            'description': 'Oversee daily flight operations, coordinate with airline partners, and ensure strict compliance with DGCA regulations across all flight sectors.',
            'requirements': 'DGCA Flight Dispatch License\n5+ years corporate aviation or scheduled airline operations experience\nProficiency in GDS (Amadeus, Sabre)',
            'skills': 'DGCA, Aviation Operations, Flight Planning, Team Leadership',
            'sort_order': 1,
            'is_active': True,
        },
        {
            'title': 'Full Stack Developer (Travel Tech)',
            'department': 'Technology',
            'location': 'Bengaluru / Remote (India)',
            'experience': '3-5 yrs exp',
            'employment_type': EmploymentType.FULL_TIME,
            'description': 'Build and maintain our next-generation flight and hotel booking platform using Python/Django, Tailwind CSS, REST APIs, and AWS cloud.',
            'requirements': '3+ years experience with Python & Django\nStrong frontend skills with Tailwind CSS & JavaScript\nExperience integrating travel/airline GDS APIs',
            'skills': 'Python, Django, Tailwind CSS, PostgreSQL, AWS',
            'sort_order': 2,
            'is_active': True,
        },
        {
            'title': 'Corporate Travel & VIP Concierge Specialist',
            'department': 'Client Relations',
            'location': 'Mumbai, India (Hybrid)',
            'experience': '3-5 yrs exp',
            'employment_type': EmploymentType.FULL_TIME,
            'description': 'Deliver bespoke corporate travel arrangements and dedicated 24/7 concierge assistance to high-net-worth clients and enterprise accounts.',
            'requirements': 'Proven track record in luxury travel management\nCertified in Amadeus / Galileo\nExcellent verbal and written communication skills',
            'skills': 'Corporate Travel, VIP Concierge, Amadeus, Account Management',
            'sort_order': 3,
            'is_active': True,
        },
        {
            'title': 'Air Cargo Operations Executive',
            'department': 'Cargo & Logistics',
            'location': 'Delhi NCR, India',
            'experience': '2-4 yrs exp',
            'employment_type': EmploymentType.FULL_TIME,
            'description': 'Handle end-to-end air freight bookings, customs documentation, airway bill processing, and real-time shipment tracking for domestic & global cargo.',
            'requirements': 'IATA Dangerous Goods Regulations (DGR) certification preferred\nExperience with customs clearance & bonded warehousing',
            'skills': 'Air Cargo, Customs Clearance, Freight Tracking, Logistics',
            'sort_order': 4,
            'is_active': True,
        },
        {
            'title': 'Aviation Operations Intern',
            'department': 'Operations',
            'location': 'Bengaluru, India',
            'experience': 'Entry Level / Fresher',
            'employment_type': EmploymentType.INTERNSHIP,
            'description': 'Learn aviation dispatch, passenger assistance, and flight coordination under the mentorship of senior flight operations managers.',
            'requirements': 'Degree or diploma in Aviation / Travel & Tourism\nEagerness to learn aviation management systems',
            'skills': 'Aviation, Flight Support, Customer Coordination',
            'sort_order': 5,
            'is_active': True,
        },
    ]

    for item in careers_data:
        Career.objects.create(**item)
    print(f"  [+] Created {Career.objects.count()} Career Openings.")

    # =========================================================
    # 3. SERVICES APP: DESTINATIONS & CATEGORIES
    # =========================================================
    print("\n[*] 3/12 Seeding Destination Categories & Destinations...")
    DestinationSectionHeader.objects.all().delete()
    DestinationSectionHeader.objects.create(
        title="Where Do You Want To Go?",
        subtitle="Explore our handpicked domestic and international destinations with luxury stays and bespoke itineraries.",
        is_active=True,
    )

    DestinationCategory.objects.all().delete()
    cat_pop = DestinationCategory.objects.create(name='Popular', slug='popular', sort_order=1)
    cat_dom = DestinationCategory.objects.create(name='Domestic (India)', slug='domestic', sort_order=2)
    cat_int = DestinationCategory.objects.create(name='International', slug='international', sort_order=3)
    cat_adv = DestinationCategory.objects.create(name='Adventure', slug='adventure', sort_order=4)
    cat_lux = DestinationCategory.objects.create(name='Luxury', slug='luxury', sort_order=5)

    Destination.objects.all().delete()
    destinations_data = [
        {
            'name': 'Golden Triangle Heritage Tour',
            'location': 'Delhi - Agra - Jaipur, India',
            'category': 'domestic',
            'duration': '4 Nights / 5 Days',
            'price_from': 24999,
            'rating': 4.9,
            'badge': 'Bestseller',
            'description': 'Experience India’s imperial history with VIP private tours of the Taj Mahal, Amber Fort, and Delhi’s historic monuments.',
            'highlights': "Private Sunrise Guided Taj Mahal Tour\nLuxury Heritage Haveli Stays in Jaipur\nChauffeured Executive AC Coach\nAuthentic Mughal & Rajasthani Cuisine",
            'inclusions': "5-Star Heritage Hotel Stay\nDaily Buffet Breakfast\nAll Monument VIP Entry Tickets\nPrivate English-Speaking Guide",
            'source_url': 'https://images.unsplash.com/photo-1524492412937-b28074a5d7da?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 1,
        },
        {
            'name': 'Bali Tropical Island Escape',
            'location': 'Ubud & Seminyak, Indonesia',
            'category': 'international',
            'duration': '5 Nights / 6 Days',
            'price_from': 48999,
            'rating': 4.8,
            'badge': 'Popular',
            'description': 'Pristine beaches, lush terraced rice fields, sacred temples, and private pool luxury villas in Ubud and Seminyak.',
            'highlights': "Private Jungle Villa with Infinity Pool\nUluwatu Sunset Temple & Kecak Dance\nMount Batur Sunrise Jeep Trek\nTraditional Balinese Spa Retreat",
            'inclusions': "Private Pool Villa Stay\nDaily Breakfast & Floating Brunch\nAirport VIP Transfers\nAll Sightseeing with Private Driver",
            'source_url': 'https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 2,
        },
        {
            'name': 'Swiss Alps & Glacier Express',
            'location': 'Zurich, Interlaken & Zermatt, Switzerland',
            'category': 'adventure',
            'duration': '6 Nights / 7 Days',
            'price_from': 135000,
            'rating': 4.9,
            'badge': 'Featured Luxury',
            'description': 'Ride snow-covered mountain cables, experience the Glacier Express panorama train, and admire pristine alpine lakes.',
            'highlights': "Glacier Express Panoramic Train Journey\nJungfraujoch — Top of Europe Excursion\nScenic Lake Lucerne Cruise\nMatterhorn View 5-Star Alpine Chalet",
            'inclusions': "Swiss Travel Pass 1st Class\n4-Star & 5-Star Hotel Accommodations\nDaily Swiss Breakfast\nMount Titlis Cable Car Pass",
            'source_url': 'https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 3,
        },
        {
            'name': 'Dubai Ultramodern VIP Experience',
            'location': 'Dubai & Abu Dhabi, UAE',
            'category': 'luxury',
            'duration': '4 Nights / 5 Days',
            'price_from': 58999,
            'rating': 4.8,
            'badge': 'Luxury Pick',
            'description': 'Burj Khalifa Level 148 VIP lounge, thrilling 4x4 desert dunes safari with barbecue dinner, and private marina yacht cruise.',
            'highlights': "Burj Khalifa Top Level 148 VIP Lounge\nPrivate Luxury Yacht Sunset Cruise\nVIP Desert Safari with Dune Bashing\nAbu Dhabi Sheikh Zayed Mosque Private Tour",
            'inclusions': "5-Star Downtown Hotel Stay\nUAE Tourist e-Visa Processing\nPrivate Luxury Airport Transfers\nAll Tours in Private Luxury SUV",
            'source_url': 'https://images.unsplash.com/photo-1512453979798-5ea266f8880c?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 4,
        },
        {
            'name': 'Maldives Lagoon Overwater Villas',
            'location': 'North Male Atoll, Maldives',
            'category': 'luxury',
            'duration': '4 Nights / 5 Days',
            'price_from': 94999,
            'rating': 4.9,
            'badge': 'Honeymoon Special',
            'description': 'Stay in idyllic luxury overwater bungalows with private ocean access, coral reef snorkeling, and romantic sunset cruises.',
            'highlights': "Overwater Villa with Glass Floor Paneling\nSpeedboat & Seaplane Transfers\nGuided Coral Reef Snorkeling & Manta Ray Tour\nSunset Dolphin Cruise with Champagne",
            'inclusions': "All-Inclusive Dining & Drinks\nReturn Speedboat/Seaplane Transfers\nComplimentary Water Sports Equipment\nCouple Massage Session",
            'source_url': 'https://images.unsplash.com/photo-1514282401047-d79a71a590e8?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 5,
        },
    ]

    for item in destinations_data:
        img_src = item.pop('source_url', '')
        dest = Destination.objects.create(**item)
        slug_name = dest.slug or dest.name.lower().replace(' ', '_')
        content = get_image_content(img_src, f"{slug_name}.jpg", fallback_label=dest.name)
        if content:
            dest.image.save(f"{slug_name}.svg" if "svg" in content.name else f"{slug_name}.jpg", content, save=True)
    print(f"  [+] Created {Destination.objects.count()} Destinations.")

    # =========================================================
    # 4. SERVICES APP: HOLIDAY PACKAGES & HOTELS
    # =========================================================
    print("\n[*] 4/12 Seeding Holiday Packages & Hotel Categories...")
    HolidayPackage.objects.all().delete()

    first_dest = Destination.objects.first()
    packages_data = [
        {
            'title': 'Rajasthan Royal Palace Odyssey',
            'destination': first_dest,
            'duration': '5 Days / 4 Nights',
            'price': 32999,
            'discount_price': 28999,
            'rating': 4.9,
            'badge': 'Best Value',
            'overview': 'Travel like royalty through Jaipur, Jodhpur, and Udaipur with private palace tours and luxury vintage car excursions.',
            'highlights': "Private Royal Palace Access\nElephant Safari in Amber\nLake Pichola Private Boat Ride",
            'inclusions': "5-Star Heritage Palace Hotels\nDaily Breakfast & Royal Dinners\nDedicated Chauffeur & Guide",
            'exclusions': "Airfare to/from origin\nPersonal expenses",
            'is_featured': True,
        },
        {
            'title': 'Maldives All-Inclusive Private Island Retreat',
            'destination': Destination.objects.filter(name__icontains='Maldives').first() or first_dest,
            'duration': '5 Days / 4 Nights',
            'price': 115000,
            'discount_price': 99000,
            'rating': 4.9,
            'badge': 'Exclusive',
            'overview': 'Unwind in total luxury with an all-inclusive overwater lagoon villa package including all gourmet dining and water sports.',
            'highlights': "Overwater Villa with Plunge Pool\nUnlimited Fine Dining & Cocktails\nComplimentary Scuba Dive Session",
            'inclusions': "Overwater Villa Stay\nAll Meals & Premium Beverages\nReturn Seaplane Transfer\nGreen Tax & Surcharges",
            'exclusions': "International Flight Tickets\nSpa Treatments",
            'is_featured': True,
        }
    ]

    for item in packages_data:
        HolidayPackage.objects.create(**item)
    print(f"  [+] Created {HolidayPackage.objects.count()} Holiday Packages.")

    HotelCategory.objects.all().delete()
    hotel_categories_data = [
        {
            'name': 'Budget Hotels',
            'discount_badge': 'Up to 25% Off',
            'description': 'Clean, comfortable, and affordable accommodations with essential modern amenities for smart travellers.',
            'features': "Free High-Speed WiFi\nDaily Breakfast Included\n24/7 Front Desk Support\nPrime Central Locations",
            'source_url': 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80',
            'sort_order': 1,
        },
        {
            'name': 'Business Hotels',
            'discount_badge': 'Corporate Rates',
            'description': 'Modern business hotels situated near financial hubs, equipped with high-speed internet and meeting suites.',
            'features': "Executive Lounge Access\nMeeting & Conference Rooms\nAirport Transfer Included\nErgonomic Work Desks",
            'source_url': 'https://images.unsplash.com/photo-1582719508461-905c673771fd?auto=format&fit=crop&w=800&q=80',
            'sort_order': 2,
        },
        {
            'name': '5-Star Luxury Resorts',
            'discount_badge': 'Exclusive Perks',
            'description': '5-star luxury resorts featuring world-class dining, infinity pools, beachfront access, and wellness spas.',
            'features': "Private Beach & Pool Access\nWorld-Class Spa & Wellness\nFine Dining Restaurants\n24-Hour Personal Concierge",
            'source_url': 'https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80',
            'sort_order': 3,
        },
        {
            'name': 'Boutique & Heritage Stays',
            'discount_badge': 'Handpicked Stays',
            'description': 'Unique, stylish property stays with personalized hospitality, local culture immersion, and bespoke design.',
            'features': "Charming Heritage Interiors\nPersonalized Guest Services\nArtisanal Breakfast Menu\nPrime City Center Spots",
            'source_url': 'https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?auto=format&fit=crop&w=800&q=80',
            'sort_order': 4,
        },
    ]

    for item in hotel_categories_data:
        img_src = item.pop('source_url', '')
        hotel_cat = HotelCategory.objects.create(**item)
        slug_name = hotel_cat.slug or hotel_cat.name.lower().replace(' ', '_')
        content = get_image_content(img_src, f"{slug_name}.jpg", fallback_label=hotel_cat.name)
        if content:
            hotel_cat.image.save(f"{slug_name}.svg" if "svg" in content.name else f"{slug_name}.jpg", content, save=True)
    print(f"  [+] Created {HotelCategory.objects.count()} Hotel Categories.")

    # =========================================================
    # 5. SERVICES APP: VISA, CHARTER & CARGO
    # =========================================================
    print("\n[*] 5/12 Seeding Visa Countries, Charter Aircraft & Cargo Options...")
    VisaCountry.objects.all().delete()
    visas_data = [
        {
            'country_name': 'United Arab Emirates',
            'visa_type': 'Tourist & Business e-Visa',
            'processing_time': '24 - 48 Hours',
            'validity': '30 / 60 Days',
            'fee_from': 6499,
            'badge': 'Express Available',
            'description': 'Fast electronic visa issuance for leisure travel and business meetings in Dubai, Abu Dhabi, and Sharjah.',
            'requirements': "Passport copy (valid 6+ months)\nPassport-size photograph with white background\nConfirmed return flight ticket",
            'source_url': 'https://images.unsplash.com/photo-1512453979798-5ea266f8880c?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 1,
        },
        {
            'country_name': 'United Kingdom',
            'visa_type': 'Standard Visitor Visa',
            'processing_time': '10 - 15 Working Days',
            'validity': '6 Months / 2 Years / 5 Years',
            'fee_from': 13500,
            'badge': 'High Approval Rate',
            'description': 'Complete assistance for UK tourist, family visit, and business visitor visa applications including appointment scheduling.',
            'requirements': "Original Current & Old Passports\n6 Months Bank Statements with Seal\nEmployment Verification & Leave Letter\nIncome Tax Returns (Last 3 Years)",
            'source_url': 'https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 2,
        },
        {
            'country_name': 'Schengen Europe',
            'visa_type': 'Short-Stay Tourist & Business (C-Type)',
            'processing_time': '15 Working Days',
            'validity': 'Up to 90 Days',
            'fee_from': 9800,
            'badge': 'VFS Assistance',
            'description': 'All-in-one guidance for Schengen visa applications for France, Germany, Switzerland, Italy, Spain, and 22+ countries.',
            'requirements': "Passport valid for 3+ months past return\nTravel Medical Insurance (€30,000 cover)\nConfirmed Flight & Hotel Vouchers\nDetailed Day-wise Travel Itinerary",
            'source_url': 'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 3,
        },
        {
            'country_name': 'Singapore',
            'visa_type': 'e-Visa (Subclass 14)',
            'processing_time': '3 - 5 Working Days',
            'validity': '30 Days Multi-Entry',
            'fee_from': 2999,
            'badge': 'Fast Track',
            'description': 'Authorized visa processing with direct embassy portal submission for leisure and corporate visitors to Singapore.',
            'requirements': "Passport copy with 6+ months validity\nForm 14A duly completed & signed\nCovering Letter from applicant\nFlight itinerary",
            'source_url': 'https://images.unsplash.com/photo-1525625293386-3f8f99389edd?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 4,
        },
        {
            'country_name': 'United States',
            'visa_type': 'B1/B2 Tourist & Business Visa',
            'processing_time': 'Slot Tracking & Expedited',
            'validity': '10 Years Multiple Entry',
            'fee_from': 16500,
            'badge': 'DS-160 & Mock Prep',
            'description': 'Comprehensive US visa application support with DS-160 review, consular slot tracking, and personalized interview preparation.',
            'requirements': "Passport valid 6+ months beyond travel\nDS-160 Confirmation Barcode\nAppointment Letter\nFinancial & Tax Documentation",
            'source_url': 'https://images.unsplash.com/photo-1485871981521-5b1fd3805eee?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 5,
        },
        {
            'country_name': 'Australia',
            'visa_type': 'Visitor Visa (Subclass 600)',
            'processing_time': '15 - 20 Working Days',
            'validity': '1 Year Multiple Entry',
            'fee_from': 12800,
            'badge': 'Online ImmiAccount',
            'description': 'Direct online lodgement through Australian ImmiAccount with complete document checklist and financial verification.',
            'requirements': "Color scans of all passport pages\nConfirmed Flight & Hotel details\nBank statements with proof of funds\nLeave sanction letter from employer",
            'source_url': 'https://images.unsplash.com/photo-1506973035872-a4ec16b8e8d9?auto=format&fit=crop&w=800&q=80',
            'is_popular': True,
            'sort_order': 6,
        },
    ]
    for item in visas_data:
        img_src = item.pop('source_url', '')
        visa_obj = VisaCountry.objects.create(**item)
        slug_name = visa_obj.slug or visa_obj.country_name.lower().replace(' ', '_')
        content = get_image_content(img_src, f"{slug_name}.jpg", fallback_label=visa_obj.country_name)
        if content:
            visa_obj.image.save(f"{slug_name}.svg" if "svg" in content.name else f"{slug_name}.jpg", content, save=True)
    print(f"  [+] Created {VisaCountry.objects.count()} Visa Countries.")

    CharterAircraft.objects.all().delete()
    charters_data = [
        {
            'name': 'Bombardier Global 6000',
            'aircraft_type': 'Ultra Long Range Heavy Jet',
            'passenger_capacity': '12 - 14 Passengers',
            'speed': '900 km/h (Mach 0.85)',
            'range_km': '11,100 km (Non-stop India to Europe/US)',
            'price_per_hour': '₹4,50,000 / hr',
            'badge': 'Ultra Long Range',
            'description': 'The pinnacle of private aviation featuring a three-zone cabin, private stateroom, full galley, and high-speed Ka-band satellite internet.',
            'features': "Private Master Stateroom & Lavatory\nUltra High-Speed Satellite Wi-Fi\nDedicated Gourmet Cabin Attendant\nFull Lie-Flat Bedding Suite",
            'source_url': 'https://images.unsplash.com/photo-1540959733332-eab4deabeeaf?auto=format&fit=crop&w=800&q=80',
        },
        {
            'name': 'Cessna Citation XLS+',
            'aircraft_type': 'Super Midsize Jet',
            'passenger_capacity': '8 - 9 Passengers',
            'speed': '800 km/h',
            'range_km': '3,800 km (Pan-India & Middle East)',
            'price_per_hour': '₹2,20,000 / hr',
            'badge': 'Corporate Favorite',
            'description': 'The world’s best-selling business jet, offering a spacious stand-up cabin, executive leather seating, and short runway accessibility.',
            'features': "Stand-Up Executive Cabin\nFold-Out Work Desks & Power Outlets\nDirect Airfield Ramp Access\nSpacious Luggage Capacity",
            'source_url': 'https://images.unsplash.com/photo-1583863788434-e58a36330cf0?auto=format&fit=crop&w=800&q=80',
        },
        {
            'name': 'Airbus H145 Helicopter',
            'aircraft_type': 'Twin-Engine VIP Helicopter',
            'passenger_capacity': '6 - 8 Passengers',
            'speed': '240 km/h',
            'range_km': '650 km',
            'price_per_hour': '₹1,50,000 / hr',
            'badge': 'Helicopter Charter',
            'description': 'Ideal for luxury city transfers, remote destination access, pilgrimage routes, and corporate executive transfers.',
            'features': "Luxury Leather Interior\nPanoramic View Windows\nLow Noise Vibration Dampening\nPoint-to-Point Helipad Landing",
            'source_url': 'https://images.unsplash.com/photo-1508614589041-895b88991e3e?auto=format&fit=crop&w=800&q=80',
        }
    ]
    for item in charters_data:
        img_src = item.pop('source_url', '')
        charter_obj = CharterAircraft.objects.create(**item)
        slug_name = charter_obj.slug or charter_obj.name.lower().replace(' ', '_')
        content = get_image_content(img_src, f"{slug_name}.jpg", fallback_label=charter_obj.name)
        if content:
            charter_obj.image.save(f"{slug_name}.svg" if "svg" in content.name else f"{slug_name}.jpg", content, save=True)
    print(f"  [+] Created {CharterAircraft.objects.count()} Charter Aircraft Fleet.")

    CargoServiceOption.objects.all().delete()
    cargo_data = [
        {
            'title': 'Pharmaceutical Cold Chain Logistics',
            'delivery_speed': '24 - 48 Hours Global Express',
            'capacity': 'Temperature Controlled +2°C to +8°C / -20°C',
            'badge': 'GDP Certified',
            'description': 'Validated thermal packaging and continuous real-time data logger monitoring for life sciences, vaccines, and biomedical shipments.',
            'features': "Active & Passive Cold Chain Containers\nReal-Time GPS & Temperature Telemetry\nExpedited Ramp Handling & Customs Priority\nIATA CEIV Pharma Compliant",
        },
        {
            'title': 'Dangerous Goods & Heavy Air Freight',
            'delivery_speed': 'Scheduled & Dedicated Air Cargo Charters',
            'capacity': 'Up to 100+ Tons Full Aircraft Payload',
            'badge': 'IATA DGR Certified',
            'description': 'Certified handling for classified chemicals, lithium batteries, industrial machinery, and oversized aviation parts worldwide.',
            'features': "Class 1 to 9 Dangerous Goods Certified\nComplete Dangerous Goods Declaration (DGD)\nHeavy Nose-Door & Main Deck Cargo Aircraft\nBonded Warehousing & Door Delivery",
        }
    ]
    for item in cargo_data:
        CargoServiceOption.objects.create(**item)
    print(f"  [+] Created {CargoServiceOption.objects.count()} Cargo Logistics Options.")

    # =========================================================
    # 6. SYSTEM APP: DEPARTMENTS, SUB-DEPARTMENTS & TEAMS
    # =========================================================
    print("\n[*] 6/12 Seeding Organizational Hierarchy (Departments, Sub-Depts, Teams)...")
    Team.objects.all().delete()
    SubDepartment.objects.all().delete()
    Department.objects.all().delete()

    # Departments
    dept_ops = Department.objects.create(
        name="Travel & Operations",
        code="OPS",
        description="Core aviation operations, flight dispatch, ground logistics, and schedule compliance."
    )
    dept_cr = Department.objects.create(
        name="Client Relations & Holidays",
        code="CR-HOL",
        description="VIP guest concierge, bespoke holiday tours, visa advisory, and customer care."
    )
    dept_cargo = Department.objects.create(
        name="Cargo & Logistics",
        code="CARGO",
        description="Air freight, pharma cold-chain transport, dangerous goods handling, and customs."
    )
    dept_tech = Department.objects.create(
        name="Technology & Systems",
        code="TECH",
        description="Travel-tech platforms, automated assignment engines, infrastructure, and information security."
    )
    dept_sales = Department.objects.create(
        name="Marketing & Corporate Sales",
        code="MKT-SALES",
        description="Enterprise corporate accounts, airline partnerships, and digital performance growth."
    )

    # Sub-Departments
    sub_flights = SubDepartment.objects.create(
        department=dept_ops,
        name="Flight Ticketing & GDS",
        code="OPS-FLT",
        description="Domestic and international air ticketing desk."
    )
    sub_charters = SubDepartment.objects.create(
        department=dept_ops,
        name="Private Charters Desk",
        code="OPS-CHR",
        description="Executive jet and helicopter charter coordination."
    )
    sub_tours = SubDepartment.objects.create(
        department=dept_cr,
        name="Holiday Tours & Stays",
        code="CR-TOUR",
        description="Bespoke vacation itineraries and hotel accommodations."
    )
    sub_visas = SubDepartment.objects.create(
        department=dept_cr,
        name="Visa & Documentation",
        code="CR-VISA",
        description="Embassy filings, visa advisory, and passport clearance."
    )
    sub_freight = SubDepartment.objects.create(
        department=dept_cargo,
        name="Air Freight Operations",
        code="CRG-AIR",
        description="Commercial cargo space booking and airway bill processing."
    )

    # Teams
    team_flt_ops = Team.objects.create(
        department=dept_ops,
        sub_department=sub_flights,
        name="Flight Operations",
    )
    team_vip_jet = Team.objects.create(
        department=dept_ops,
        sub_department=sub_charters,
        name="VIP Jet Desk",
    )
    team_holidays = Team.objects.create(
        department=dept_cr,
        sub_department=sub_tours,
        name="Holiday Planners",
    )
    team_visas = Team.objects.create(
        department=dept_cr,
        sub_department=sub_visas,
        name="Visa Specialists",
    )
    team_cargo = Team.objects.create(
        department=dept_cargo,
        sub_department=sub_freight,
        name="Express Freight Team",
    )
    print(f"  [+] Created {Department.objects.count()} Departments, {SubDepartment.objects.count()} Sub-Departments, {Team.objects.count()} Teams.")

    # =========================================================
    # 7. SYSTEM APP: USERS & EMPLOYEE PROFILES FOR ALL 6 ROLES
    # =========================================================
    print("\n[*] 7/12 Seeding Internal Workspace Users (All 6 Roles)...")
    # Clean up non-superuser or test users
    EmployeeProfile.objects.all().delete()
    User.objects.filter(username__in=[
        'superadmin', 'admin_user', 'dept_manager', 'team_leader', 'employee_agent', 'intern_user', 'agent_priya', 'agent_rahul'
    ]).delete()

    def create_staff_user(username, email, first_name, last_name, role, job_title, job_func, skills, dept=None, sub_dept=None, team=None, is_su=False, is_staff=True, cap=10):
        user = User.objects.create_user(
            username=username,
            email=email,
            password=DEFAULT_PASSWORD,
            first_name=first_name,
            last_name=last_name,
            is_superuser=is_su,
            is_staff=is_staff or is_su,
        )
        profile = EmployeeProfile.objects.create(
            user=user,
            role=role,
            employee_id=f"FLY-{random.randint(1000, 9999)}",
            department=dept,
            sub_department=sub_dept,
            team=team,
            job_title=job_title,
            job_function=job_func,
            skills=skills,
            joining_date=date(2023, 1, 15),
            employment_status=EmploymentStatus.INTERN if role == Role.INTERN else EmploymentStatus.FULL_TIME,
            availability_status=AvailabilityStatus.AVAILABLE,
            capacity=cap,
            is_available=True,
            is_active=True,
        )
        return user, profile

    # 1. Super Admin
    u_super, p_super = create_staff_user(
        username='superadmin',
        email='superadmin@flyway.in',
        first_name='Vikram',
        last_name='Singhania',
        role=Role.SUPER_ADMIN,
        job_title='Chief Technology & Operations Officer',
        job_func='Executive Management',
        skills='Enterprise Architecture, Aviation Operations, Security, RBAC',
        dept=dept_ops,
        is_su=True,
        is_staff=True,
        cap=20,
    )

    # 2. Admin
    u_admin, p_admin = create_staff_user(
        username='admin_user',
        email='admin@flyway.in',
        first_name='Kavita',
        last_name='Sharma',
        role=Role.ADMIN,
        job_title='System Operations Administrator',
        job_func='Operations Administration',
        skills='System Admin, Workload Allocation, Compliance, User Onboarding',
        dept=dept_ops,
        is_su=False,
        is_staff=True,
        cap=15,
    )

    # 3. Department Manager
    u_dm, p_dm = create_staff_user(
        username='dept_manager',
        email='manager@flyway.in',
        first_name='Ananya',
        last_name='Deshmukh',
        role=Role.DEPARTMENT_MANAGER,
        job_title='Operations Department Manager',
        job_func='Department Leadership',
        skills='Department Management, Resource Allocation, Escalations, Quality Audit',
        dept=dept_ops,
        sub_dept=sub_flights,
        is_su=False,
        is_staff=True,
        cap=12,
    )
    dept_ops.manager = u_dm
    dept_ops.save()

    # 4. Team Leader
    u_tl, p_tl = create_staff_user(
        username='team_leader',
        email='leader@flyway.in',
        first_name='Rohan',
        last_name='Verma',
        role=Role.TEAM_LEADER,
        job_title='Flight Operations Team Lead',
        job_func='Flight Operations Supervision',
        skills='Amadeus GDS, Airline Slotting, Team Dispatch, Emergency Re-routing',
        dept=dept_ops,
        sub_dept=sub_flights,
        team=team_flt_ops,
        is_su=False,
        is_staff=True,
        cap=10,
    )
    team_flt_ops.leader = u_tl
    team_flt_ops.save()

    # 5. Regular Employee / Specialist
    u_emp, p_emp = create_staff_user(
        username='employee_agent',
        email='employee@flyway.in',
        first_name='Dev',
        last_name='Kapoor',
        role=Role.EMPLOYEE,
        job_title='Senior Flight Ticketing Specialist',
        job_func='Flight Ticketing & GDS',
        skills='Flight Booking, Amadeus, Sabre, Domestic Flights, International Flights',
        dept=dept_ops,
        sub_dept=sub_flights,
        team=team_flt_ops,
        is_su=False,
        is_staff=False,
        cap=8,
    )
    p_emp.supervisor = u_tl
    p_emp.save()

    # Additional specialists for skills engine
    u_priya, p_priya = create_staff_user(
        username='agent_priya',
        email='priya.specialist@flyway.in',
        first_name='Priya',
        last_name='Nambiar',
        role=Role.EMPLOYEE,
        job_title='Visa & Immigration Consultant',
        job_func='Visa Advisory',
        skills='Visa Assistance, Schengen, UK Visa, UAE e-Visa, Document Verification',
        dept=dept_cr,
        sub_dept=sub_visas,
        team=team_visas,
        is_su=False,
        is_staff=False,
        cap=8,
    )

    u_rahul, p_rahul = create_staff_user(
        username='agent_rahul',
        email='rahul.holidays@flyway.in',
        first_name='Rahul',
        last_name='Banerjee',
        role=Role.EMPLOYEE,
        job_title='Luxury Holiday Curator',
        job_func='Holiday Tour Design',
        skills='Holiday Packages, Luxury Resorts, Maldives, Europe Tours, Hotel Reservations',
        dept=dept_cr,
        sub_dept=sub_tours,
        team=team_holidays,
        is_su=False,
        is_staff=False,
        cap=8,
    )

    # 6. Intern
    u_intern, p_intern = create_staff_user(
        username='intern_user',
        email='intern@flyway.in',
        first_name='Aarav',
        last_name='Mehta',
        role=Role.INTERN,
        job_title='Aviation Operations Trainee',
        job_func='Junior Case Assistant',
        skills='Customer Inquiries, Basic GDS, Case Notes',
        dept=dept_ops,
        sub_dept=sub_flights,
        team=team_flt_ops,
        is_su=False,
        is_staff=False,
        cap=4,
    )
    p_intern.supervisor = u_emp
    p_intern.save()

    print(f"  [+] Created 8 Staff Users across all 6 Roles with default password '{DEFAULT_PASSWORD}'.")

    # =========================================================
    # 8. SYSTEM APP: CUSTOMERS, ENQUIRIES & WORKFLOW
    # =========================================================
    print("\n[*] 8/12 Seeding Customers, Unified Enquiries & Notes...")
    Customer.objects.all().delete()
    CustomerEnquiry.objects.all().delete()

    # Seed Customers
    cust_1 = Customer.objects.create(
        customer_number="CUST-2026-1001",
        full_name="Dr. Sameer Joshi",
        email="sameer.joshi@example.com",
        phone="+91 98200 11223",
        company_name="Apollo Medical Specialists",
        city_country="Mumbai, India",
        vip_tier=VIPTier.GOLD,
        notes="Prefers aisle seats in business class, Emirates Skywards Gold member.",
    )

    cust_2 = Customer.objects.create(
        customer_number="CUST-2026-1002",
        full_name="Meera & Siddharth Roy",
        email="meera.roy@example.com",
        phone="+91 98111 44556",
        company_name="Roy Ventures",
        city_country="Delhi, India",
        vip_tier=VIPTier.SILVER,
        notes="Honeymoon travelers. Vegetarian gourmet meal preference.",
    )

    cust_3 = Customer.objects.create(
        customer_number="CUST-2026-1003",
        full_name="Aditya Singhal",
        email="aditya.s@fintech-corp.com",
        phone="+91 99887 66554",
        company_name="Fintech Global Corp",
        city_country="Bengaluru, India",
        vip_tier=VIPTier.PLATINUM_VIP,
        notes="Corporate aviation VIP. Requires Bombardier Global 6000 or Gulfstream G650 charters.",
    )

    cust_4 = Customer.objects.create(
        customer_number="CUST-2026-1004",
        full_name="Kavita Iyer",
        email="kavita.iyer@example.com",
        phone="+91 97654 32109",
        company_name="Iyer Law Associates",
        city_country="Chennai, India",
        vip_tier=VIPTier.STANDARD,
        notes="Frequent UK traveler for arbitration hearings.",
    )

    cust_5 = Customer.objects.create(
        customer_number="CUST-2026-1005",
        full_name="Rajiv Menon",
        email="rajiv.m@logistics-corp.com",
        phone="+91 98450 99887",
        company_name="Menon Pharma Logistics",
        city_country="Hyderabad, India",
        vip_tier=VIPTier.GOLD,
        notes="Cold-chain pharma exporter. Needs Envirotainer RKN active temperature management.",
    )

    enq_1 = CustomerEnquiry.objects.create(
        customer=cust_1,
        enquiry_number="FLY-2026-1001",
        full_name="Dr. Sameer Joshi",
        email="sameer.joshi@example.com",
        phone="+91 98200 11223",
        enquiry_type=EnquiryType.FLIGHT,
        subject="Business Class Flight Mumbai to London Heathrow",
        message="Require 2 round-trip business class tickets for travel next month on British Airways or Emirates. Needs flexible dates.",
        destination="London (LHR)",
        travel_date=date.today() + timedelta(days=25),
        num_travelers="2",
        priority=EnquiryPriority.HIGH,
        status=EnquiryStatus.IN_PROGRESS,
        target_department=dept_ops,
        assigned_team=team_flt_ops,
        assigned_employee=p_emp,
    )
    EnquiryNote.objects.create(
        enquiry=enq_1,
        author=u_emp,
        note="Contacted Dr. Joshi. Confirmed preference for Emirates via Dubai with 2-hour layover. Quotation sent.",
        status_at_time=EnquiryStatus.IN_PROGRESS,
    )

    enq_2 = CustomerEnquiry.objects.create(
        customer=cust_2,
        enquiry_number="FLY-2026-1002",
        full_name="Meera & Siddharth Roy",
        email="meera.roy@example.com",
        phone="+91 98111 44556",
        enquiry_type=EnquiryType.HOLIDAY,
        subject="5-Day Maldives Honeymoon Overwater Villa Package",
        message="Looking for an all-inclusive overwater pool villa with return seaplane transfers for honeymoon.",
        destination="Maldives",
        travel_date=date.today() + timedelta(days=40),
        num_travelers="2",
        priority=EnquiryPriority.URGENT,
        status=EnquiryStatus.ASSIGNED,
        target_department=dept_cr,
        assigned_team=team_holidays,
        assigned_employee=p_rahul,
    )

    enq_3 = CustomerEnquiry.objects.create(
        customer=cust_3,
        enquiry_number="FLY-2026-1003",
        full_name="Aditya Singhal",
        email="aditya.s@fintech-corp.com",
        phone="+91 99887 66554",
        enquiry_type=EnquiryType.CHARTER,
        subject="Private Heavy Jet Charter Mumbai to Dubai",
        message="Executive delegation of 8 directors traveling for Middle East Tech Summit. Requesting Bombardier Global 6000 charter quotation.",
        destination="Dubai (DXB)",
        travel_date=date.today() + timedelta(days=14),
        num_travelers="8",
        priority=EnquiryPriority.URGENT,
        status=EnquiryStatus.IN_PROGRESS,
        target_department=dept_ops,
        assigned_team=team_vip_jet,
        assigned_employee=p_tl,
    )

    enq_4 = CustomerEnquiry.objects.create(
        customer=cust_4,
        enquiry_number="FLY-2026-1004",
        full_name="Kavita Iyer",
        email="kavita.iyer@example.com",
        phone="+91 97654 32109",
        enquiry_type=EnquiryType.VISA,
        subject="UK 2-Year Multi-Entry Business Visa Assistance",
        message="Require urgent document check and VFS premium appointment assistance for UK business visa.",
        destination="United Kingdom",
        priority=EnquiryPriority.MEDIUM,
        status=EnquiryStatus.NEW,
        target_department=dept_cr,
    )

    enq_5 = CustomerEnquiry.objects.create(
        customer=cust_5,
        enquiry_number="FLY-2026-1005",
        full_name="Rajiv Menon",
        email="rajiv.m@logistics-corp.com",
        phone="+91 98450 99887",
        enquiry_type=EnquiryType.CARGO,
        subject="Pharma Air Cargo Freight Mumbai to Frankfurt",
        message="5 tons cold-chain (+2°C to +8°C) temperature validated pharmaceutical consignment booking.",
        destination="Frankfurt (FRA)",
        priority=EnquiryPriority.HIGH,
        status=EnquiryStatus.COMPLETED,
        target_department=dept_cargo,
        assigned_team=team_cargo,
        assigned_employee=p_admin,
        internal_notes="Shipment confirmed on Lufthansa Cargo flight LH8221 with active Envirotainer unit.",
    )
    print(f"  [+] Created {Customer.objects.count()} Customers and {CustomerEnquiry.objects.count()} Linked Enquiries.")

    # =========================================================
    # 9. SYSTEM APP: TASKS
    # =========================================================
    print("\n[*] 9/12 Seeding Operational Tasks...")
    Task.objects.all().delete()

    Task.objects.create(
        title="Issue E-Tickets for Dr. Sameer Joshi (EK-501 & EK-001)",
        description="Process GDS ticket issuance and email PDF e-ticket with seat allocation 02A/02B.",
        assigned_to=p_emp,
        assigned_by=u_tl,
        department=dept_ops,
        team=team_flt_ops,
        related_enquiry=enq_1,
        priority=EnquiryPriority.HIGH,
        due_date=date.today() + timedelta(days=2),
        status=TaskStatus.IN_PROGRESS,
    )

    Task.objects.create(
        title="Confirm Seaplane Slot for Maldives Honeymoon (FLY-2026-1002)",
        description="Coordinate with Trans Maldivian Airways dispatch for Male to resort seaplane connection.",
        assigned_to=p_rahul,
        assigned_by=u_dm,
        department=dept_cr,
        team=team_holidays,
        related_enquiry=enq_2,
        priority=EnquiryPriority.URGENT,
        due_date=date.today() + timedelta(days=1),
        status=TaskStatus.TODO,
    )

    Task.objects.create(
        title="Review Weekly Capacity Headroom & SLA Compliance",
        description="Audit all active enquiries, pending transfer requests, and team workload balances.",
        assigned_to=p_dm,
        assigned_by=u_super,
        department=dept_ops,
        priority=EnquiryPriority.MEDIUM,
        due_date=date.today() + timedelta(days=4),
        status=TaskStatus.TODO,
    )
    print(f"  [+] Created {Task.objects.count()} Operational Tasks.")

    # =========================================================
    # 10. SYSTEM APP: WORK TRANSFERS & APPROVALS
    # =========================================================
    print("\n[*] 10/12 Seeding Work Transfers & Approvals...")
    TransferRequest.objects.all().delete()

    TransferRequest.objects.create(
        enquiry=enq_1,
        current_employee=p_emp,
        target_employee=p_priya,
        target_department=dept_cr,
        reason="Customer also requires Schengen and UK visa assistance for upcoming European tour.",
        status=TransferRequestStatus.PENDING,
    )

    TransferRequest.objects.create(
        enquiry=enq_3,
        current_employee=p_emp,
        target_employee=p_tl,
        target_department=dept_ops,
        reason="VIP Jet request exceeds standard ticketing authority limits. Escalated to Team Lead.",
        status=TransferRequestStatus.APPROVED,
        approver=u_dm,
        actioned_at=timezone.now() - timedelta(days=1),
    )
    print(f"  [+] Created {TransferRequest.objects.count()} Transfer Requests.")

    # =========================================================
    # Notifications & Audit Logs
    print("\n[*] 11/12 Seeding Notifications, Assignment Logs & Audit History...")
    Notification.objects.all().delete()
    AuditLog.objects.all().delete()
    AssignmentLog.objects.all().delete()

    # Assignment Decision Logs
    AssignmentLog.objects.create(
        enquiry=enq_1,
        employee=p_emp,
        assignment_method='automatic',
        matched_department=dept_ops,
        matched_sub_department=sub_flights,
        matched_team=team_flt_ops,
        matched_skills='Flight Booking, Amadeus',
        employee_capacity_at_time=8,
        employee_active_load_at_time=1,
        employee_workload_score_at_time=12,
        status='assigned',
        notes='Automated skills & capacity matching engine'
    )
    AssignmentLog.objects.create(
        enquiry=enq_2,
        employee=p_rahul,
        assignment_method='automatic',
        matched_department=dept_cr,
        matched_sub_department=sub_tours,
        matched_team=team_holidays,
        matched_skills='Holiday Packages, Luxury Resorts',
        employee_capacity_at_time=8,
        employee_active_load_at_time=1,
        employee_workload_score_at_time=12,
        status='assigned',
        notes='Automated skills & capacity matching engine'
    )
    AssignmentLog.objects.create(
        enquiry=enq_3,
        employee=p_tl,
        assigned_by=u_dm,
        assignment_method='override',
        matched_department=dept_ops,
        matched_sub_department=sub_flights,
        matched_team=team_vip_jet,
        matched_skills='Emergency Re-routing, VIP Charter',
        employee_capacity_at_time=10,
        employee_active_load_at_time=1,
        employee_workload_score_at_time=10,
        status='assigned',
        notes='Supervisory escalation for VIP Heavy Jet Charter'
    )

    # Notifications
    Notification.objects.create(
        recipient=u_emp,
        notification_type=NotificationType.ENQUIRY_ASSIGNED,
        title="New Case Assigned: Dr. Sameer Joshi",
        message="You have been assigned enquiry FLY-2026-1001 for Business Class Flights.",
        is_read=False,
    )
    Notification.objects.create(
        recipient=u_tl,
        notification_type=NotificationType.TRANSFER_REQUEST,
        title="Transfer Request Pending Review",
        message="Employee Dev Kapoor requested work transfer for enquiry FLY-2026-1001.",
        is_read=False,
    )
    Notification.objects.create(
        recipient=u_super,
        notification_type=NotificationType.SYSTEM_ALERT,
        title="SLA Alert: High Priority Case",
        message="Enquiry FLY-2026-1003 requires executive approval within 12 hours.",
        is_read=True,
    )

    # System Settings
    setting = SystemSetting.get_settings()
    setting.platform_name = "Flyway India"
    setting.support_email = "support@flyway.in"
    setting.auto_assignment_enabled = True
    setting.email_notifications_enabled = True
    setting.default_capacity = 10
    setting.sla_high_hours = 12
    setting.sla_urgent_hours = 4
    setting.save()

    # Audit Logs
    AuditLog.objects.create(
        user=u_super,
        action="SYSTEM_INIT",
        target_model="SystemSetting",
        target_id=str(setting.id),
        description="Flyway workspace database initialized and verified.",
        previous_value="",
        new_value="Status: Healthy, Seed Completed",
        reason="System deployment & initialization",
        ip_address="System/Seed"
    )
    AuditLog.objects.create(
        user=u_dm,
        action="TRANSFER_APPROVAL",
        target_model="TransferRequest",
        target_id="2",
        description="Approved transfer of VIP Jet Charter enquiry to Team Leader.",
        previous_value="Current: Dev Kapoor",
        new_value="Assigned: Rohan Verma",
        reason="VIP charter authority requirement",
        ip_address="System/Seed"
    )
    print(f"  [+] Created {Notification.objects.count()} Notifications, {AssignmentLog.objects.count()} Assignment Logs, and {AuditLog.objects.count()} Audit Logs.")

    # =========================================================
    # 12. APP APP: CONTACT ENQUIRIES & NEWSLETTER
    # =========================================================
    print("\n[*] 12/12 Seeding Public Inquiries & Newsletter Subscribers...")
    ContactEnquiry.objects.all().delete()
    NewsletterSubscriber.objects.all().delete()

    ContactEnquiry.objects.create(
        full_name="Rajendra Prasad",
        email="rajendra.p@example.com",
        phone="+91 98333 77889",
        subject="Corporate Airline Ticket Tie-up",
        department="Operations",
        message="We are a technology firm in Pune with 500+ employees and wish to contract Flyway as our preferred corporate travel desk.",
        is_resolved=False,
    )

    NewsletterSubscriber.objects.create(
        full_name="Rohit Shetty",
        country="India",
        email="rohit.shetty@example.com",
        phone="+91 98222 33445",
        is_active=True,
    )
    NewsletterSubscriber.objects.create(
        full_name="Sarah Jenkins",
        country="United Kingdom",
        email="sarah.j@example.co.uk",
        phone="+44 7700 900123",
        is_active=True,
    )
    print(f"  [+] Created {ContactEnquiry.objects.count()} Contact Inquiries and {NewsletterSubscriber.objects.count()} Newsletter Subscribers.")

    print("\n================================================================")
    print("  [SUCCESS] Flyway India Database Seeding Completed Successfully! ")
    print("================================================================")
    print("Default Test User Credentials:")
    print(f"  1. Super Admin:        superadmin      / {DEFAULT_PASSWORD}")
    print(f"  2. Admin:              admin_user      / {DEFAULT_PASSWORD}")
    print(f"  3. Department Manager: dept_manager    / {DEFAULT_PASSWORD}")
    print(f"  4. Team Leader:        team_leader     / {DEFAULT_PASSWORD}")
    print(f"  5. Employee:           employee_agent  / {DEFAULT_PASSWORD}")
    print(f"  6. Intern:             intern_user     / {DEFAULT_PASSWORD}")
    print("================================================================\n")


if __name__ == '__main__':
    seed_database()
