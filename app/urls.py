from django.urls import path
from . import views

urlpatterns = [
    # Public Site Routes
    path('', views.home, name='home'),
    path('robots.txt', views.robots_txt, name='robots_txt'),
    path('contact/', views.contact, name='contact'),
    path('submit-enquiry/', views.submit_enquiry, name='submit_enquiry'),
    path('subscribe-newsletter/', views.subscribe_newsletter, name='subscribe_newsletter'),
    path('legal/', views.legal, name='legal'),
    path('legal/cancellation-refund/', views.cancellation_refund, name='cancellation_refund'),
    path('legal/cookie-policy/', views.cookie_policy, name='cookie_policy'),
    path('legal/disclaimer/', views.disclaimer, name='disclaimer'),
    path('legal/privacy-policy/', views.privacy_policy, name='privacy_policy'),
    path('legal/terms-conditions/', views.terms_conditions, name='terms_conditions'),
]
