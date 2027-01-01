from django.db import models
from django.utils.text import slugify


class ServiceCategory(models.TextChoices):
    """Standardized service identifiers for business taxonomy and future automated duty assignments."""
    FLIGHT_BOOKING = 'flight_booking', 'Flight Booking'
    HOTEL_RESERVATIONS = 'hotel_reservations', 'Hotel Reservations'
    HOLIDAY_PACKAGES = 'holiday_packages', 'Holiday Packages'
    DESTINATIONS = 'destinations', 'Destinations & Tours'
    VISA_ASSISTANCE = 'visa_assistance', 'Visa Assistance'
    CHARTER_SERVICES = 'charter_services', 'Charter Services'
    CARGO_LOGISTICS = 'cargo_logistics', 'Cargo & Logistics'


class DestinationSectionHeader(models.Model):
    title = models.CharField(max_length=200, default='Where Do You Want To Go?')
    subtitle = models.CharField(max_length=300, blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Destination Section Header'
        verbose_name_plural = 'Destination Section Header'

    def __str__(self):
        return self.title


class DestinationCategory(models.Model):
    name = models.CharField(max_length=100, help_text='Tab label, e.g. Domestic (India)')
    slug = models.SlugField(max_length=100, unique=True, help_text='Filter key used in filtering e.g. domestic')
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('sort_order', 'name')
        verbose_name = 'Destination Category / Filter Tab'
        verbose_name_plural = 'Destination Categories / Filter Tabs'

    def __str__(self):
        return self.name


class Destination(models.Model):
    CATEGORY_CHOICES = [
        ('popular', 'Popular'),
        ('domestic', 'Domestic'),
        ('international', 'International'),
        ('adventure', 'Adventure'),
        ('luxury', 'Luxury'),
    ]
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, blank=True, default='')
    location = models.CharField(max_length=150)
    category = models.CharField(
        max_length=100,
        default='international',
        help_text='Filter category slug e.g. popular, domestic, international, adventure'
    )
    duration = models.CharField(max_length=80, blank=True, default='5 Days / 4 Nights')
    price_from = models.PositiveIntegerField(help_text='Price in INR')
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.8)
    badge = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    highlights = models.TextField(
        blank=True,
        help_text='Enter each highlight on a new line.'
    )
    best_time_to_visit = models.CharField(max_length=100, blank=True, default='October to March')
    inclusions = models.TextField(
        blank=True,
        help_text='Enter each inclusion on a new line (e.g. 5-Star Stay, Airport Transfers, Breakfast).'
    )
    image = models.ImageField(upload_to='destinations/', blank=True, null=True, help_text='Upload destination cover photo')
    is_popular = models.BooleanField(default=False, verbose_name='Popular Destination', help_text='Tick box to highlight as a popular destination')
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'name')
        verbose_name = 'Destination'
        verbose_name_plural = 'Destinations'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug_candidate = base_slug
            counter = 1
            while Destination.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug_candidate
        super().save(*args, **kwargs)

    @property
    def cover_image(self):
        if self.image:
            return self.image.url
        return ''

    @property
    def highlight_list(self):
        if self.highlights:
            return [h.strip() for h in self.highlights.splitlines() if h.strip()]
        return [
            f"Scenic tours and iconic landmarks in {self.name}",
            "Luxury hand-picked accommodations",
            "Dedicated 24/7 private concierge and airport transfers",
        ]

    @property
    def inclusion_list(self):
        if self.inclusions:
            return [i.strip() for i in self.inclusions.splitlines() if i.strip()]
        return ["Luxury Stay", "Daily Breakfast", "Sightseeing Transfers", "English Speaking Guide", "24/7 Support"]


class HolidayPackage(models.Model):
    """Curated holiday packages with detailed itineraries, pricing, and bookings."""
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, blank=True, default='')
    destination = models.ForeignKey(
        Destination,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='packages'
    )
    destination_name = models.CharField(max_length=150, blank=True)
    duration = models.CharField(max_length=80, default='6 Days / 5 Nights')
    price = models.PositiveIntegerField(help_text='Price in INR per person')
    discount_price = models.PositiveIntegerField(null=True, blank=True, help_text='Discounted price in INR')
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.9)
    badge = models.CharField(max_length=80, blank=True, default='Bestseller')
    overview = models.TextField(blank=True)
    highlights = models.TextField(blank=True, help_text='Enter each highlight on a new line.')
    inclusions = models.TextField(blank=True, help_text='Enter each inclusion on a new line.')
    exclusions = models.TextField(blank=True, help_text='Enter each exclusion on a new line.')
    itinerary = models.TextField(blank=True, help_text='Day-wise itinerary summary.')
    image = models.ImageField(upload_to='holiday_packages/', blank=True, null=True)
    is_featured = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'title')
        verbose_name = 'Holiday Package'
        verbose_name_plural = 'Holiday Packages'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug_candidate = base_slug
            counter = 1
            while HolidayPackage.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug_candidate
        if self.destination and not self.destination_name:
            self.destination_name = self.destination.name
        super().save(*args, **kwargs)

    @property
    def description(self):
        return self.overview

    @property
    def cover_image(self):
        if self.image:
            return self.image.url
        if self.destination and self.destination.image:
            return self.destination.image.url
        return ''

    @property
    def highlight_list(self):
        if self.highlights:
            return [h.strip() for h in self.highlights.splitlines() if h.strip()]
        return ["Premium 5-Star Resort Accommodation", "Private Chauffeured Sightseeing", "Custom Curated Itinerary"]

    @property
    def inclusion_list(self):
        if self.inclusions:
            return [i.strip() for i in self.inclusions.splitlines() if i.strip()]
        return ["Accommodation", "Daily Breakfast & Dinners", "Airport Transfers", "Entry Tickets & Taxes"]

    @property
    def exclusion_list(self):
        if self.exclusions:
            return [e.strip() for e in self.exclusions.splitlines() if e.strip()]
        return ["Personal Expenses & Tips", "Optional Adventure Activities", "Travel Insurance"]


class HotelCategory(models.Model):
    name = models.CharField(max_length=150, help_text='Hotel category name e.g. Budget Hotels')
    slug = models.SlugField(max_length=160, blank=True, default='')
    discount_badge = models.CharField(max_length=100, blank=True, help_text='Badge label e.g. Up to 20% Off or Corporate Rates')
    description = models.TextField(help_text='Short description of the category')
    features = models.TextField(
        blank=True,
        help_text='Enter each feature on a new line e.g.\nFree WiFi\nDaily Housekeeping\n24-hour Reception'
    )
    image = models.ImageField(upload_to='hotel_categories/', blank=True, null=True, help_text='Upload category image')
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'name')
        verbose_name = 'Hotel Category'
        verbose_name_plural = 'Hotel Categories'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug_candidate = base_slug
            counter = 1
            while HotelCategory.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug_candidate
        super().save(*args, **kwargs)

    @property
    def feature_list(self):
        return [f.strip() for f in self.features.splitlines() if f.strip()]

    @property
    def cover_image(self):
        if self.image:
            return self.image.url
        return ''


class VisaCountry(models.Model):
    """Visa advisory, documentation requirements, and processing information."""
    country_name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, blank=True, default='')
    visa_type = models.CharField(max_length=150, default='Tourist & Business Visa')
    processing_time = models.CharField(max_length=80, default='3 - 5 Working Days')
    validity = models.CharField(max_length=100, default='30 - 90 Days')
    fee_from = models.PositiveIntegerField(help_text='Starting service fee in INR', default=4500)
    badge = models.CharField(max_length=60, blank=True, default='Fast-Track Available')
    description = models.TextField(blank=True)
    requirements = models.TextField(
        blank=True,
        help_text='Enter each required document on a new line (e.g. Valid Passport (6 months), Passport Size Photographs, Bank Statements).'
    )
    image = models.ImageField(upload_to='visas/', blank=True, null=True)
    is_popular = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'country_name')
        verbose_name = 'Visa Country'
        verbose_name_plural = 'Visa Countries'

    def __str__(self):
        return f"{self.country_name} ({self.visa_type})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.country_name)
            slug_candidate = base_slug
            counter = 1
            while VisaCountry.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug_candidate
        super().save(*args, **kwargs)

    @property
    def requirement_list(self):
        if self.requirements:
            return [r.strip() for r in self.requirements.splitlines() if r.strip()]
        return [
            "Original Passport valid for at least 6 months from travel date",
            "Recent 2 Passport-sized photographs with white background",
            "Confirmed return flight itinerary & hotel voucher",
            "Last 6 months updated bank statement with seal & signature",
            "Covering letter detailing purpose of visit",
        ]

    @property
    def cover_image(self):
        if self.image:
            return self.image.url
        return ''


class CharterAircraft(models.Model):
    """Private aviation aircraft fleet specifications and booking options."""
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, blank=True, default='')
    aircraft_type = models.CharField(
        max_length=100,
        default='Heavy Jet',
        help_text='e.g. Heavy Jet, Super Midsize, Midsize Jet, Light Jet, Turboprop, Helicopter'
    )
    passenger_capacity = models.CharField(max_length=50, default='8 - 14 Passengers')
    speed = models.CharField(max_length=50, default='850 km/h', blank=True)
    range_km = models.CharField(max_length=50, default='6,500 km', blank=True)
    price_per_hour = models.CharField(max_length=80, blank=True, default='On Request')
    badge = models.CharField(max_length=60, blank=True, default='VIP Executive')
    description = models.TextField(blank=True)
    features = models.TextField(
        blank=True,
        help_text='Enter each cabin feature on a new line (e.g. Full Bed Configuration, High-Speed Satellite Wi-Fi, Flight Attendant).'
    )
    image = models.ImageField(upload_to='charters/', blank=True, null=True)
    is_featured = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'name')
        verbose_name = 'Charter Aircraft'
        verbose_name_plural = 'Charter Aircraft Fleet'

    def __str__(self):
        return f"{self.name} ({self.aircraft_type})"

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug_candidate = base_slug
            counter = 1
            while CharterAircraft.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug_candidate
        super().save(*args, **kwargs)

    @property
    def feature_list(self):
        if self.features:
            return [f.strip() for f in self.features.splitlines() if f.strip()]
        return [
            "Dedicated VIP Cabin Crew & Gourmet Dining",
            "High-Speed Satellite In-Flight Connectivity",
            "Direct Ramp Access & Expedited Private Jet Terminals",
            "Fully Reclining Executive Leather Seats",
        ]

    @property
    def cover_image(self):
        if self.image:
            return self.image.url
        return ''


class CargoServiceOption(models.Model):
    """Air freight, charter cargo, and specialized logistics service options."""
    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, blank=True, default='')
    delivery_speed = models.CharField(max_length=80, default='24 - 48 Hours Global')
    capacity = models.CharField(max_length=80, default='Up to 100+ Tons', blank=True)
    badge = models.CharField(max_length=60, blank=True, default='Priority Freight')
    description = models.TextField(blank=True)
    features = models.TextField(
        blank=True,
        help_text='Enter each capability on a new line (e.g. Temperature Controlled, Dangerous Goods Certified, Real-Time GPS Tracking).'
    )
    image = models.ImageField(upload_to='cargo/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('sort_order', 'title')
        verbose_name = 'Cargo Service Option'
        verbose_name_plural = 'Cargo Service Options'

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug_candidate = base_slug
            counter = 1
            while CargoServiceOption.objects.filter(slug=slug_candidate).exclude(pk=self.pk).exists():
                slug_candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug_candidate
        super().save(*args, **kwargs)

    @property
    def feature_list(self):
        if self.features:
            return [f.strip() for f in self.features.splitlines() if f.strip()]
        return [
            "Real-time GPS Milestone Tracking & Telemetry",
            "IATA & DG Certified Freight Handling",
            "Customs Clearance & Bonded Warehousing",
            "Door-to-Door & Airport-to-Airport Logistics",
        ]

    @property
    def cover_image(self):
        if self.image:
            return self.image.url
        return ''


class ServiceEnquiry(models.Model):
    ROOM_TYPE_CHOICES = [
        ('', 'Not specified'),
        ('single', 'Single Room'),
        ('double', 'Double Room'),
        ('suite', 'Suite'),
        ('family', 'Family Room'),
    ]

    service_category = models.CharField(
        max_length=50,
        choices=ServiceCategory.choices,
        default=ServiceCategory.FLIGHT_BOOKING,
        help_text='Structured category identifier for auto-routing and assignment'
    )
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    service = models.CharField(max_length=150)
    destination = models.CharField(max_length=150, blank=True)
    travel_date = models.DateField(null=True, blank=True, help_text='Preferred travel date')
    num_travelers = models.CharField(max_length=10, blank=True, help_text='Number of travelers')
    room_type = models.CharField(max_length=20, choices=ROOM_TYPE_CHOICES, blank=True, default='')
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ('-created_at',)
        verbose_name = 'Service Enquiry'
        verbose_name_plural = 'Service Enquiries'

    def __str__(self):
        return f'{self.full_name} — {self.service}'
