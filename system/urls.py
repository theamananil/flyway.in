from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('login/', views.dashboard_login, name='dashboard_login'),
    path('logout/', views.dashboard_logout, name='dashboard_logout'),

    # Target Internal Dashboard URLs
    path('', views.dashboard_home, name='dashboard_home'),
    path('search/', views.global_search_view, name='dashboard_search'),
    path('tasks/', views.tasks_view, name='dashboard_tasks'),
    path('tasks/<int:id>/', views.task_detail_view, name='dashboard_task_detail'),
    path('enquiries/', views.enquiries_view, name='dashboard_enquiries'),
    path('enquiries/<str:id>/', views.enquiry_detail_view, name='dashboard_enquiry_detail'),
    path('enquiries/<str:id>/invoice/', views.enquiry_invoice_view, name='dashboard_enquiry_invoice'),
    path('assignments/', views.assignments_view, name='dashboard_assignments'),
    path('assignments/<int:id>/', views.assignment_detail_view, name='dashboard_assignment_detail'),
    path('approvals/', views.approvals_view, name='dashboard_approvals'),
    path('employees/', views.employees_view, name='dashboard_employees'),
    path('employees/<int:id>/', views.employee_detail_view, name='dashboard_employee_detail'),
    path('employees/bulk-import/', views.bulk_import_employees_view, name='dashboard_employees_bulk_import'),
    path('employees/sample-csv/', views.sample_employee_csv_view, name='dashboard_employees_sample_csv'),
    path('departments/', views.departments_view, name='dashboard_departments'),
    path('departments/<int:id>/', views.department_detail_view, name='dashboard_department_detail'),
    path('sub-departments/', views.sub_departments_view, name='dashboard_sub_departments'),
    path('sub-departments/<int:id>/', views.sub_department_detail_view, name='dashboard_sub_department_detail'),
    path('teams/', views.teams_view, name='dashboard_teams'),
    path('teams/<int:id>/', views.team_detail_view, name='dashboard_team_detail'),
    path('customers/', views.customers_view, name='dashboard_customers'),
    path('customers/<int:id>/', views.customer_detail_view, name='dashboard_customer_detail'),
    path('customers/bulk-import/', views.bulk_import_customers_view, name='dashboard_customers_bulk_import'),
    path('customers/sample-csv/', views.sample_customer_csv_view, name='dashboard_customers_sample_csv'),
    path('documents/upload/', views.customer_document_upload_view, name='dashboard_document_upload'),
    path('documents/<int:id>/delete/', views.customer_document_delete_view, name='dashboard_document_delete'),
    path('reports/', views.reports_view, name='dashboard_reports'),
    path('notifications/', views.notifications_view, name='dashboard_notifications'),
    path('profile/', views.profile_view, name='dashboard_profile'),
    path('settings/', views.settings_view, name='dashboard_settings'),
    path('audit-logs/', views.audit_logs_view, name='dashboard_audit_logs'),
]
