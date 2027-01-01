from django.urls import path
from . import views

urlpatterns = [
    path('', views.about, name='about'),
    path('team/', views.teams, name='team'),
    path('careers/', views.careers, name='careers'),
    path('partner/', views.partner, name='partner'),
    path('partners/', views.partner, name='partners'),
    path('apply/', views.submit_application, name='submit_application'),
    path('partner/enquiry/', views.submit_partner_enquiry, name='submit_partner_enquiry'),
]
