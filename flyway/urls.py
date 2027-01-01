"""
URL configuration for flyway project.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import include, path, re_path
from django.shortcuts import render
from flyway.sitemaps import StaticViewSitemap
from about import views as about_views
from services import views as services_views
from app import views as app_views
from system import views as system_views

sitemaps = {
    'static': StaticViewSitemap,
}


def error_404(request, exception=None):
    return render(request, '404.html', status=404)


def error_500(request):
    return render(request, '500.html', status=500)


urlpatterns = [
    # Standard Django Admin
    path('admin/', admin.site.urls),

    # SEO Sitemap & Robots
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    path('robots.txt', app_views.robots_txt, name='robots_txt_root'),

    # Public Enquiry & Customer Self-Service Portal
    path('enquiry/', system_views.public_enquiry_view, name='public_enquiry'),
    path('book/', system_views.public_enquiry_view, name='public_book_shortcut'),
    path('portal/', system_views.customer_portal_track, name='portal_root'),
    path('portal/dashboard/<str:enquiry_number>/', system_views.customer_portal_dashboard, name='portal_dashboard'),
    path('portal/note/<str:enquiry_number>/', system_views.customer_portal_add_note, name='portal_add_note'),

    # Internal Workspace Dashboard (/dashboard/...)
    path('dashboard/', include('system.urls')),

    # Public Top-Level Target Architecture Routes
    path('destinations/', services_views.destinations, name='destinations_root'),
    path('careers/', about_views.careers, name='careers_root'),
    path('partners/', about_views.partner, name='partners_root'),
    path('partner/', about_views.partner, name='partner_root'),

    # Direct Legal Shortcuts
    path('privacy/', app_views.privacy_policy, name='privacy_policy_shortcut'),
    path('terms/', app_views.terms_conditions, name='terms_conditions_shortcut'),
    path('cancellation/', app_views.cancellation_refund, name='cancellation_shortcut'),
    path('refund-policy/', app_views.cancellation_refund, name='refund_policy_shortcut'),
    path('cookie-policy/', app_views.cookie_policy, name='cookie_policy_shortcut'),
    path('disclaimer/', app_views.disclaimer, name='disclaimer_shortcut'),

    # App-Level Routing
    path('about/', include('about.urls')),
    path('services/', include('services.urls')),
    path('', include('app.urls')),
]

if settings.DEBUG:
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += [re_path(r'^.*$', error_404)]

handler404 = 'flyway.urls.error_404'
handler500 = 'flyway.urls.error_500'
