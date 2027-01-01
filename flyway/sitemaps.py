from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticViewSitemap(Sitemap):
    priority = 0.8
    changefreq = 'weekly'

    def items(self):
        return [
            ('home', 1.0, 'daily'),
            ('contact', 0.9, 'monthly'),
            ('about', 0.8, 'monthly'),
            ('team', 0.8, 'monthly'),
            ('careers', 0.8, 'weekly'),
            ('partner', 0.8, 'monthly'),
            ('services', 0.9, 'weekly'),
            ('destinations', 0.9, 'weekly'),
            ('holiday_packages', 0.9, 'weekly'),
            ('hotel_reservations', 0.9, 'weekly'),
            ('flight_booking', 0.9, 'weekly'),
            ('visa_assistance', 0.9, 'weekly'),
            ('charter_services', 0.9, 'weekly'),
            ('cargo_logistics', 0.9, 'weekly'),
            ('legal', 0.5, 'yearly'),
            ('cancellation_refund', 0.5, 'yearly'),
            ('cookie_policy', 0.5, 'yearly'),
            ('disclaimer', 0.5, 'yearly'),
            ('privacy_policy', 0.5, 'yearly'),
            ('terms_conditions', 0.5, 'yearly'),
        ]

    def location(self, item):
        return reverse(item[0])

    def priority(self, item):
        return item[1]

    def changefreq(self, item):
        return item[2]
