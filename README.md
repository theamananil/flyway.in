<div align="center">

<img src="https://img.shields.io/badge/-FLYWAY%20INDIA-0A2540?style=for-the-badge&labelColor=0A2540" height="46" alt="Flyway India" />

### ✈️ Enterprise Aviation, Travel Operations & Intelligent Workflow Management Platform

<p>
  <em>Production-grade Django 6.0 + Tailwind CSS web platform engineered for luxury travel bookings, private jet charters, air cargo logistics, and automated internal duty allocation — featuring an intelligent 12-step multi-attribute assignment engine, self-service customer tracking portal, supervisory work transfer approval system, granular 6-tier RBAC, full CRUD administrative workspaces, operational business intelligence reports with Chart.js analytics, and immutable security audit logging.</em>
</p>

<br/>

<img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
<img src="https://img.shields.io/badge/django-6.0%2B-092E20?style=flat-square&logo=django&logoColor=white" alt="Django" />
<img src="https://img.shields.io/badge/frontend-Tailwind%20CSS-38B2AC?style=flat-square&logo=tailwind-css&logoColor=white" alt="Tailwind CSS" />
<img src="https://img.shields.io/badge/charts-Chart.js-FF6384?style=flat-square&logo=chartdotjs&logoColor=white" alt="Chart.js" />
<img src="https://img.shields.io/badge/tests-187%20passed-success?style=flat-square" alt="Tests" />
<img src="https://img.shields.io/badge/database-SQLite%20%2F%20PostgreSQL-4479A1?style=flat-square&logo=sqlite&logoColor=white" alt="Database" />
<img src="https://img.shields.io/badge/email-Resend%20%2F%20SMTP-black?style=flat-square&logo=resend&logoColor=white" alt="Resend" />
<img src="https://img.shields.io/badge/license-MIT-blue?style=flat-square" alt="License" />
<img src="https://img.shields.io/badge/status-production--ready-success?style=flat-square" alt="Status" />

<br/><br/>

<table>
<tr>
<td align="center" width="20%"><b>29</b><br/><sub>Data Models</sub></td>
<td align="center" width="20%"><b>4</b><br/><sub>Django Apps</sub></td>
<td align="center" width="20%"><b>6</b><br/><sub>Workspace Roles</sub></td>
<td align="center" width="20%"><b>194</b><br/><sub>Automated Tests</sub></td>
<td align="center" width="20%"><b>MIT</b><br/><sub>Licensed</sub></td>
</tr>
</table>

<br/>

**[ 🌟 Overview ](#-overview)** · **[ ⚡ Key Features ](#-key-features)** · **[ 📸 UI Showcase ](#-application-screenshots--visual-ui-showcase)** · **[ 🏗️ Architecture ](#-project-architecture)** · **[ 🧬 Data Structure & ERD ](#-data-structure--database-architecture)** · **[ 🏢 Workspace & RBAC ](#-workspace-architecture--rbac)** · **[ 🗄️ Data Models ](#-data-models--schema)** · **[ 🔗 URL Routing ](#-url-endpoints--routing-reference)** · **[ 🚀 Quick Start ](#-getting-started)** · **[ 👨‍💻 Author ](#-author--contact)**

</div>

<br/>

---

## 📖 Table of Contents

<details open>
<summary><b>Click to expand / collapse</b></summary>
<br/>

- [🌟 Overview](#-overview)
- [⚡ Key Features](#-key-features)
  - [1. Public Travel & Aviation Portals](#1-public-travel--aviation-portals)
  - [2. Customer Self-Service Portal & Real-Time Tracking](#2-customer-self-service-portal--real-time-tracking)
  - [3. Intelligent 12-Step Work Assignment Engine](#3-intelligent-12-step-work-assignment-engine)
  - [4. Full-Spectrum Operations Workspace & CRUD Management](#4-full-spectrum-operations-workspace--crud-management)
  - [5. Work Transfer & Supervisory Approval Hierarchy](#5-work-transfer--supervisory-approval-hierarchy)
  - [6. Operational Analytics & Business Intelligence (Chart.js)](#6-operational-analytics--business-intelligence-chartjs)
  - [7. Security, Role-Based Access Control & Audit Trails](#7-security-role-based-access-control--audit-trails)
  - [8. Unified Multi-Provider Email Architecture](#8-unified-multi-provider-email-architecture)
- [📸 Application Screenshots & Visual UI Showcase](#-application-screenshots--visual-ui-showcase)
  - [Platform Preview](#platform-preview)
  - [1. Homepage & Public Touchpoints](#1-homepage--public-touchpoints-screenshots-home)
  - [2. Services Hub & Vertical Portals](#2-services-hub--vertical-portals-screenshots-services)
    - [Services Hub Overview](#services-hub-overview-screenshots-services)
    - [Flight Bookings & GDS Portal](#flight-bookings--gds-portal-screenshots-servicesflight-booking)
    - [Curated Holiday Packages](#curated-holiday-packages-screenshots-servicesholiday-packages)
    - [Luxury Hotel Reservations](#luxury-hotel-reservations-screenshots-serviceshotel-reservations)
    - [Visa Assistance & Concierge](#visa-assistance--concierge-screenshots-servicesvisa-assistance)
    - [Private Jet & VIP Helicopter Charters](#private-jet--vip-helicopter-charters-screenshots-servicescharter-services)
    - [Air Cargo & Cold-Chain Logistics](#air-cargo--cold-chain-logistics-screenshots-servicescargo-logistics)
    - [Destinations Catalog & Explorer](#destinations-catalog--explorer-screenshots-servicesdestinations)
  - [3. Customer Self-Service Tracking Portal](#3-customer-self-service-tracking-portal-screenshots-portal)
  - [4. About Us, Team, Careers & Partnerships](#4-about-us-team-careers--partnerships-screenshots-about)
    - [About Company Story & Mission](#about-company-story--mission-screenshots-about)
    - [Leadership & Operations Personnel Roster](#leadership--operations-personnel-roster-screenshots-aboutteam)
    - [Career Opportunities & Job Applications](#career-opportunities--job-applications-screenshots-aboutcareers)
    - [B2B Airline & Travel Partnership Program](#b2b-airline--travel-partnership-program-screenshots-aboutpartner)
  - [5. Contact & Support Desk](#5-contact--support-desk-screenshots-contact)
  - [6. Legal & Regulatory Compliance Hub](#6-legal--regulatory-compliance-hub-screenshots-legal)
  - [7. Internal Operations Workspace & 6-Role Dashboard](#7-internal-operations-workspace--6-role-dashboard-screenshots-dashboard)
    - [Staff Authentication](#staff-authentication-screenshots-dashboardloginpng)
    - [Super Admin Command Center (23 Views)](#-super-admin-command-center-23-views--screenshotdashboardsuperadmin)
    - [Admin Workspace (21 Views)](#-admin-workspace-21-views--screenshotdashboardadmin)
    - [Department Manager Workspace (21 Views)](#-department-manager-workspace-21-views--screenshotdashboardmanager)
    - [Team Leader Workspace (17 Views)](#-team-leader-workspace-17-views--screenshotdashboardteam-leader)
    - [Employee Agent Workspace (14 Views)](#-employee-agent-workspace-14-views--screenshotdashboardemployee)
    - [Intern / Trainee Workspace (15 Views)](#-intern--trainee-workspace-15-views--screenshotdashboardintern)
  - [8. Dynamic XML Sitemap & Discovery](#8-dynamic-xml-sitemap--discovery-screenshots-sitemapxmlpng)
- [⚡ Advanced Feature Intelligence & Roadmap Deliverables (Delivered)](#-advanced-feature-intelligence--roadmap-deliverables)
- [🔮 Next Phase Roadmap & Planned Expansions](#-next-phase-roadmap--planned-expansions)
- [🏗️ Project Architecture](#-project-architecture)
  - [Layered System Architecture](#layered-system-architecture)
  - [End-to-End Workflow & Service Pipeline](#end-to-end-workflow--service-pipeline)
- [🧬 Data Structure & Database Architecture](#-data-structure--database-architecture)
  - [Complete Database Schema & Entity-Relationship Diagram (ERD)](#complete-database-schema--entity-relationship-diagram-erd)
  - [Relational Integrity & Architectural Highlights](#relational-integrity--architectural-highlights)
- [🏢 Workspace Architecture & RBAC](#-workspace-architecture--rbac)
  - [The 6 System Roles](#the-6-system-roles)
  - [Permission Matrix](#permission-matrix)
- [🗄️ Data Models & Schema](#-data-models--schema)
  - [1. `system` — Internal Workspace, CRM & Workflow Engine (13 Models)](#1-system--internal-workspace-crm--workflow-engine-13-models)
  - [2. `services` — Travel, Flights, Charters & Cargo (9 Models)](#2-services--travel-flights-charters--cargo-9-models)
  - [3. `about` — Company, Team & Careers (4 Models)](#3-about--company-team--careers-4-models)
  - [4. `app` — Core Leads & Compliance (2 Models)](#4-app--core-leads--compliance-2-models)
- [🔗 URL Endpoints & Routing Reference](#-url-endpoints--routing-reference)
  - [Unified Internal Dashboard (`/dashboard/*`)](#unified-internal-dashboard-dashboard)
  - [Customer Self-Service Portal (`/portal/*`)](#customer-self-service-portal-portal)
  - [Public Travel, Aviation & Booking Pages](#public-travel-aviation--booking-pages)
  - [Public Form Submissions](#public-form-submissions)
  - [SEO & Legal Shortcuts](#seo--legal-shortcuts)
- [🛠️ Tech Stack & UI Framework](#-tech-stack--ui-framework)
- [📁 Project Structure](#-project-structure)
- [🚀 Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Database Setup & Automated Seeding](#database-setup--automated-seeding)
  - [Running Automated Tests (187 Tests)](#running-automated-tests-187-tests)
  - [Running the Development Server](#running-the-development-server)
- [🔑 Default Seed Credentials & Safety Guards](#-default-seed-credentials--safety-guards)
- [📧 Unified Email Architecture (Resend & SMTP)](#-unified-email-architecture-resend--smtp)
- [🌐 Production Deployment & Security](#-production-deployment--security)
- [📜 License](#-license)
- [👨‍💻 Author & Contact](#-author--contact)

</details>

<br/>

---

## 🌟 Overview

> **Flyway India** is an enterprise-grade Django web platform delivering full-spectrum consumer travel catalogs and private aviation services, backed by a **self-service customer portal (`/portal/`)** and an **intelligent internal operations workspace (`/dashboard/`)**.

All internal organization personnel enter through a single unified route (`/dashboard/`), where the platform renders role-tailored queues, tasks, workload gauges, interactive Chart.js analytics, and comprehensive modal-driven CRUD administrative controls without role-prefixed URLs. Customers access real-time case tracking, timeline communication notes, and quote reviews seamlessly via passwordless token-authenticated portals.

The core operations engine automates the entire inquiry lifecycle: from public submission and automated skills-based agent allocation to supervisory work reassignments, multi-tier approvals, SLA monitoring, operational BI reports, and immutable audit trails.

<br/>

---

## ⚡ Key Features

### 1. Public Travel & Aviation Portals
- **Flight Bookings & GDS Inquiries**: Commercial flight reservation desk for domestic and international itineraries.
- **Curated Holiday Packages & Destination Catalogs**: Category-filtered tours (Popular, Domestic, International, Adventure, Luxury) with day-wise itineraries, inclusions/exclusions, pricing in INR, and cover images.
- **Luxury Hotel Reservations**: Tiered accommodation categories (Budget, Business, 5-Star Luxury Resorts, Boutique Stays) with amenity badges.
- **Visa Concierge & Document Advisory**: Country-specific e-Visa and standard sticker visa guidance (UAE, UK, Schengen Europe, Singapore) with requirement checklists.
- **Private Jet & Helicopter Charters**: Aircraft fleet specifications (Heavy Jets, Super Midsize, Helicopters) with passenger capacity, range, cruising speed, and VIP requests.
- **Air Cargo & Cold-Chain Logistics**: Certified air freight handling for temperature-controlled pharma (+2°C to +8°C) and IATA dangerous goods.
- **Career Openings & Secure Application**: Live job board with resume uploads whitelisted for `.pdf`, `.doc`, `.docx` with 5MB max payload limits.
- **Spam-Protected Contact & Lead Capture**: Django ModelForms with honeypot fields (`website_hp`) and IP/session sliding-window rate limiting.

### 2. Customer Self-Service Portal & Real-Time Tracking
- **Passwordless Tracking Lookup (`/portal/track/`)**: Clients look up enquiry status instantly using Reference Number (e.g. `FLY-2026-1001`) and email, or direct secure tokens (`/portal/dashboard/<ref>/?token=...`).
- **Live Status Stepper**: Visual 5-stage progress indicator (`Received` $\to$ `Assigned` $\to$ `In Progress` $\to$ `Quotation / Review` $\to$ `Completed`).
- **Handling Specialist Details**: Live visibility into the assigned consultant, designation, and operations desk.
- **Interactive Follow-Up Notes (`/portal/note/<ref>/`)**: Customers can post questions or additional requirements directly from their portal dashboard, creating `EnquiryNote` records, alerting assigned agents via in-app `Notification`, and logging `AuditLog` entries.
- **Automated Customer Status Emails**: Dispatches status change notices (`send_customer_status_update_email`) and receipt confirmations (`send_customer_enquiry_receipt_email`) with direct tracking links.

### 3. Intelligent 12-Step Work Assignment Engine
Unlike basic round-robin mechanisms, Flyway evaluates incoming customer inquiries across a **12-step decision pipeline**:
```text
New Customer Enquiry (Public / Dashboard Intake)
       ↓
Auto-Resolve or Create Customer CRM Profile
       ↓
Identify Service Category (Flights, Holidays, Visas, Charters, Cargo)
       ↓
Match Target Department & Sub-Department
       ↓
Identify Operational Team & Target Job Function
       ↓
Match Required Skills Matrix (e.g. Amadeus, Schengen, Cold Chain)
       ↓
Filter Out Unavailable Staff (On Leave, Busy, Offline, Inactive)
       ↓
Filter Out Employees At Maximum Capacity Ceilings
       ↓
Calculate Real-Time Workload Scores (Active Cases vs Capacity)
       ↓
Apply Priority Weighting (Urgent / VIP Escalation)
       ↓
Select Optimal Best-Available Employee
       ↓
Assign & Recalculate Live Workload Headroom
       ↓
Dispatch In-App Notification & Customer/Staff Transactional Emails
       ↓
Record Immutable Assignment Audit Log
```

### 4. Full-Spectrum Operations Workspace & CRUD Management
- **Unified Role-Tailored Command Center**: `/dashboard/` provides live KPI summary widgets, urgent action queues, recent activity streams, and dynamic workload alerts.
- **End-to-End CRUD Workflows**:
  - **Departments**: Create new organizational units, edit metadata, assign department managers, and safely delete empty departments.
  - **Sub-Departments**: Create specialized divisions, edit codes, and manage parent department relations.
  - **Teams**: Create operational execution squads, appoint team leads, and manage member rosters.
  - **Employees**: Complete onboarding modal (creating `auth.User` + `EmployeeProfile`), role assignment, skill matrix definition, capacity thresholds, and status toggles.
  - **Customers & CRM**: Add customers with VIP tier categorization (`STANDARD`, `SILVER`, `GOLD`, `PLATINUM`), view 360° booking histories, and spawn direct cases.
  - **Tasks**: Create operational duty items, assign due dates, update progress (`TODO`, `IN_PROGRESS`, `REVIEW`, `COMPLETED`), and attach them to cases.
  - **Enquiries**: Lifecycle state machine updates, internal agent notes, follow-up scheduling, and reassignment desk.
- **Dark Luxury Aviation Aesthetic**: Refined Tailwind CSS palette with deep navy accents (`#0A2540`, `#0F172A`), warm gold highlights (`#D4AF37`, `#F3CA59`), modern typography (`Plus Jakarta Sans`, `Outfit`), and accessible modal dialogs.

### 5. Work Transfer & Supervisory Approval Hierarchy
When employees need to escalate or reassign cases (due to domain expertise, overload, or leave):
- Employees submit formal transfer requests specifying target staff/department, priority, and justification.
- **Team Leaders** review and approve/reject intra-team transfers.
- **Department Managers** review and approve cross-team and inter-departmental transfers.
- Rejections enforce **mandatory feedback notes** back to the requesting agent.
- Approvals automatically reassign the case, update both staff members' workload scores, notify affected parties, and log state deltas.

### 6. Operational Analytics & Business Intelligence (Chart.js)
- **Interactive Chart.js Visualizations**: Real-time doughnut charts for case status distributions and bar charts for department workload utilization.
- **Workload Meters & Headroom Gauges**: Department-wide and team-wide capacity utilization progress bars with health badges (`Optimal`, `Moderate`, `Heavy`, `Overloaded`).
- **Active Duty Staff Roster**: Live visibility of case loads, capacity limits, and available headroom slots.
- **Case Volume & Automation Efficiency**: Breakdown of automated vs manual vs supervisor-overridden allocations.
- **Transfer & Reallocation Metrics**: Transfer volume, pending approval counts, and approval/rejection rates.
- **One-Click CSV Data Export**: Streamed CSV reports for operational metrics and audit trails.

### 7. Security, Role-Based Access Control & Audit Trails
- **Immutable Audit Trail**: Captures `user`, `action`, `target_model`, `target_id`, `previous_value`, `new_value`, `reason`, `ip_address`, and timestamp.
- **Fine-Grained 6-Role RBAC**: Enforced via custom view decorators (`@require_roles`, `@require_admin_access`, `@require_manager_access`).
- **Hardened Production Security**: Strict-origin referrer policy, HSTS headers, secure session/CSRF cookie toggles, and X-Frame-Options protection.

### 8. Unified Multi-Provider Email Architecture
- **Unified Email Service (`system/email_service.py`)**: Abstracted transactional mail provider supporting **Resend API**, **SMTP**, and development **Console** backends.
- **HTML + Plain-Text Templates**: Formatted customer booking confirmations, passwordless tracking links, internal assignment alerts, task dispatch notices, and transfer approvals.
- **In-App Notification Center (`/dashboard/notifications/`)**: Real-time unread badge counts, mark-as-read toggles, and bulk cleanup tools.

<br/>

---

---

## 📸 Application Screenshots & Visual UI Showcase

<div align="center">

> Explore the visual journey of **Flyway India** across all public travel portals, customer self-service tracking interfaces, multi-vertical booking engines, and internal 6-tier role-based operational workspaces.

<br/>

### Platform Preview

<p align="center">
  <img src="screenshot/demo.png" alt="Flyway India Platform Overview" width="100%" />
</p>

</div>

<br/>

### 🏠 1. Homepage & Public Touchpoints (`screenshot/home/`)

The public-facing portal combines luxury aviation branding with dynamic flight search widgets, package discovery cards, trust metrics, and newsletter subscriptions.

<div align="center">

#### Hero Banner & Live Booking Ingress
<p align="center">
  <img src="screenshot/home/1.png" alt="Homepage - Hero Section & Search Desk" width="100%" />
</p>

#### Multi-Service Catalog & Featured Offerings
<p align="center">
  <img src="screenshot/home/2.png" alt="Homepage - Service Showcase & Flight Deals" width="100%" />
</p>

#### Operational Excellence & Experience Statistics
<p align="center">
  <img src="screenshot/home/3.png" alt="Homepage - Why Choose Flyway & Performance Stats" width="100%" />
</p>

#### Curated Destinations & Private Jet Highlights
<p align="center">
  <img src="screenshot/home/4.png" alt="Homepage - Curated Destinations & Fleet Showcase" width="100%" />
</p>

#### Verified Client Testimonials & Trust Badges
<p align="center">
  <img src="screenshot/home/5.png" alt="Homepage - Client Testimonials & Reviews" width="100%" />
</p>

#### Aviation Industry Insights & Travel News
<p align="center">
  <img src="screenshot/home/6.png" alt="Homepage - Latest Aviation Articles & News" width="100%" />
</p>

#### Enterprise Footer & Navigation Hub
<p align="center">
  <img src="screenshot/home/7.png" alt="Homepage - Footer & Regulatory Links" width="100%" />
</p>

#### Newsletter Subscription Desk
<p align="center">
  <img src="screenshot/home/newsletter.png" alt="Homepage - Newsletter Lead Capture" width="100%" />
</p>

</div>

<br/>

---

### ✈️ 2. Services Hub & Vertical Portals (`screenshot/services/`)

Flyway provides dedicated verticals for flights, holiday packages, luxury hotels, visas, private jet charters, cargo freight, and destination guides.

#### Services Hub Overview (`screenshot/services/`)

<div align="center">

<p align="center">
  <img src="screenshot/services/1.png" alt="Services Hub - Hero & Service Matrix" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/2.png" alt="Services Hub - Commercial & Private Aviation" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/3.png" alt="Services Hub - Cargo & Concierge Solutions" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/4.png" alt="Services Hub - Booking Support & SLA Guarantee" width="100%" />
</p>

</div>

<br/>

#### Flight Bookings & GDS Portal (`screenshot/services/flight-booking/`)

<div align="center">

<p align="center">
  <img src="screenshot/services/flight-booking/1.png" alt="Flight Booking - Search Engine & Route Selection" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/flight-booking/2.png" alt="Flight Booking - Fare Classes & Cabin Selection" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/flight-booking/3.png" alt="Flight Booking - Passenger Details & Special Requests" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/flight-booking/4.png" alt="Flight Booking - Add-on Services & Baggage Options" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/flight-booking/5.png" alt="Flight Booking - Instant Inquiry Confirmation" width="100%" />
</p>

</div>

<br/>

#### Curated Holiday Packages (`screenshot/services/holiday-packages/`)

<div align="center">

<p align="center">
  <img src="screenshot/services/holiday-packages/1.png" alt="Holiday Packages - Category Filter Tabs & Highlights" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/holiday-packages/2.png" alt="Holiday Packages - Package Grid & Pricing in INR" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/holiday-packages/3.png" alt="Holiday Packages - Day-wise Itinerary & Inclusions" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/holiday-packages/4.png" alt="Holiday Packages - Detailed Package Inclusions & Exclusions" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/holiday-packages/5.png" alt="Holiday Packages - Tour Customization Desk" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/holiday-packages/6.png" alt="Holiday Packages - Booking & Traveler Details" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/holiday-packages/7.png" alt="Holiday Packages - Package Reservation Summary" width="100%" />
</p>

</div>

<br/>

#### Luxury Hotel Reservations (`screenshot/services/hotel-reservations/`)

<div align="center">

<p align="center">
  <img src="screenshot/services/hotel-reservations/1.png" alt="Hotel Reservations - Tiered Stays & Resort Catalog" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/hotel-reservations/2.png" alt="Hotel Reservations - 5-Star Luxury & Boutique Features" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/hotel-reservations/3.png" alt="Hotel Reservations - Amenities & Room Category Filters" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/hotel-reservations/4.png" alt="Hotel Reservations - VIP Guest Perks & Inclusions" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/hotel-reservations/5.png" alt="Hotel Reservations - Reservation Intake Form" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/hotel-reservations/6.png" alt="Hotel Reservations - Booking Desk & Contact Concierge" width="100%" />
</p>

</div>

<br/>

#### Visa Assistance & Concierge (`screenshot/services/visa-assistance/`)

<div align="center">

<p align="center">
  <img src="screenshot/services/visa-assistance/1.png" alt="Visa Assistance - Global Country Directory" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/visa-assistance/2.png" alt="Visa Assistance - Country Visa Guidelines & Processing Times" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/visa-assistance/3.png" alt="Visa Assistance - Document Checklists & Requirements" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/visa-assistance/4.png" alt="Visa Assistance - Fee Structure & Embassy Protocols" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/visa-assistance/5.png" alt="Visa Assistance - Online Application & Document Upload" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/visa-assistance/6.png" alt="Visa Assistance - Case Review & Submission Desk" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/visa-assistance/7.png" alt="Visa Assistance - Dedicated Visa Specialist Assignment" width="100%" />
</p>

</div>

<br/>

#### Private Jet & VIP Helicopter Charters (`screenshot/services/charter-services/`)

<div align="center">

<p align="center">
  <img src="screenshot/services/charter-services/1.png" alt="Charter Services - Aircraft Fleet & Specs" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/charter-services/2.png" alt="Charter Services - Heavy Jets, Midsize & Helicopters" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/charter-services/3.png" alt="Charter Services - Range, Capacity & Cruising Speed" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/charter-services/4.png" alt="Charter Services - VIP Itinerary & Custom Flight Planner" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/charter-services/5.png" alt="Charter Services - On-Demand Charter Quote Request" width="100%" />
</p>

</div>

<br/>

#### Air Cargo & Cold-Chain Logistics (`screenshot/services/cargo-logistics/`)

<div align="center">

<p align="center">
  <img src="screenshot/services/cargo-logistics/1.png" alt="Cargo Logistics - Temperature-Controlled Freight" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/cargo-logistics/2.png" alt="Cargo Logistics - Cold-Chain Pharma & Dangerous Goods" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/cargo-logistics/3.png" alt="Cargo Logistics - IATA Certified Handling & Fleet" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/cargo-logistics/4.png" alt="Cargo Logistics - Customs Clearance & Express Cargo" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/cargo-logistics/5.png" alt="Cargo Logistics - Freight Inquiry & Weight Calculator" width="100%" />
</p>

</div>

<br/>

#### Destinations Catalog & Explorer (`screenshot/services/destinations/`)

<div align="center">

<p align="center">
  <img src="screenshot/services/destinations/1.png" alt="Destinations - Destination Directory & Categories" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/destinations/2.png" alt="Destinations - International & Domestic Highlights" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/destinations/3.png" alt="Destinations - Rating, Pricing & Duration Badges" width="100%" />
</p>
<p align="center">
  <img src="screenshot/services/destinations/4.png" alt="Destinations - Destination Inquiry & Travel Guide" width="100%" />
</p>

</div>

<br/>

---

### 🔍 3. Customer Self-Service Tracking Portal (`screenshot/portal/`)

The customer portal (`/portal/`) allows clients to track inquiry progress in real time with passwordless token lookups, 5-stage progression steppers, handling specialist details, and interactive follow-up notes.

<div align="center">

#### Passwordless Tracking Lookup (`/portal/track/`)
<p align="center">
  <img src="screenshot/portal/1.png" alt="Customer Portal - Tracker Lookup & Reference Entry" width="100%" />
</p>

#### Live Customer Dashboard & 5-Stage Status Stepper
<p align="center">
  <img src="screenshot/portal/2.png" alt="Customer Portal - Live Status Progression Stepper" width="100%" />
</p>

#### Assigned Travel Specialist & Operational Desk
<p align="center">
  <img src="screenshot/portal/3.png" alt="Customer Portal - Specialist Details & Direct Communication" width="100%" />
</p>

#### Itinerary Details & Service Specifications
<p align="center">
  <img src="screenshot/portal/4.png" alt="Customer Portal - Booking Specifications & Traveler Information" width="100%" />
</p>

#### Interactive Customer Timeline & Follow-Up Notes
<p align="center">
  <img src="screenshot/portal/5.png" alt="Customer Portal - Customer Notes & Communication Feed" width="100%" />
</p>

#### Submitting Customer Follow-Up Inquiries
<p align="center">
  <img src="screenshot/portal/6.png" alt="Customer Portal - Post Follow-up Message Modal" width="100%" />
</p>

#### Quotation & Itinerary Review View
<p align="center">
  <img src="screenshot/portal/7.png" alt="Customer Portal - Quote Review & Approval Stage" width="100%" />
</p>

#### Completed Case Summary & Travel Confirmation
<p align="center">
  <img src="screenshot/portal/8.png" alt="Customer Portal - Completed Booking Summary" width="100%" />
</p>

#### Responsive Mobile & Tablet Tracking Experience
<p align="center">
  <img src="screenshot/portal/9.png" alt="Customer Portal - Mobile Responsive View" width="100%" />
</p>

</div>

<br/>

---

### 👥 4. About Us, Team, Careers & Partnerships (`screenshot/about/`)

#### About Company Story & Mission (`screenshot/about/`)

<div align="center">

<p align="center">
  <img src="screenshot/about/1.png" alt="About - Hero Section & Company Vision" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/2.png" alt="About - Aviation Heritage & Milestones" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/3.png" alt="About - Core Values & Safety Standards" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/4.png" alt="About - Global Network & Hubs" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/5.png" alt="About - Fleet & Operations Infrastructure" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/6.png" alt="About - Client Trust & Certifications" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/7.png" alt="About - Leadership Overview & Contact Desk" width="100%" />
</p>

</div>

<br/>

#### Leadership & Operations Personnel Roster (`screenshot/about/team/`)

<div align="center">

<p align="center">
  <img src="screenshot/about/team/1.png" alt="Team - Executive Leadership & Management Roster" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/team/2.png" alt="Team - Aviation Operations & Fleet Specialists" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/team/3.png" alt="Team - VIP Concierge & Luxury Travel Planners" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/team/4.png" alt="Team - Air Cargo Logistics & Cold-Chain Officers" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/team/5.png" alt="Team - Visa & Regulatory Advisory Experts" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/team/6.png" alt="Team - Technology & Workflow Engineering Team" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/team/7.png" alt="Team - Customer Experience & Support Leads" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/team/8.png" alt="Team - Contact & Direct Advisory Connect" width="100%" />
</p>

</div>

<br/>

#### Career Opportunities & Job Applications (`screenshot/about/careers/`)

<div align="center">

<p align="center">
  <img src="screenshot/about/careers/1.png" alt="Careers - Life at Flyway & Culture" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/careers/2.png" alt="Careers - Open Positions & Department Filters" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/careers/3.png" alt="Careers - Job Details & Role Responsibilities" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/careers/4.png" alt="Careers - Candidate Requirements & Skill Matrix" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/careers/5.png" alt="Careers - Online Resume Application Form" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/careers/6.png" alt="Careers - Resume Upload & Validation Security" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/careers/7.png" alt="Careers - Application Receipt Confirmation" width="100%" />
</p>

</div>

<br/>

#### B2B Airline & Travel Partnership Program (`screenshot/about/partner/`)

<div align="center">

<p align="center">
  <img src="screenshot/about/partner/1.png" alt="Partnership - B2B Airline & Travel Agency Program" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/partner/2.png" alt="Partnership - Mutual Growth & Revenue Sharing Models" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/partner/3.png" alt="Partnership - Corporate Fleet & Logistics Alliance" width="100%" />
</p>
<p align="center">
  <img src="screenshot/about/partner/4.png" alt="Partnership - Partner Proposal Submission Form" width="100%" />
</p>

</div>

<br/>

---

### 📞 5. Contact & Support Desk (`screenshot/contact/`)

<div align="center">

<p align="center">
  <img src="screenshot/contact/1.png" alt="Contact - Head Office & Global Locations" width="100%" />
</p>
<p align="center">
  <img src="screenshot/contact/2.png" alt="Contact - 24/7 Operations Desk & Emergency Hotline" width="100%" />
</p>
<p align="center">
  <img src="screenshot/contact/3.png" alt="Contact - Rate-Limited & Honeypot-Protected Inquiry Form" width="100%" />
</p>
<p align="center">
  <img src="screenshot/contact/4.png" alt="Contact - Submission Confirmation & Auto-CRM Ticket" width="100%" />
</p>

</div>

<br/>

---

### ⚖️ 6. Legal & Regulatory Compliance Hub (`screenshot/legal/`)

<div align="center">

<p align="center">
  <img src="screenshot/legal/1.png" alt="Legal - Privacy Policy & Data Protection" width="100%" />
</p>
<p align="center">
  <img src="screenshot/legal/2.png" alt="Legal - Terms of Service & Aviation Regulations" width="100%" />
</p>
<p align="center">
  <img src="screenshot/legal/3.png" alt="Legal - Cancellation & Refund Policy" width="100%" />
</p>
<p align="center">
  <img src="screenshot/legal/4.png" alt="Legal - Cookie Policy & GDPR Compliance" width="100%" />
</p>
<p align="center">
  <img src="screenshot/legal/5.png" alt="Legal - Regulatory Disclaimers & Airline Liabilities" width="100%" />
</p>
<p align="center">
  <img src="screenshot/legal/6.png" alt="Legal - Intellectual Property & Copyright Notice" width="100%" />
</p>
<p align="center">
  <img src="screenshot/legal/7.png" alt="Legal - Compliance Contact & Grievance Officer" width="100%" />
</p>

</div>

<br/>

---

### 🏢 7. Internal Operations Workspace & 6-Role Dashboard (`screenshot/dashboard/`)

A single unified URL (`/dashboard/`) dynamically tailors queues, KPI gauges, Chart.js analytics, work transfers, and modal CRUD operations based on the authenticated employee's role.

#### Staff Authentication (`screenshot/dashboard/login.png`)

<div align="center">
<p align="center">
  <img src="screenshot/dashboard/login.png" alt="Unified Dashboard - Staff Login Portal" width="100%" />
</p>
</div>

<br/>

#### 👑 Super Admin Command Center (23 Views — `screenshot/dashboard/superadmin/`)

<details open>
<summary><b>Click to expand / collapse all 23 Super Admin views</b></summary>
<br/>

<div align="center">

| View # | Description | Preview |
| :---: | :--- | :--- |
| **01** | Super Admin Executive Command Center & KPI Overview | <img src="screenshot/dashboard/superadmin/1.png" alt="Superadmin - 01" width="100%" /> |
| **02** | Live Operational Queue & Urgent Action Desk | <img src="screenshot/dashboard/superadmin/2.png" alt="Superadmin - 02" width="100%" /> |
| **03** | Workload Allocation Meters & Organization Capacity | <img src="screenshot/dashboard/superadmin/3.png" alt="Superadmin - 03" width="100%" /> |
| **04** | Customer CRM Directory & VIP Tier Management | <img src="screenshot/dashboard/superadmin/4.png" alt="Superadmin - 04" width="100%" /> |
| **05** | Customer 360° Profile & Booking History | <img src="screenshot/dashboard/superadmin/5.png" alt="Superadmin - 05" width="100%" /> |
| **06** | Case Intake Management & Unified Enquiry Queue | <img src="screenshot/dashboard/superadmin/6.png" alt="Superadmin - 06" width="100%" /> |
| **07** | Enquiry Lifecycle Detail & Reassignment Desk | <img src="screenshot/dashboard/superadmin/7.png" alt="Superadmin - 07" width="100%" /> |
| **08** | Task Management, Due Dates & Milestone Tracker | <img src="screenshot/dashboard/superadmin/8.png" alt="Superadmin - 08" width="100%" /> |
| **09** | Task Modal Creation & Assignment Controls | <img src="screenshot/dashboard/superadmin/9.png" alt="Superadmin - 09" width="100%" /> |
| **10** | Work Transfer & Supervisory Reallocation Approval Desk | <img src="screenshot/dashboard/superadmin/10.png" alt="Superadmin - 10" width="100%" /> |
| **11** | Staff Directory & Global Employee Roster | <img src="screenshot/dashboard/superadmin/11.png" alt="Superadmin - 11" width="100%" /> |
| **12** | Employee Onboarding Modal & Role Assignment | <img src="screenshot/dashboard/superadmin/12.png" alt="Superadmin - 12" width="100%" /> |
| **13** | Employee Profile, Capacity Sliders & Skill Matrix | <img src="screenshot/dashboard/superadmin/13.png" alt="Superadmin - 13" width="100%" /> |
| **14** | Department Hierarchy & Unit Overview | <img src="screenshot/dashboard/superadmin/14.png" alt="Superadmin - 14" width="100%" /> |
| **15** | Department Creation Modal & Manager Appointment | <img src="screenshot/dashboard/superadmin/15.png" alt="Superadmin - 15" width="100%" /> |
| **16** | Sub-Department Management & Divisional Hierarchy | <img src="screenshot/dashboard/superadmin/16.png" alt="Superadmin - 16" width="100%" /> |
| **17** | Team Roster & Operational Squad Creation | <img src="screenshot/dashboard/superadmin/17.png" alt="Superadmin - 17" width="100%" /> |
| **18** | Assignment Roster & Live Load Headroom Analytics | <img src="screenshot/dashboard/superadmin/18.png" alt="Superadmin - 18" width="100%" /> |
| **19** | Chart.js Operational Analytics & BI Reports | <img src="screenshot/dashboard/superadmin/19.png" alt="Superadmin - 19" width="100%" /> |
| **20** | Immutable Security & Compliance Audit Log Hub | <img src="screenshot/dashboard/superadmin/20.png" alt="Superadmin - 20" width="100%" /> |
| **21** | System Settings, SLA Thresholds & Email Engine Controls | <img src="screenshot/dashboard/superadmin/21.png" alt="Superadmin - 21" width="100%" /> |
| **22** | Staff Notification Center & Real-Time Alerts | <img src="screenshot/dashboard/superadmin/22.png" alt="Superadmin - 22" width="100%" /> |
| **23** | User Account Profile & Security Settings | <img src="screenshot/dashboard/superadmin/23.png" alt="Superadmin - 23" width="100%" /> |

</div>

</details>

<br/>

#### 🛡️ Admin Workspace (21 Views — `screenshot/dashboard/admin/`)

<details>
<summary><b>Click to expand / collapse all 21 Admin views</b></summary>
<br/>

<div align="center">

| View # | Description | Preview |
| :---: | :--- | :--- |
| **01** | Admin Operations Dashboard & Key Metrics | <img src="screenshot/dashboard/admin/1.png" alt="Admin - 01" width="100%" /> |
| **02** | Active Enquiries Queue & Triage Filters | <img src="screenshot/dashboard/admin/2.png" alt="Admin - 02" width="100%" /> |
| **03** | Enquiry Detail & Case Timeline Management | <img src="screenshot/dashboard/admin/3.png" alt="Admin - 03" width="100%" /> |
| **04** | Manual Work Assignment & Allocation Desk | <img src="screenshot/dashboard/admin/4.png" alt="Admin - 04" width="100%" /> |
| **05** | Customer CRM Hub & Account Ledger | <img src="screenshot/dashboard/admin/5.png" alt="Admin - 05" width="100%" /> |
| **06** | Customer Detail & Case Initiation | <img src="screenshot/dashboard/admin/6.png" alt="Admin - 06" width="100%" /> |
| **07** | Task Planning & Operational Deliverables | <img src="screenshot/dashboard/admin/7.png" alt="Admin - 07" width="100%" /> |
| **08** | Task Detail & Progress Update Modal | <img src="screenshot/dashboard/admin/8.png" alt="Admin - 08" width="100%" /> |
| **09** | Transfer Request Review & Decision Desk | <img src="screenshot/dashboard/admin/9.png" alt="Admin - 09" width="100%" /> |
| **10** | Staff Directory & Role Configuration | <img src="screenshot/dashboard/admin/10.png" alt="Admin - 10" width="100%" /> |
| **11** | Staff Onboarding & Skill Definition | <img src="screenshot/dashboard/admin/11.png" alt="Admin - 11" width="100%" /> |
| **12** | Department Directory & Hierarchy Tree | <img src="screenshot/dashboard/admin/12.png" alt="Admin - 12" width="100%" /> |
| **13** | Department Detail & Sub-Department Mapping | <img src="screenshot/dashboard/admin/13.png" alt="Admin - 13" width="100%" /> |
| **14** | Sub-Department Management & Teams | <img src="screenshot/dashboard/admin/14.png" alt="Admin - 14" width="100%" /> |
| **15** | Operational Team Management & Leads | <img src="screenshot/dashboard/admin/15.png" alt="Admin - 15" width="100%" /> |
| **16** | Team Detail & Member Roster | <img src="screenshot/dashboard/admin/16.png" alt="Admin - 16" width="100%" /> |
| **17** | Workload Allocation Matrix & Headroom | <img src="screenshot/dashboard/admin/17.png" alt="Admin - 17" width="100%" /> |
| **18** | Analytics & Business Intelligence Dashboard | <img src="screenshot/dashboard/admin/18.png" alt="Admin - 18" width="100%" /> |
| **19** | Compliance Audit Trail & Export Utility | <img src="screenshot/dashboard/admin/19.png" alt="Admin - 19" width="100%" /> |
| **20** | Notification Center & Inbox | <img src="screenshot/dashboard/admin/20.png" alt="Admin - 20" width="100%" /> |
| **21** | Profile & Credentials Management | <img src="screenshot/dashboard/admin/21.png" alt="Admin - 21" width="100%" /> |

</div>

</details>

<br/>

#### 👔 Department Manager Workspace (21 Views — `screenshot/dashboard/manager/`)

<details>
<summary><b>Click to expand / collapse all 21 Department Manager views</b></summary>
<br/>

<div align="center">

| View # | Description | Preview |
| :---: | :--- | :--- |
| **01** | Department-Scoped Command Center & KPIs | <img src="screenshot/dashboard/manager/1.png" alt="Manager - 01" width="100%" /> |
| **02** | Department Case Queue & Triage Desk | <img src="screenshot/dashboard/manager/2.png" alt="Manager - 02" width="100%" /> |
| **03** | Case Detail & Departmental Note Feed | <img src="screenshot/dashboard/manager/3.png" alt="Manager - 03" width="100%" /> |
| **04** | Case Reallocation & Staff Assignment | <img src="screenshot/dashboard/manager/4.png" alt="Manager - 04" width="100%" /> |
| **05** | Customer CRM Profiles (Department Scope) | <img src="screenshot/dashboard/manager/5.png" alt="Manager - 05" width="100%" /> |
| **06** | Customer Detailed Case History | <img src="screenshot/dashboard/manager/6.png" alt="Manager - 06" width="100%" /> |
| **07** | Department Tasks & Operational Milestones | <img src="screenshot/dashboard/manager/7.png" alt="Manager - 07" width="100%" /> |
| **08** | Task Assignment & Deadline Management | <img src="screenshot/dashboard/manager/8.png" alt="Manager - 08" width="100%" /> |
| **09** | Inter-Department & Cross-Team Transfer Approvals | <img src="screenshot/dashboard/manager/9.png" alt="Manager - 09" width="100%" /> |
| **10** | Department Staff Roster & Availability | <img src="screenshot/dashboard/manager/10.png" alt="Manager - 10" width="100%" /> |
| **11** | Department Staff Capacity & Status Controls | <img src="screenshot/dashboard/manager/11.png" alt="Manager - 11" width="100%" /> |
| **12** | Department Structure & Sub-Divisions | <img src="screenshot/dashboard/manager/12.png" alt="Manager - 12" width="100%" /> |
| **13** | Sub-Department Management & Squads | <img src="screenshot/dashboard/manager/13.png" alt="Manager - 13" width="100%" /> |
| **14** | Operational Teams in Department | <img src="screenshot/dashboard/manager/14.png" alt="Manager - 14" width="100%" /> |
| **15** | Team Roster & Team Leader Assignment | <img src="screenshot/dashboard/manager/15.png" alt="Manager - 15" width="100%" /> |
| **16** | Department Workload & Headroom Meter | <img src="screenshot/dashboard/manager/16.png" alt="Manager - 16" width="100%" /> |
| **17** | Workload Allocation Matrix & Sliders | <img src="screenshot/dashboard/manager/17.png" alt="Manager - 17" width="100%" /> |
| **18** | Department Analytics & SLA Performance | <img src="screenshot/dashboard/manager/18.png" alt="Manager - 18" width="100%" /> |
| **19** | Department CSV Report Generation | <img src="screenshot/dashboard/manager/19.png" alt="Manager - 19" width="100%" /> |
| **20** | Manager Notifications & Assignment Alerts | <img src="screenshot/dashboard/manager/20.png" alt="Manager - 20" width="100%" /> |
| **21** | Personal Account Profile & Preferences | <img src="screenshot/dashboard/manager/21.png" alt="Manager - 21" width="100%" /> |

</div>

</details>

<br/>

#### 🎯 Team Leader Workspace (17 Views — `screenshot/dashboard/team leader/`)

<details>
<summary><b>Click to expand / collapse all 17 Team Leader views</b></summary>
<br/>

<div align="center">

| View # | Description | Preview |
| :---: | :--- | :--- |
| **01** | Team Leader Dashboard & Active Squad Queue | <img src="screenshot/dashboard/team%20leader/1.png" alt="Team Leader - 01" width="100%" /> |
| **02** | Team Enquiries Queue & Priority Triage | <img src="screenshot/dashboard/team%20leader/2.png" alt="Team Leader - 02" width="100%" /> |
| **03** | Team Case Detail & Timeline Notes | <img src="screenshot/dashboard/team%20leader/3.png" alt="Team Leader - 03" width="100%" /> |
| **04** | Intra-Team Work Assignment & Override | <img src="screenshot/dashboard/team%20leader/4.png" alt="Team Leader - 04" width="100%" /> |
| **05** | Customer CRM Directory (Team Scope) | <img src="screenshot/dashboard/team%20leader/5.png" alt="Team Leader - 05" width="100%" /> |
| **06** | Customer Profile & Booking History | <img src="screenshot/dashboard/team%20leader/6.png" alt="Team Leader - 06" width="100%" /> |
| **07** | Team Task List & Duty Deliverables | <img src="screenshot/dashboard/team%20leader/7.png" alt="Team Leader - 07" width="100%" /> |
| **08** | Task Detail & Status Progression | <img src="screenshot/dashboard/team%20leader/8.png" alt="Team Leader - 08" width="100%" /> |
| **09** | Intra-Team Transfer Approval Desk | <img src="screenshot/dashboard/team%20leader/9.png" alt="Team Leader - 09" width="100%" /> |
| **10** | Team Member Directory & Status Overview | <img src="screenshot/dashboard/team%20leader/10.png" alt="Team Leader - 10" width="100%" /> |
| **11** | Team Member Details & Capacity Stats | <img src="screenshot/dashboard/team%20leader/11.png" alt="Team Leader - 11" width="100%" /> |
| **12** | Team Hierarchy & Sub-Department Context | <img src="screenshot/dashboard/team%20leader/12.png" alt="Team Leader - 12" width="100%" /> |
| **13** | Team Member Roster & Performance Overview | <img src="screenshot/dashboard/team%20leader/13.png" alt="Team Leader - 13" width="100%" /> |
| **14** | Team Workload Roster & Available Slots | <img src="screenshot/dashboard/team%20leader/14.png" alt="Team Leader - 14" width="100%" /> |
| **15** | Workload Detail & Headroom Distribution | <img src="screenshot/dashboard/team%20leader/15.png" alt="Team Leader - 15" width="100%" /> |
| **16** | Team Notification Inbox & Activity Feed | <img src="screenshot/dashboard/team%20leader/16.png" alt="Team Leader - 16" width="100%" /> |
| **17** | Personal Account Profile & Security | <img src="screenshot/dashboard/team%20leader/17.png" alt="Team Leader - 17" width="100%" /> |

</div>

</details>

<br/>

#### 🧑‍💼 Employee Agent Workspace (14 Views — `screenshot/dashboard/employee/`)

<details>
<summary><b>Click to expand / collapse all 14 Employee Agent views</b></summary>
<br/>

<div align="center">

| View # | Description | Preview |
| :---: | :--- | :--- |
| **01** | Employee Agent Personal Workspace & KPIs | <img src="screenshot/dashboard/employee/1.png" alt="Employee - 01" width="100%" /> |
| **02** | Assigned Customer Cases Queue | <img src="screenshot/dashboard/employee/2.png" alt="Employee - 02" width="100%" /> |
| **03** | Case Detail, Status Stepper & Quote Builder | <img src="screenshot/dashboard/employee/3.png" alt="Employee - 03" width="100%" /> |
| **04** | Case Follow-Up Notes & Customer Communication | <img src="screenshot/dashboard/employee/4.png" alt="Employee - 04" width="100%" /> |
| **05** | Case Reassignment & Transfer Request Form | <img src="screenshot/dashboard/employee/5.png" alt="Employee - 05" width="100%" /> |
| **06** | Customer Directory & VIP Profile Views | <img src="screenshot/dashboard/employee/6.png" alt="Employee - 06" width="100%" /> |
| **07** | Customer 360° Profile & Booking Summary | <img src="screenshot/dashboard/employee/7.png" alt="Employee - 07" width="100%" /> |
| **08** | Assigned Tasks & Actionable To-Do Items | <img src="screenshot/dashboard/employee/8.png" alt="Employee - 08" width="100%" /> |
| **09** | Task Status Updates & Progress Notes | <img src="screenshot/dashboard/employee/9.png" alt="Employee - 09" width="100%" /> |
| **10** | My Work Transfer Requests & Approval Status | <img src="screenshot/dashboard/employee/10.png" alt="Employee - 10" width="100%" /> |
| **11** | Department & Team Directory Overview | <img src="screenshot/dashboard/employee/11.png" alt="Employee - 11" width="100%" /> |
| **12** | Personal Workload Meter & Capacity Status | <img src="screenshot/dashboard/employee/12.png" alt="Employee - 12" width="100%" /> |
| **13** | Personal Notifications & Dispatch Alerts | <img src="screenshot/dashboard/employee/13.png" alt="Employee - 13" width="100%" /> |
| **14** | Personal Profile, Password & Settings | <img src="screenshot/dashboard/employee/14.png" alt="Employee - 14" width="100%" /> |

</div>

</details>

<br/>

#### 🎓 Intern / Trainee Workspace (15 Views — `screenshot/dashboard/intern/`)

<details>
<summary><b>Click to expand / collapse all 15 Intern views</b></summary>
<br/>

<div align="center">

| View # | Description | Preview |
| :---: | :--- | :--- |
| **01** | Intern Trainee Workspace & Assigned Queue | <img src="screenshot/dashboard/intern/1.png" alt="Intern - 01" width="100%" /> |
| **02** | Intern Case Queue & Supervised Assignments | <img src="screenshot/dashboard/intern/2.png" alt="Intern - 02" width="100%" /> |
| **03** | Case Detail & Timeline Learning View | <img src="screenshot/dashboard/intern/3.png" alt="Intern - 03" width="100%" /> |
| **04** | Case Internal Notes Feed | <img src="screenshot/dashboard/intern/4.png" alt="Intern - 04" width="100%" /> |
| **05** | Case Status Update Modal | <img src="screenshot/dashboard/intern/5.png" alt="Intern - 05" width="100%" /> |
| **06** | Customer CRM Profiles (Read Access) | <img src="screenshot/dashboard/intern/6.png" alt="Intern - 06" width="100%" /> |
| **07** | Customer Booking Profile View | <img src="screenshot/dashboard/intern/7.png" alt="Intern - 07" width="100%" /> |
| **08** | Assigned Training Tasks & To-Do List | <img src="screenshot/dashboard/intern/8.png" alt="Intern - 08" width="100%" /> |
| **09** | Task Progress & Completion Notes | <img src="screenshot/dashboard/intern/9.png" alt="Intern - 09" width="100%" /> |
| **10** | Trainee Work Transfer Log (Supervised) | <img src="screenshot/dashboard/intern/10.png" alt="Intern - 10" width="100%" /> |
| **11** | Department & Team Colleagues Directory | <img src="screenshot/dashboard/intern/11.png" alt="Intern - 11" width="100%" /> |
| **12** | Colleague Profile & Role View | <img src="screenshot/dashboard/intern/12.png" alt="Intern - 12" width="100%" /> |
| **13** | Personal Capacity & Active Case Meter | <img src="screenshot/dashboard/intern/13.png" alt="Intern - 13" width="100%" /> |
| **14** | Real-Time Notification Center | <img src="screenshot/dashboard/intern/14.png" alt="Intern - 14" width="100%" /> |
| **15** | Personal Account Profile & Security | <img src="screenshot/dashboard/intern/15.png" alt="Intern - 15" width="100%" /> |

</div>

</details>

<br/>

---

### 🗺️ 8. Dynamic XML Sitemap & Discovery (`screenshot/sitemap.xml.png`)

<div align="center">

<p align="center">
  <img src="screenshot/sitemap.xml.png" alt="Dynamic XML Sitemap" width="100%" />
</p>

</div>

<br/>

---

## ⚡ Advanced Feature Intelligence & Roadmap Deliverables

The platform has been enhanced with **7 advanced enterprise operational capabilities** delivered across analytics, document generation, agent performance tracking, multi-entity search, bulk CSV processing, visual duty planning, and client document compliance:

<div align="center">

| Feature # | Capability | Architectural Implementation | Workspace Role Preview |
| :---: | :--- | :--- | :--- |
| **01** | **Dashboard SLA Breach Forecasting & CSAT Intelligence** | Predictive time-decay engine in `system/analytics.py` tracking cases against priority SLAs (4h/12h/24h/48h) with real-time compliance gauges and Customer Satisfaction rating. | <img src="screenshot/dashboard/superadmin/1.png" alt="SLA Analytics Overview" width="100%" /> |
| **02** | **Tax Invoice & Day-wise Travel Itinerary Generator** | Luxury printable invoice generator at `/dashboard/enquiries/<id>/invoice/` with 18% GST (9% CGST + 9% SGST), day-by-day travel schedule, and `@media print` support. | <img src="screenshot/dashboard/employee/4.png" alt="Tax Invoice & Itinerary View" width="100%" /> |
| **03** | **Monthly Agent Performance & KPI Leaderboard** | Multi-attribute scoring matrix in `system/analytics.py` evaluating conversion rates (45%), resolution turnaround (35%), and case volume (20%) with 🥇, 🥈, 🥉 medals. | <img src="screenshot/dashboard/superadmin/19.png" alt="Reports & KPI Leaderboard" width="100%" /> |
| **04** | **Visual Kanban Board for Action Tasks** | Interactive 4-column workflow (`To Do`, `In Progress`, `Under Review`, `Completed`) with 1-click status progression and priority triage at `/dashboard/tasks/?layout=kanban`. | <img src="screenshot/dashboard/superadmin/9.png" alt="Action Tasks Visual Kanban" width="100%" /> |
| **05** | **Dual Milestone Calendar Schedule Planning** | Side-by-side scheduled task deadline tracker and passenger flight departure calendar at `/dashboard/tasks/?layout=calendar`. | <img src="screenshot/dashboard/intern/10.png" alt="Tasks & Flight Departures Calendar" width="100%" /> |
| **06** | **Unified Multi-Entity Global Search Engine** | Global search engine (`Ctrl+K` / `/` shortcut) at `/dashboard/search/?q=...` searching across Enquiries, CRM Clients, Staff Directory, Tasks, and Audit Logs. | <img src="screenshot/dashboard/admin/1.png" alt="Admin Command Bar Search" width="100%" /> |
| **07** | **Bulk CSV Client & Staff Onboarding Service** | Transactional bulk onboarding service in `system/bulk_service.py` with downloadable sample CSV templates and error auditing. | <img src="screenshot/dashboard/superadmin/4.png" alt="Customer CRM Bulk Ingestion" width="100%" /> |
| **08** | **Client Travel Document & Passports Vault** | Document repository model `CustomerDocument` supporting passports, visas, vouchers, and tickets with upload modals and delete controls. | <img src="screenshot/dashboard/superadmin/5.png" alt="Customer Travel Document Repository" width="100%" /> |

</div>

<br/>

---

## 🔮 Next Phase Roadmap & Planned Expansions

The platform roadmap is structured into 3 prioritized engineering and operational phases:

### Phase 1: Near-Term Engineering Sprints (Core Transactional & Security)
1. **Real-Time WebSockets & WhatsApp/SMS Gateway**
   - WebSocket / Server-Sent Events (SSE) for instant push notifications to active agent terminals.
   - WhatsApp Business API and SMS gateways (Twilio / AWS SNS / Gupshup) for instant passenger booking receipts, status alerts, and ticket delivery.
2. **Integrated Payment Gateway & Automated Escrow (Stripe / Razorpay / UPI)**
   - Direct digital payment links embedded in invoices and self-service portal (`/portal/invoice/<id>/pay/`).
   - Split & milestone deposits (e.g., 20% advance booking deposit + 80% pre-departure balance).
   - Automated webhook reconciliation triggering instant `CONFIRMED` case progression and digital tax receipts.
3. **Two-Factor Authentication (2FA/MFA)**
   - TOTP / Authenticator app support (Google Authenticator, Microsoft Authenticator) for privileged Super Admin, Admin, and Department Manager security governance.
4. **AI Automation & Smart Reply Assistant**
   - Natural language inquiry classification & sentiment analysis (OpenAI / Gemini integration).
   - Automated intelligent response draft suggestions and itinerary recommendation engine for frontline travel specialists.

### Phase 2: Commercial & Operational Scaling (Supply Chain & Global Reach)
5. **Multi-Currency Engine & Real-Time FX Conversion**
   - Dynamic currency selector (USD `$`, EUR `€`, GBP `£`, AED `AED`, INR `₹`) across public packages, charter quotes, and tax invoices.
   - Daily automated FX exchange rate synchronization via live currency feeds.
6. **B2B Supplier & Vendor Partner Ledger**
   - Dedicated vendor directory for private jet charter operators, luxury hotel chains, DMCs, and cargo freight handlers.
   - Contracted net rates, gross margin calculators, supplier payment status tracking, and vendor SLA scorecards.
7. **Automated Post-Trip Review & Drip Retention Engine**
   - Time-triggered post-travel feedback triggers (1–2 days post-departure) capturing CSAT/NPS scores directly into agent KPI leaderboards.
   - Automated Google Review / TripAdvisor review prompts and 60-day personalized destination re-engagement vouchers.

### Phase 3: Aviation Intelligence & Traveler Ecosystem
8. **Live Flight & PNR Tracking Integration**
   - Direct integration with aviation data providers (Amadeus, Sabre, AviationStack, FlightAware) for live PNR lookup and gate/delay notifications.
   - Interactive live flight radar map embedded within the Customer Self-Service Portal.
9. **"Flyway Miles" Loyalty & Corporate Rewards Ledger**
   - Points/miles ledger integrated into existing CRM VIP Tiers (`STANDARD`, `SILVER`, `GOLD`, `PLATINUM`).
   - Earned points per booking value, corporate referral tracking, and 1-click redemption on future packages or charter flight hours.
10. **Progressive Web App (PWA) & Offline Travel Companion**
    - PWA service workers enabling offline access to day-wise itineraries, downloaded flight e-tickets, hotel vouchers, and emergency concierge hotlines.
11. **Data Privacy, Document Expiry & DPDP/GDPR Compliance Vault**
    - Automated passport and visa expiry alerts flagging documents expiring within 6 months of scheduled travel dates.
    - Configurable data retention policies, automated document purge schedules, and at-rest document encryption for DPDP/GDPR compliance.

<br/>

| Priority Phase | Focus Area | Key Technologies / Integrations | Business Impact |
| :---: | :--- | :--- | :--- |
| **Phase 1** | **Core Transactional & Security** | Stripe / Razorpay, WebSockets, Twilio WhatsApp, TOTP 2FA, Gemini AI | Closes the full digital payment loop & tightens enterprise security |
| **Phase 2** | **Supply Chain & Global Scale** | Exchange Rate APIs, Vendor Ledger, Automated Drip Lifecycle | Unlocks multi-currency global sales & controls net profit margins |
| **Phase 3** | **Aviation Intelligence & Mobile** | Amadeus / FlightAware APIs, PWA Service Workers, Loyalty Engine | Delivers premier traveler experience during active transit |

<br/>

---

## 🏗️ Project Architecture

### Layered System Architecture

```mermaid
flowchart TB
    subgraph ClientLayer["1. Client & Presentation Layer"]
        PublicWeb["Public Web Consumers<br/>(Flights, Tours, Visas, Charters, Cargo)"]
        CustomerPortal["Customer Self-Service Portal<br/>(/portal/track/, Live Stepper, Notes)"]
        InternalWorkspace["Unified Operations Workspace<br/>(/dashboard/*, 6 RBAC Roles, Modals)"]
    end

    subgraph IngressSecurity["2. Ingress, Security & Gateway Layer"]
        WSGI["Gunicorn WSGI / WhiteNoise Assets"]
        RateLimiter["Sliding-Window Rate Limiter<br/>(system/rate_limit.py)"]
        AntiSpam["Honeypot Anti-Spam Guard<br/>(website_hp + Regex Validators)"]
        SecurityHeaders["HSTS, CSRF & Secure Cookies<br/>Strict-Origin Referrer Policy"]
    end

    subgraph PresentationEngine["3. Presentation & Controller Layer"]
        PublicViews["Public Views & Controllers<br/>(app, services, about)"]
        PortalViews["Customer Portal Controllers<br/>(system.views portal methods)"]
        DashboardViews["Unified Workspace Views<br/>(@require_roles, CRUD Handlers)"]
        TailwindTemplates["Pure Django Templates (DTL)<br/>Tailwind CSS + Chart.js System"]
    end

    subgraph AutomationEngines["4. Core Business & Automation Engines"]
        AssignmentEngine["⚡ 12-Step Assignment Engine<br/>(Skills, Capacity & Load Balancing)"]
        TransferService["🔄 Work Transfer Workflow<br/>(TL Intra-Team & DM Inter-Dept)"]
        CRMService["📬 Auto-CRM & Intake Engine<br/>(Auto Customer Resolution)"]
        NotificationBus["📧 Transactional Email & Alerts<br/>(Resend, SMTP & In-App Alerts)"]
        AuditService["🛡️ Compliance Audit Engine<br/>(State Deltas & Rationale Logs)"]
        ReportingService["📊 Operational BI & Reports<br/>(Chart.js Visuals & CSV Export)"]
    end

    subgraph PersistenceLayer["5. Data & Persistence Layer"]
        ORM["Django ORM (28 Relational Models)"]
        Database[("PostgreSQL / SQLite3<br/>B-Tree Indexes & Foreign Keys")]
    end

    ClientLayer --> IngressSecurity
    IngressSecurity --> PresentationEngine
    PresentationEngine --> TailwindTemplates
    PresentationEngine --> AutomationEngines
    AutomationEngines --> ORM
    ORM --> Database
```

<br/>

### End-to-End Workflow & Service Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor Customer as 👤 Customer
    participant PublicForm as 🌐 Public / Booking Form
    participant Guard as 🛡️ Rate Limiter & Honeypot
    participant Intake as 📬 CRM & Intake Engine
    participant Engine as ⚡ 12-Step Assignment Engine
    participant DB as 🗄️ Database
    participant Email as 📧 Email & Notification
    actor Agent as 🧑‍💼 Staff Agent
    actor Manager as 👔 Manager / Lead

    Customer->>PublicForm: Submit Booking / Travel Enquiry (/enquiry/)
    PublicForm->>Guard: Validate honeypot, phone regex, rate limit
    Guard-->>Intake: Sanitized form payload
    Intake->>DB: Resolve/Create Customer profile (CUST-...)
    Intake->>DB: Create CustomerEnquiry (FLY-...) with secure token
    Intake->>Engine: Trigger 12-Step Intelligent Assignment
    Engine->>DB: Match Department, Team, Skills & Workload Headroom
    Engine->>DB: Assign optimal Specialist & log AssignmentLog
    Engine->>Email: Dispatch Customer Receipt & Staff In-App Notification
    Email-->>Customer: Email with tracking reference & direct portal link
    Email-->>Agent: In-app & email assignment notification

    loop Active Case Lifecycle
        Customer->>PublicForm: Access Portal (/portal/dashboard/FLY-...)
        Customer->>PublicForm: Submit Follow-Up Note (/portal/note/)
        PublicForm->>DB: Save EnquiryNote (author=None)
        PublicForm->>Email: Notify assigned Agent
        Agent->>DB: Update Case Status & Add Internal Notes
        DB->>Email: Trigger send_customer_status_update_email
        Email-->>Customer: Status update email alert
    end

    opt Reassignment / Escalation
        Agent->>DB: Submit TransferRequest (domain/overload)
        Manager->>DB: Review & Approve Transfer (/dashboard/approvals/)
        DB->>DB: Reassign case, recalculate workloads & log AuditLog
    end
```

<br/>

---

## 🧬 Data Structure & Database Architecture

### Complete Database Schema & Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USER ||--|| EMPLOYEE_PROFILE : "extends (1:1)"
    USER ||--o{ DEPARTMENT : "manages"
    USER ||--o{ TEAM : "leads"
    USER ||--o{ NOTIFICATION : "receives"
    USER ||--o{ AUDIT_LOG : "executes"
    USER ||--o{ TASK : "assigned_by"

    DEPARTMENT ||--o{ SUB_DEPARTMENT : "contains (1:N)"
    SUB_DEPARTMENT ||--o{ TEAM : "contains (1:N)"
    DEPARTMENT ||--o{ EMPLOYEE_PROFILE : "employs (1:N)"
    TEAM ||--o{ EMPLOYEE_PROFILE : "assigns (1:N)"

    CUSTOMER ||--o{ CUSTOMER_ENQUIRY : "places (1:N)"
    DEPARTMENT ||--o{ CUSTOMER_ENQUIRY : "routes_to"
    SUB_DEPARTMENT ||--o{ CUSTOMER_ENQUIRY : "routes_to"
    TEAM ||--o{ CUSTOMER_ENQUIRY : "assigned_to"
    EMPLOYEE_PROFILE ||--o{ CUSTOMER_ENQUIRY : "handled_by"

    CUSTOMER_ENQUIRY ||--o{ ENQUIRY_NOTE : "has (1:N)"
    CUSTOMER_ENQUIRY ||--o{ TASK : "spawns (1:N)"
    CUSTOMER_ENQUIRY ||--o{ ASSIGNMENT_LOG : "records (1:N)"
    CUSTOMER_ENQUIRY ||--o{ TRANSFER_REQUEST : "triggers (1:N)"
    EMPLOYEE_PROFILE ||--o{ TASK : "executes (1:N)"

    EMPLOYEE_PROFILE ||--o{ TRANSFER_REQUEST : "initiates"
    EMPLOYEE_PROFILE ||--o{ TRANSFER_REQUEST : "target_of"

    DESTINATION_CATEGORY ||--o{ DESTINATION : "categorizes (1:N)"
    DESTINATION ||--o{ HOLIDAY_PACKAGE : "features (1:N)"
    CAREER ||--o{ JOB_APPLICATION : "receives (1:N)"

    CUSTOMER {
        int id PK
        string customer_number UK "CUST-YYYYMM-XXXX"
        int user_id FK "Optional linked auth.User"
        string full_name
        string email "Indexed"
        string phone
        string company_name
        string city_country
        string vip_tier "STANDARD, SILVER, GOLD, PLATINUM"
        text notes
        boolean is_active
        datetime created_at
    }

    CUSTOMER_ENQUIRY {
        int id PK
        string enquiry_number UK "FLY-YYYYMM-XXXX"
        string tracking_token UK "Secure urlsafe token"
        int customer_id FK "Linked Customer account"
        string enquiry_type "FLIGHT, HOLIDAY, VISA, CHARTER, CARGO..."
        string full_name
        string email "Indexed"
        string phone
        string destination
        date travel_date
        string num_travelers
        text message
        text internal_notes
        string priority "LOW, MEDIUM, HIGH, URGENT"
        string status "NEW, ASSIGNED, IN_PROGRESS, COMPLETED..."
        int target_department_id FK
        int sub_department_id FK
        int assigned_team_id FK
        int assigned_employee_id FK
        boolean auto_assigned
        date follow_up_date
        datetime created_at
    }

    EMPLOYEE_PROFILE {
        int id PK
        int user_id FK "1:1 auth.User"
        string role "SUPER_ADMIN, ADMIN, DEPT_MANAGER, TEAM_LEADER, EMPLOYEE, INTERN"
        int department_id FK
        int sub_department_id FK
        int team_id FK
        string job_title
        string job_function
        text skills "Comma-delimited skills matrix"
        int capacity "Default 10 concurrent cases"
        string availability_status "AVAILABLE, BUSY, ON_LEAVE, OFFLINE"
        datetime joined_at
    }

    DEPARTMENT {
        int id PK
        string name
        string code UK "OPS, CR, CARGO, TECH, SALES"
        text description
        int manager_id FK "Department Manager user"
        boolean is_active
    }

    SUB_DEPARTMENT {
        int id PK
        int department_id FK
        string name
        string code "FLT, TOURS, JET, EXP..."
        text description
        boolean is_active
    }

    TEAM {
        int id PK
        int department_id FK
        int sub_department_id FK
        string name
        int leader_id FK "Team Leader user"
        boolean is_active
    }

    ENQUIRY_NOTE {
        int id PK
        int enquiry_id FK
        int author_id FK "Staff auth.User or NULL for Customer"
        text note
        string status_at_time
        datetime created_at
    }

    TASK {
        int id PK
        string title
        text description
        int assigned_to_id FK "EmployeeProfile"
        int assigned_by_id FK "auth.User"
        int department_id FK
        int team_id FK
        int related_enquiry_id FK "CustomerEnquiry"
        string priority "LOW, MEDIUM, HIGH, URGENT"
        string status "TODO, IN_PROGRESS, REVIEW, COMPLETED"
        date due_date
        datetime created_at
    }

    ASSIGNMENT_LOG {
        int id PK
        int enquiry_id FK
        int employee_id FK
        int assigned_by_id FK "NULL for auto engine"
        datetime assigned_at
        string assignment_method "automatic, manual, override, transfer"
        int matched_department_id FK
        int matched_sub_department_id FK
        int matched_team_id FK
        text matched_skills
        int employee_capacity_at_time
        int employee_active_load_at_time
        int employee_workload_score_at_time
        string status "assigned, active, completed, reassigned"
        text notes
    }

    TRANSFER_REQUEST {
        int id PK
        int enquiry_id FK
        int current_employee_id FK
        int target_employee_id FK
        int target_department_id FK
        text reason
        string status "pending, approved, rejected, cancelled"
        int approver_id FK "Team Leader or Dept Manager"
        text rejection_reason
        datetime actioned_at
        datetime created_at
    }

    NOTIFICATION {
        int id PK
        int recipient_id FK "auth.User"
        int sender_id FK "auth.User optional"
        string title
        text message
        string notification_type "ENQUIRY_ASSIGNED, TRANSFER_REQUEST, SLA_ALERT..."
        string link_url
        boolean is_read
        datetime created_at
    }

    AUDIT_LOG {
        int id PK
        int user_id FK
        string action "LOGIN, ROLE_CHANGE, TRANSFER_APPROVAL, STATUS_UPDATE..."
        string target_model "Indexed"
        string target_id "Indexed"
        text description
        text previous_value
        text new_value
        text reason
        string ip_address
        datetime created_at
    }

    SYSTEM_SETTING {
        int id PK
        string platform_name
        string support_email
        int default_capacity
        int sla_high_hours
        int sla_urgent_hours
        boolean auto_assignment_enabled
        boolean email_notifications_enabled
    }

    DESTINATION {
        int id PK
        int category_id FK "DestinationCategory"
        string name
        string slug UK
        string location
        string duration
        decimal price_from
        decimal rating
        string badge
        text highlights
        text inclusions
        string image
    }

    HOLIDAY_PACKAGE {
        int id PK
        int destination_id FK "Destination"
        string title
        string slug UK
        string duration
        decimal price
        decimal discount_price
        text highlights
        text inclusions
        text itinerary "JSON or structured day-wise text"
        string image
    }

    CAREER {
        int id PK
        string title
        string slug UK
        string department
        string location
        string experience
        string employment_type "FULL_TIME, PART_TIME, CONTRACT, INTERNSHIP"
        text description
        text requirements
        text skills
        boolean is_active
    }

    JOB_APPLICATION {
        int id PK
        int career_id FK "Optional linked Career"
        string job_title
        string full_name
        string email
        string phone
        string current_role
        string experience
        string resume "Whitelisted PDF/DOC upload"
        text cover_note
        string status "NEW, SCREENING, INTERVIEW, OFFER, REJECTED"
        datetime created_at
    }
```

<br/>

### Relational Integrity & Architectural Highlights

1. **Dual-Channel Customer Lifecycle**:
   - `Customer` maintains persistent CRM history across multiple cases (`CustomerEnquiry`).
   - `CustomerEnquiry.tracking_token` provides cryptographically secure passwordless URLs for the customer self-service portal (`/portal/dashboard/<ref>/?token=...`).
2. **Dynamic 3-Tier Organizational Hierarchy**:
   - `Department` $\to$ `SubDepartment` $\to$ `Team` models the operational structure.
   - Staff roles (`EmployeeProfile`) are dynamically assigned capacity ratings, skill tags, and availability flags used by the 12-step assignment engine.
3. **Operational Decision & Transfer Hub**:
   - `AssignmentLog` persists exact algorithm decision states at the time of allocation (capacity, active load, workload score).
   - `TransferRequest` manages the supervisory approval state machine with historical foreign key links to `current_employee`, `target_employee`, and `approver`.
4. **Audit & Traceability Hub**:
   - `AuditLog` captures state deltas with previous and new serialized values across sensitive actions (user creation, role changes, transfers, and status updates).
5. **Travel Document & Passports Repository**:
   - `CustomerDocument` securely anchors passport scans, visas, airline tickets, and hotel vouchers to both persistent CRM customer dossiers and individual case files with size and MIME-type enforcement.

<br/>

---

## 🏢 Workspace Architecture & RBAC

### The 6 System Roles

```text
               ┌──────────────────────────────┐
               │         Super Admin          │  (Full system authority & security controls)
               └──────────────┬───────────────┘
                              │
               ┌──────────────▼───────────────┐
               │            Admin             │  (Workspace-wide operations & user onboarding)
               └──────────────┬───────────────┘
                              │
               ┌──────────────▼───────────────┐
               │      Department Manager      │  (Departmental scoping, approvals & reports)
               └──────────────┬───────────────┘
                              │
               ┌──────────────▼───────────────┐
               │         Team Leader          │  (Team workload dispatch & intra-team approvals)
               └──────────────┬───────────────┘
                              │
               ┌──────────────▼───────────────┐
               │           Employee           │  (Case execution, notes & transfer requests)
               └──────────────┬───────────────┘
                              │
               ┌──────────────▼───────────────┐
               │            Intern            │  (Trainee access with restricted transfer power)
               └──────────────────────────────┘
```

### Permission Matrix

| Workspace Capability | Super Admin | Admin | Dept Manager | Team Leader | Employee | Intern |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Unified Dashboard (`/dashboard/`)** | Full Org | Full Org | Department Scope | Team Scope | Assigned Scope | Assigned Scope |
| **Customer CRM (`/dashboard/customers/`)** | Full CRUD | Full CRUD | Full CRUD | View / Edit | View / Edit | View Only |
| **Manage Departments & Hierarchy** | Full CRUD | Full CRUD | Sub-Depts / Teams | View Only | View Only | View Only |
| **User & Staff Onboarding** | Full CRUD | Full CRUD | Dept Personnel | View Team | Self Only | Self Only |
| **Change System Roles** | ✅ Yes | ✅ Yes | ❌ No | ❌ No | ❌ No | ❌ No |
| **Manual / Override Assignment** | ✅ Any | ✅ Any | Department Only | Team Only | ❌ No | ❌ No |
| **Transfer Approval Authority** | ✅ Any | ✅ Any | Department Scope | Team Scope | ❌ No | ❌ No |
| **Initiate Work Transfer Request** | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes | ⚠️ Restricted |
| **Task Management (`/dashboard/tasks/`)** | Full CRUD | Full CRUD | Dept Tasks | Team Tasks | Assigned Tasks | Assigned Tasks |
| **View Audit Logs (`/dashboard/audit-logs/`)** | ✅ Full | ✅ Full | ❌ No | ❌ No | ❌ No | ❌ No |
| **View Analytics & BI (`/dashboard/reports/`)** | ✅ Org-Wide | ✅ Org-Wide | Department Scope | ❌ No | ❌ No | ❌ No |
| **Export Reports to CSV** | ✅ Yes | ✅ Yes | ✅ Dept Only | ❌ No | ❌ No | ❌ No |
| **System Settings (`/dashboard/settings/`)** | ✅ Full | ✅ Full | ❌ No | ❌ No | ❌ No | ❌ No |

<br/>

---

## 🗄️ Data Models & Schema

Flyway is architected across **4 modular Django applications**:

```text
flyway.in/
├── system/    → Internal Workspace, Customer CRM, Assignment Engine, Approvals & Audits (13 Models)
├── services/  → Destinations, Holiday Packages, Hotels, Visas, Charters, Cargo (9 Models)
├── about/     → Team Members, Careers, Job Applications, Partner Proposals (4 Models)
└── app/       → Contact Enquiries, Newsletter Subscribers (2 Models)
```

### 1. `system` — Internal Workspace, CRM & Workflow Engine (13 Models)
| Model | Description | Key Fields |
| :--- | :--- | :--- |
| **`Customer`** | Central customer account, CRM ledger & VIP tier | `customer_number`, `user`, `full_name`, `email`, `phone`, `company_name`, `city_country`, `passport_number`, `vip_tier`, `notes`, `is_active` |
| **`CustomerEnquiry`** | Unified case intake across all public & internal touchpoints | `enquiry_number`, `tracking_token`, `customer`, `enquiry_type`, `full_name`, `email`, `phone`, `destination`, `message`, `priority`, `status`, `target_department`, `assigned_team`, `assigned_employee` |
| **`Department`** | Organizational units (Operations, Client Relations, Cargo, Tech, Sales) | `name`, `code`, `description`, `manager`, `is_active` |
| **`SubDepartment`** | Focused divisions within a department | `department`, `name`, `code`, `description`, `is_active` |
| **`Team`** | Operational execution teams | `department`, `sub_department`, `name`, `leader`, `is_active` |
| **`EmployeeProfile`** | Extended personnel profile across all 6 roles | `user`, `role`, `department`, `team`, `job_title`, `job_function`, `skills`, `capacity`, `availability_status` |
| **`EnquiryNote`** | Chronological staff & customer timeline notes | `enquiry`, `author`, `note`, `status_at_time`, `created_at` |
| **`Task`** | Operational duties, scheduled deliverables, and checklists | `title`, `description`, `assigned_to`, `assigned_by`, `department`, `team`, `related_enquiry`, `priority`, `status`, `due_date` |
| **`AssignmentLog`** | Complete decision log for automated or manual allocations | `enquiry`, `employee`, `assigned_by`, `assignment_method`, `matched_skills`, `employee_capacity_at_time`, `status` |
| **`TransferRequest`** | Multi-tier work reallocation requests and approvals | `enquiry`, `current_employee`, `target_employee`, `target_department`, `reason`, `status`, `approver`, `rejection_reason` |
| **`Notification`** | In-app user notifications with read tracking | `recipient`, `sender`, `title`, `message`, `notification_type`, `link_url`, `is_read` |
| **`AuditLog`** | System-wide compliance & state delta audit records | `user`, `action`, `target_model`, `target_id`, `description`, `previous_value`, `new_value`, `reason`, `ip_address` |
| **`SystemSetting`** | Organization-wide operational thresholds, SLA limits & email controls | `platform_name`, `support_email`, `default_capacity`, `sla_high_hours`, `sla_urgent_hours`, `auto_assignment_enabled`, `email_notifications_enabled` |

### 2. `services` — Travel, Flights, Charters & Cargo (9 Models)
| Model | Description | Key Fields |
| :--- | :--- | :--- |
| **`Destination`** | Destination catalog items | `name`, `slug`, `location`, `category`, `duration`, `price_from`, `rating`, `badge`, `highlights`, `inclusions`, `image` |
| **`DestinationCategory`** | Filter tabs (Popular, Domestic, International, Adventure, Luxury) | `name`, `slug`, `sort_order`, `is_active` |
| **`DestinationSectionHeader`** | Dynamic header content | `title`, `subtitle`, `is_active` |
| **`HolidayPackage`** | Curated vacation packages linked to destinations | `title`, `slug`, `destination`, `duration`, `price`, `discount_price`, `highlights`, `inclusions`, `itinerary`, `image` |
| **`HotelCategory`** | Hotel tiers & accommodation offerings | `name`, `slug`, `discount_badge`, `description`, `features`, `image` |
| **`VisaCountry`** | Country visa advisories and document requirements | `country_name`, `slug`, `visa_type`, `processing_time`, `validity`, `fee_from`, `requirements`, `image` |
| **`CharterAircraft`** | Private jet and VIP helicopter fleet specifications | `name`, `slug`, `aircraft_type`, `passenger_capacity`, `speed`, `range_km`, `price_per_hour`, `features`, `image` |
| **`CargoServiceOption`** | Air cargo freight & cold-chain services | `title`, `slug`, `delivery_speed`, `capacity`, `badge`, `features`, `image` |
| **`ServiceEnquiry`** | Detailed public service inquiries | `service_category`, `full_name`, `email`, `phone`, `service`, `destination`, `travel_date`, `num_travelers`, `message` |

### 3. `about` — Company, Team & Careers (4 Models)
| Model | Description | Key Fields |
| :--- | :--- | :--- |
| **`TeamMember`** | Leadership & staff public profiles | `name`, `role`, `department`, `bio`, `image`, `linkedin_url`, `email`, `is_leadership` |
| **`Career`** | Job openings and role descriptions | `title`, `department`, `location`, `experience`, `employment_type`, `description`, `requirements`, `skills` |
| **`JobApplication`** | Candidate resume submissions | `job_title`, `full_name`, `email`, `phone`, `current_role`, `experience`, `resume`, `cover_note`, `status` |
| **`PartnerEnquiry`** | B2B & airline partnership proposals | `company_name`, `contact_name`, `email`, `phone`, `partnership_type`, `message` |

### 4. `app` — Core Leads & Compliance (2 Models)
| Model | Description | Key Fields |
| :--- | :--- | :--- |
| **`ContactEnquiry`** | General contact inquiries | `full_name`, `email`, `phone`, `subject`, `department`, `message`, `is_resolved` |
| **`NewsletterSubscriber`** | Newsletter audience subscriptions | `full_name`, `country`, `email`, `phone`, `is_active` |

<br/>

---

## 🔗 URL Endpoints & Routing Reference

### Unified Internal Dashboard (`/dashboard/*`)

All 6 internal roles access the system through a unified prefix without role-prefixed URLs:

| Path | View Function | Method | Description |
| :--- | :--- | :---: | :--- |
| `/dashboard/login/` | `dashboard_login` | `GET, POST` | Internal staff authentication portal |
| `/dashboard/logout/` | `dashboard_logout` | `GET` | Secure session termination & audit log |
| `/dashboard/` | `dashboard_home` | `GET` | Role-tailored command center & KPI dashboard |
| `/dashboard/tasks/` | `tasks_view` | `GET, POST` | Task management, modal creation, and filtering |
| `/dashboard/tasks/<int:id>/` | `task_detail_view` | `GET, POST` | Task status updates, notes, and deletion |
| `/dashboard/enquiries/` | `enquiries_view` | `GET, POST` | Unified customer enquiry queue & filtering |
| `/dashboard/enquiries/<str:id>/` | `enquiry_detail_view` | `GET, POST` | Enquiry detail, timeline notes, status & assignment actions |
| `/dashboard/assignments/` | `assignments_view` | `GET, POST` | Workload roster, capacity sliders & availability toggles |
| `/dashboard/assignments/<int:id>/`| `assignment_detail_view` | `GET, POST` | Workload profile & supervisory manual override |
| `/dashboard/approvals/` | `approvals_view` | `GET, POST` | Work transfer approval/rejection desk |
| `/dashboard/employees/` | `employees_view` | `GET, POST` | Employee directory & staff onboarding modal |
| `/dashboard/employees/<int:id>/` | `employee_detail_view` | `GET, POST` | Employee profile, skill editing, capacity & status toggle |
| `/dashboard/departments/` | `departments_view` | `GET, POST` | Department hierarchy & new department modal |
| `/dashboard/departments/<int:id>/`| `department_detail_view` | `GET, POST` | Department details, sub-departments, teams & deletion |
| `/dashboard/sub-departments/` | `sub_departments_view` | `GET, POST` | Sub-department management & creation modal |
| `/dashboard/sub-departments/<int:id>/`| `sub_department_detail_view` | `GET, POST` | Sub-department details & assigned personnel |
| `/dashboard/teams/` | `teams_view` | `GET, POST` | Team roster & new team creation modal |
| `/dashboard/teams/<int:id>/` | `team_detail_view` | `GET, POST` | Team members, active workloads & leader selection |
| `/dashboard/customers/` | `customers_view` | `GET, POST` | Customer CRM directory & onboarding modal |
| `/dashboard/customers/<int:id>/` | `customer_detail_view` | `GET, POST` | Customer 360° profile, VIP tier, bookings & quick case creation |
| `/dashboard/reports/` | `reports_view` | `GET` | Operational analytics, capacity meters & Chart.js BI |
| `/dashboard/reports/?export=csv` | `reports_view` | `GET` | Streamed CSV operational report export |
| `/dashboard/audit-logs/` | `audit_logs_view` | `GET` | Immutable compliance and security audit logs |
| `/dashboard/audit-logs/?export=csv` | `audit_logs_view` | `GET` | Streamed CSV audit log export |
| `/dashboard/notifications/` | `notifications_view` | `GET, POST` | Inbox notification center & bulk read actions |
| `/dashboard/profile/` | `profile_view` | `GET, POST` | Personal account profile & password settings |
| `/dashboard/settings/` | `settings_view` | `GET, POST` | Organization-level SLA thresholds & email diagnostic tools |

### Customer Self-Service Portal (`/portal/*`)

| Path | View Function | Method | Description |
| :--- | :--- | :---: | :--- |
| `/portal/` | `customer_portal_track` | `GET, POST` | Self-service tracker entrypoint |
| `/portal/dashboard/<str:enquiry_number>/` | `customer_portal_dashboard` | `GET` | Live 5-stage status progression dashboard |
| `/portal/note/<str:enquiry_number>/` | `customer_portal_add_note` | `POST` | Customer follow-up note submission endpoint |

### Public Travel, Aviation & Booking Pages

| Path | View Function | Description |
| :--- | :--- | :--- |
| `/` | `app.views.home` | Main Homepage & Interactive Service Portal |
| `/enquiry/` & `/book/` | `system.views.public_enquiry_view` | Comprehensive Multi-Service Booking Form |
| `/services/` | `services.views.services` | Services Overview Hub |
| `/services/destinations/` | `services.views.destinations` | Destination Catalog & Category Filters |
| `/services/holiday-packages/` | `services.views.holiday_packages` | Curated Vacation Packages |
| `/services/hotel-reservations/` | `services.views.hotel_reservations` | Luxury Hotel & Resort Categories |
| `/services/flight-booking/` | `services.views.flight_booking` | Commercial Flight Inquiries Desk |
| `/services/visa-assistance/` | `services.views.visa_assistance` | Visa Assistance & Country Guides |
| `/services/charter-services/` | `services.views.charter_services` | Private Jet & VIP Helicopter Fleet |
| `/services/cargo-logistics/` | `services.views.cargo_logistics` | Air Freight, Cold-Chain & Heavy Cargo |
| `/destinations/` | `services.views.destinations` | Root Shortcut to Destination Catalog |
| `/about/` | `about.views.about` | Company Story, Mission & Values |
| `/about/team/` | `about.views.teams` | Leadership & Operations Personnel Roster |
| `/about/careers/` | `about.views.careers` | Career Opportunities & Open Positions |
| `/about/partner/` & `/about/partners/` | `about.views.partner` | B2B & Airline Partnership Program |
| `/careers/` | `about.views.careers` | Root Shortcut to Career Openings |
| `/partner/` & `/partners/` | `about.views.partner` | Root Shortcut to Partnership Program |
| `/contact/` | `app.views.contact` | Contact Helpdesk & Office Locations |
| `/legal/` | `app.views.legal` | Legal & Regulatory Compliance Hub |

### Public Form Submissions

| Endpoint | Method | Handling Form | Automated Workflow |
| :--- | :---: | :--- | :--- |
| `/enquiry/` | `POST` | `public_enquiry_view` | Auto CRM profile + 12-Step Assignment Engine |
| `/submit-enquiry/` | `POST` | `ContactEnquiryForm` | Email notifications + `CustomerEnquiry` entry |
| `/services/submit-enquiry/` | `POST` | `ServiceEnquiryForm` | Automated Assignment Engine triggered |
| `/about/apply/` | `POST` | `JobApplicationForm` | Safe file validation + HR alert email |
| `/about/partner/enquiry/` | `POST` | `PartnerEnquiryForm` | Unified partnership inquiry created |
| `/subscribe-newsletter/` | `POST` | `NewsletterSubscriberForm` | Idempotent subscription + Welcome email |

### SEO & Legal Shortcuts

| Path | Target View / Purpose |
| :--- | :--- |
| `/sitemap.xml` | Dynamic XML Sitemap covering all public pages, destinations, packages, charters, cargo, and careers |
| `/robots.txt` | Crawler policy allowing public pages while disallowing `/dashboard/`, `/portal/`, and `/admin/` |
| `/privacy/` | Direct shortcut to Privacy Policy |
| `/terms/` | Direct shortcut to Terms & Conditions |
| `/cancellation/` & `/refund-policy/` | Direct shortcut to Cancellation & Refund Policy |
| `/cookie-policy/` | Direct shortcut to Cookie Policy |
| `/disclaimer/` | Direct shortcut to Disclaimer & Regulatory Notice |

<br/>

---

## 🛠️ Tech Stack & UI Framework

<div align="center">

| Layer | Technology |
| :--- | :--- |
| **Backend Framework** | Python 3.10+ & Django 6.0+ |
| **Frontend Styling** | Tailwind CSS (Dark theme palette, responsive navigation, glassmorphism) |
| **Typography & Icons** | Google Fonts (`Plus Jakarta Sans`, `Outfit`, `Inter`), Font Awesome 6.4 |
| **Visual Analytics** | Chart.js 4.4+ (Dynamic status doughnut charts, department workload bars) |
| **Template Engine** | Pure Django Templates (`DTL`) with custom context processors |
| **Business Logic** | Python / Django ORM (Multi-attribute matching, dynamic scoring, audit hooks) |
| **Form & Input Validation** | Django Forms & ModelForms, Regex phone checks, MIME type security |
| **Rate Limiting & Security** | In-memory sliding-window IP/session rate limiter, honeypot traps |
| **Transactional Emails** | Unified Resend API + SMTP + Console fallback service |
| **Database** | SQLite (Development) / PostgreSQL (Production ready) |
| **Static Asset Engine** | WhiteNoise (`CompressedStaticFilesStorage`) |
| **WSGI Server** | Gunicorn |
| **Discovery & SEO** | Schema.org `TravelAgency` JSON-LD, OpenGraph tags, Django Sitemaps, robots.txt |

</div>

<br/>

---

## 📁 Project Structure

```text
flyway.in/
├── about/                     # About app (Leadership, Careers, Applications, Partnerships)
│   ├── forms.py               # JobApplicationForm, PartnerEnquiryForm
│   ├── models.py              # TeamMember, Career, JobApplication, PartnerEnquiry
│   ├── tests.py               # Unit & integration tests
│   ├── urls.py                # Public about routes
│   └── views.py
├── app/                       # Core web app module (Homepage, Contact, Legal, Newsletter)
│   ├── forms.py               # ContactEnquiryForm, NewsletterSubscriberForm
│   ├── models.py              # ContactEnquiry, NewsletterSubscriber
│   ├── tests.py               # Public routing, SEO metadata, 404/500 handler tests
│   ├── urls.py                # Public URL patterns & robots.txt
│   └── views.py
├── services/                  # Services app (Destinations, Packages, Hotels, Visas, Charters, Cargo)
│   ├── forms.py               # ServiceEnquiryForm with date & honeypot validation
│   ├── models.py              # Destination, HolidayPackage, CharterAircraft, Cargo, etc.
│   ├── tests.py               # Services tests & booking validations
│   ├── urls.py                # Services routing
│   └── views.py
├── system/                    # Internal Workspace, CRM & Operations Engine
│   ├── assignment_engine.py   # 12-step intelligent multi-attribute assignment engine
│   ├── audit_service.py       # Centralized audit logging utility (state deltas, reasons)
│   ├── context_processors.py  # Notification badges context processor
│   ├── email_service.py       # Unified Resend & SMTP transactional email provider
│   ├── enquiry_service.py     # Unified CustomerEnquiry creation & auto CRM resolution
│   ├── forms.py               # Internal task, employee onboarding, and transfer forms
│   ├── models.py              # Customer, Department, Team, EmployeeProfile, CustomerEnquiry, Task, AuditLog, etc.
│   ├── notifications.py       # Notification dispatch & transactional email handlers
│   ├── permissions.py         # 6-Role granular RBAC helpers & view decorators
│   ├── rate_limit.py          # Sliding-window IP and session rate limiter
│   ├── tests.py               # Full RBAC, assignment, transfer, reports, audit & customer portal test suite
│   ├── transfer_service.py    # Work transfer, supervisory approval, and reassignment workflow
│   ├── urls.py                # Target /dashboard/* internal routes
│   └── views.py               # Dashboard, tasks, enquiries, assignments, reports, logs, customers & portal views
├── flyway/                    # Django configuration root
│   ├── emails.py              # Transactional email dispatcher (receipts, status updates)
│   ├── settings.py            # Hardened Django settings with env var controls
│   ├── sitemaps.py            # Dynamic XML Sitemap configuration
│   ├── urls.py                # Root URLconf with public booking & portal routes
│   ├── wsgi.py
│   └── asgi.py
├── templates/                 # Django Templates styled with Tailwind CSS
│   ├── 404.html               # Brand-tailored 404 page
│   ├── 500.html               # Brand-tailored 500 page
│   ├── base.html              # Public layout with Schema.org & OpenGraph
│   ├── index.html             # Homepage
│   ├── contact.html           # Contact page
│   ├── public_enquiry.html    # Multi-service booking & enquiry submission
│   ├── about/                 # about.html, careers.html, partner.html, teams.html, etc.
│   ├── services/              # destinations, flight-booking, charter, cargo, visas, etc.
│   ├── legal/                 # privacy, terms, cancellation, cookie, disclaimer
│   ├── portal/                # Customer self-service portal (track.html, dashboard.html)
│   └── dashboard/             # Complete unified dashboard templates (index, tasks, enquiries,
│                              # assignments, approvals, employees, departments, teams,
│                              # customers, customer_detail, reports, audit_logs, notifications, profile, settings, login)
├── media/                     # Uploaded user media & seeded images
├── static/                    # Static CSS, JS, and brand vectors
├── staticfiles/               # Collected static files for WhiteNoise
├── db.sqlite3                 # SQLite database
├── manage.py                  # Django CLI management script
├── seed.py                    # Complete automated database seeder
├── requirements.txt           # Python dependencies
├── LICENSE                    # MIT License
└── README.md                  # Comprehensive Documentation
```

<br/>

---

## 🚀 Getting Started

### Prerequisites

- ✅ **Python 3.10+** (Verify with `python --version`)
- ✅ **pip** (Python package manager)
- ✅ **Git**

<br/>

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/theamananil/flyway.in.git
cd flyway.in

# 2. Create and activate a virtual environment
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# 3. Install project dependencies
pip install -r requirements.txt
```

<br/>

### Database Setup & Automated Seeding

```bash
# 1. Run all database migrations
python manage.py migrate

# 2. Execute the automated seed script to populate catalog items, hierarchy, staff roles, and CRM accounts
python seed.py
```

<br/>

### Running Automated Tests (187 Tests)

Run the comprehensive end-to-end test suite covering public routes, customer self-service portals, secure tracking tokens, form validations, the 12-step automated assignment engine, work transfers, 6-role RBAC security, audit trails, system settings, email providers (Console, Resend, SMTP), and reporting:

```bash
python manage.py test
```

<br/>

### Running the Development Server

```bash
python manage.py runserver
```

Open your browser:
- 🌐 **Public Website**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- 🎫 **Public Booking & Enquiry**: [http://127.0.0.1:8000/enquiry/](http://127.0.0.1:8000/enquiry/)
- 🔍 **Customer Self-Service Portal**: [http://127.0.0.1:8000/portal/](http://127.0.0.1:8000/portal/)
- 🏢 **Internal Operations Workspace**: [http://127.0.0.1:8000/dashboard/](http://127.0.0.1:8000/dashboard/)
- ⚙️ **Platform Settings & Email Diagnostics**: [http://127.0.0.1:8000/dashboard/settings/](http://127.0.0.1:8000/dashboard/settings/)
- 🗺️ **XML Sitemap**: [http://127.0.0.1:8000/sitemap.xml](http://127.0.0.1:8000/sitemap.xml)
- 🤖 **Robots.txt**: [http://127.0.0.1:8000/robots.txt](http://127.0.0.1:8000/robots.txt)
- 🔒 **Django Admin**: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

<br/>

---

## 🔑 Default Seed Credentials & Safety Guards

When seeded via `python seed.py`, the following accounts are available for testing all 6 organizational tiers:

| Role | Username | Dev Password | Email | Scope & Permissions |
| :--- | :--- | :--- | :--- | :--- |
| **Super Admin** | `superadmin` | `FlywayDevDemo#2026` | `superadmin@flyway.in` | Org-wide full authority, role modification, settings, audit logs |
| **Admin** | `admin_user` | `FlywayDevDemo#2026` | `admin@flyway.in` | Operations admin, user onboarding, manual assignment, audit logs |
| **Department Manager** | `dept_manager` | `FlywayDevDemo#2026` | `manager@flyway.in` | Department-scoped staff, cross-team approvals, department reports |
| **Team Leader** | `team_leader` | `FlywayDevDemo#2026` | `leader@flyway.in` | Team-scoped queue, intra-team transfer approvals, workload dispatch |
| **Employee** | `employee_agent` | `FlywayDevDemo#2026` | `employee@flyway.in` | Case processing, timeline notes, transfer requests |
| **Intern** | `intern_user` | `FlywayDevDemo#2026` | `intern@flyway.in` | Trainee queue, note taking, restricted transfer permissions |

> [!SECURITY]
> **Production Guard**: `seed.py` halts automatically if `DEBUG=False` unless `FLYWAY_ALLOW_PROD_SEED=1` is explicitly set. Custom passwords can be passed via `FLYWAY_SEED_PASSWORD`.

<br/>

---

## 📧 Unified Email Architecture (Resend & SMTP)

Flyway features a unified email abstraction layer (`system/email_service.py`) supporting both **Resend** and **SMTP** providers seamlessly configured via environment variables.

### Provider Configuration

```env
# Choose provider: 'resend', 'smtp', or 'console' (default in dev)
EMAIL_PROVIDER=resend

# 1. Resend Configuration
RESEND_API_KEY=re_your_api_key_here

# 2. SMTP Configuration (Alternative)
EMAIL_HOST=smtp.resend.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=resend
EMAIL_HOST_PASSWORD=re_your_smtp_key_here

# Sender & Recipient Addresses
DEFAULT_FROM_EMAIL=Flyway India <no-reply@flyway.in>
CONTACT_NOTIFICATION_EMAIL=info@flyway.in
CAREERS_NOTIFICATION_EMAIL=careers@flyway.in
PARTNER_NOTIFICATION_EMAIL=partners@flyway.in
```

<br/>

---

## 🌐 Production Deployment & Security

```bash
# 1. Collect static assets with WhiteNoise compression
python manage.py collectstatic --noinput

# 2. Run system deployment check
python manage.py check --deploy

# 3. Start production WSGI server
gunicorn flyway.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

### Production Environment Variables

```env
DEBUG=False
SECRET_KEY=generate-a-strong-random-50-char-secret-key
ALLOWED_HOSTS=flyway.in,www.flyway.in
CSRF_TRUSTED_ORIGINS=https://flyway.in,https://www.flyway.in

# SSL / HSTS Hardening
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
CSRF_COOKIE_SECURE=True
SESSION_COOKIE_SECURE=True
X_FRAME_OPTIONS=DENY
```

<br/>

---

## 📜 License

This project is open-source software licensed under the [MIT License](LICENSE).

<br/>

---

## 👨‍💻 Author & Contact

<div align="center">

<img src="https://img.shields.io/badge/-AMAN%20ANIL-0A2540?style=for-the-badge&labelColor=0A2540" height="40" alt="Aman Anil" />

**aka theamananil**

*Crafting digital experiences with passion and precision* ✨

<br/>

<a href="https://github.com/theamananil"><img src="https://img.shields.io/badge/GitHub-theamananil-black?style=for-the-badge&logo=github" alt="GitHub" /></a>
<a href="https://linkedin.com/in/theamananil"><img src="https://img.shields.io/badge/LinkedIn-theamananil-blue?style=for-the-badge&logo=linkedin" alt="LinkedIn" /></a>

<br/><br/>

📧 **[aman@theamananil.com](mailto:aman@theamananil.com)** &nbsp;|&nbsp; 🌐 **[theamananil.com](https://theamananil.com)**

<br/>

---

*Made with ❤️ by **Aman Anil** (theamananil)* ✨

</div>