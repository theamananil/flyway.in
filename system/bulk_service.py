"""
system/bulk_service.py
Bulk CSV import & export service for Customers, Employees, and operational entities.
"""
import io
import csv
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from system.models import (
    Customer,
    VIPTier,
    EmployeeProfile,
    Role,
    Department,
    AuditLog,
)


def generate_sample_customer_csv():
    """Generates a downloadable sample CSV template for customer onboarding."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['full_name', 'email', 'phone', 'company_name', 'city_country', 'vip_tier', 'notes'])
    writer.writerow(['Vikramaditya Roy', 'vikram.roy@example.com', '+91 9876543210', 'Roy Enterprises', 'Mumbai, India', 'gold', 'Frequent business jet traveler'])
    writer.writerow(['Sarah Jenkins', 'sarah.j@globaltech.com', '+44 20 7946 0912', 'GlobalTech UK', 'London, UK', 'platinum_vip', 'Prefers Emirates First Class'])
    writer.writerow(['Aarav Sharma', 'aarav.sharma@example.in', '+91 9123456780', '', 'New Delhi, India', 'standard', 'Family holiday package bookings'])
    return output.getvalue()


def generate_sample_employee_csv():
    """Generates a downloadable sample CSV template for employee onboarding."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['username', 'email', 'first_name', 'last_name', 'role', 'department_code', 'job_title', 'skills', 'capacity', 'password'])
    writer.writerow(['rohit_flight', 'rohit.v@flyway.in', 'Rohit', 'Verma', 'employee', 'OPS', 'Senior Flight Ticketing Specialist', 'Amadeus GDS, Sabre, Domestic Ticketing', '12', 'Flyway2026!'])
    writer.writerow(['ananya_visa', 'ananya.m@flyway.in', 'Ananya', 'Menon', 'employee', 'CR', 'Schengen & UK Visa Consultant', 'Schengen Visa, UK Visa, Document Legalization', '10', 'Flyway2026!'])
    writer.writerow(['karan_lead', 'karan.s@flyway.in', 'Karan', 'Singh', 'team_leader', 'CARGO', 'Air Cargo Operations Lead', 'IATA Cargo, Cold Chain, DG Certified', '15', 'Flyway2026!'])
    return output.getvalue()


def import_customers_from_csv(file_obj, imported_by=None):
    """
    Parses and imports customer records from a CSV file.
    Returns a dict with success_count, updated_count, and list of error messages.
    """
    if hasattr(file_obj, 'read'):
        content = file_obj.read()
        if isinstance(content, bytes):
            content = content.decode('utf-8-sig', errors='replace')
    else:
        content = file_obj

    reader = csv.DictReader(io.StringIO(content))
    success_count = 0
    updated_count = 0
    errors = []

    valid_tiers = {tier.value: tier.value for tier in VIPTier}

    for row_idx, row in enumerate(reader, start=2):
        name = (row.get('full_name') or '').strip()
        email = (row.get('email') or '').strip().lower()
        phone = (row.get('phone') or '').strip()
        company = (row.get('company_name') or '').strip()
        city_country = (row.get('city_country') or '').strip()
        vip_raw = (row.get('vip_tier') or 'standard').strip().lower()
        notes = (row.get('notes') or '').strip()

        if not name or not email:
            errors.append(f"Row {row_idx}: 'full_name' and 'email' are required fields.")
            continue

        vip_tier = valid_tiers.get(vip_raw, VIPTier.STANDARD)

        try:
            with transaction.atomic():
                customer, created = Customer.objects.get_or_create(
                    email=email,
                    defaults={
                        'full_name': name,
                        'phone': phone,
                        'company_name': company,
                        'city_country': city_country,
                        'vip_tier': vip_tier,
                        'notes': notes,
                    }
                )
                if not created:
                    customer.full_name = name
                    if phone:
                        customer.phone = phone
                    if company:
                        customer.company_name = company
                    if city_country:
                        customer.city_country = city_country
                    customer.vip_tier = vip_tier
                    if notes:
                        customer.notes = f"{customer.notes}\n{notes}".strip()
                    customer.save()
                    updated_count += 1
                else:
                    success_count += 1

                if imported_by:
                    AuditLog.objects.create(
                        user=imported_by,
                        action='BULK_IMPORT_CUSTOMER',
                        target_model='Customer',
                        target_id=str(customer.id),
                        description=f"{'Created' if created else 'Updated'} customer {customer.full_name} ({customer.email}) via CSV bulk import.",
                    )
        except Exception as e:
            errors.append(f"Row {row_idx} ({email}): {str(e)}")

    return {
        'success_count': success_count,
        'updated_count': updated_count,
        'errors': errors,
    }


def import_employees_from_csv(file_obj, imported_by=None):
    """
    Parses and creates User + EmployeeProfile records from a CSV file.
    """
    if hasattr(file_obj, 'read'):
        content = file_obj.read()
        if isinstance(content, bytes):
            content = content.decode('utf-8-sig', errors='replace')
    else:
        content = file_obj

    reader = csv.DictReader(io.StringIO(content))
    success_count = 0
    errors = []

    valid_roles = {role.value: role.value for role in Role}

    for row_idx, row in enumerate(reader, start=2):
        username = (row.get('username') or '').strip().lower()
        email = (row.get('email') or '').strip().lower()
        first_name = (row.get('first_name') or '').strip()
        last_name = (row.get('last_name') or '').strip()
        role_raw = (row.get('role') or 'employee').strip().lower()
        dept_code = (row.get('department_code') or '').strip().upper()
        job_title = (row.get('job_title') or '').strip()
        skills = (row.get('skills') or '').strip()
        capacity_raw = (row.get('capacity') or '10').strip()
        password = (row.get('password') or 'FlywayDevDemo#2026').strip()

        if not username or not email:
            errors.append(f"Row {row_idx}: 'username' and 'email' are required.")
            continue

        if User.objects.filter(username=username).exists():
            errors.append(f"Row {row_idx}: Username '{username}' already exists.")
            continue

        if User.objects.filter(email=email).exists():
            errors.append(f"Row {row_idx}: Email '{email}' is already registered.")
            continue

        role = valid_roles.get(role_raw, Role.EMPLOYEE)
        try:
            capacity = max(1, int(capacity_raw))
        except ValueError:
            capacity = 10

        dept = None
        if dept_code:
            dept = Department.objects.filter(code__iexact=dept_code).first() or Department.objects.filter(name__icontains=dept_code).first()

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )
                profile = EmployeeProfile.objects.create(
                    user=user,
                    role=role,
                    department=dept,
                    job_title=job_title or f"{first_name} {last_name}".strip(),
                    skills=skills,
                    capacity=capacity,
                )
                success_count += 1

                if imported_by:
                    AuditLog.objects.create(
                        user=imported_by,
                        action='BULK_IMPORT_EMPLOYEE',
                        target_model='EmployeeProfile',
                        target_id=str(profile.id),
                        description=f"Created employee {user.username} ({user.email}) in role {role} via CSV bulk import.",
                    )
        except Exception as e:
            errors.append(f"Row {row_idx} ({username}): {str(e)}")

    return {
        'success_count': success_count,
        'errors': errors,
    }
