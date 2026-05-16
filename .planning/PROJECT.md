# Siya's International — Digital Repair Management System

## What This Is

A full-stack digital repair management system for Siya's International, a computer and laptop repair shop. The system replaces all paper-based workflows with a fully digital pipeline: customers fill an intake form on a shop tablet or via the website, staff manages repairs through an admin dashboard, customers receive email updates with tracking links, and invoices are generated as digital PDFs. Built with Django (Python) and deployed on Railway/Render for investor demonstration.

**Developer:** Prateek

## Core Value

Customers can submit a repair request and track its progress without any paper, phone calls, or in-person follow-ups — the entire repair lifecycle from intake to invoice is digital and transparent.

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

(None yet — ship to validate)

### Active

<!-- Current scope. Building toward these. -->

**Customer Intake:**
- [ ] Customer can fill a repair request form on shop tablet or website
- [ ] Form captures: full name, email, phone, device type, brand/model, problem description, optional device images
- [ ] Form submission generates a unique ticket ID automatically
- [ ] QR code generated for each ticket for quick status lookup

**Ticket Management:**
- [ ] Staff can view all repair tickets in the admin dashboard
- [ ] Each ticket has statuses: On Review → Resolved / Rejected
- [ ] Staff can update ticket status with notes
- [ ] Staff can assign tickets to technicians (1 manager, 1 technician)
- [ ] Staff can add repair cost estimation to tickets
- [ ] Full repair history/logs maintained per ticket

**Authentication & Roles:**
- [ ] Staff-only login (no customer accounts)
- [ ] Two roles: Manager (full access) and Technician (limited access)
- [ ] Django built-in authentication system

**Customer Tracking:**
- [ ] Customers track repair status via a link sent in email (no login required)
- [ ] Tracking page shows current status, technician notes, and estimated cost
- [ ] QR code on receipt also leads to tracking page

**Notifications:**
- [ ] Email notifications sent on ticket creation (confirmation)
- [ ] Email notifications sent on status changes
- [ ] Email contains direct tracking link

**Billing & Invoicing:**
- [ ] Digital invoice generation as PDF
- [ ] Payment tracking: cash or online
- [ ] Payment status: Pending / Paid / Partial
- [ ] Invoice includes itemized repair costs, taxes, total

**Admin Dashboard:**
- [ ] Overview analytics: total tickets, open/resolved/rejected counts, revenue
- [ ] Customer records management (search, filter)
- [ ] Ticket management with filters (status, date, technician, payment)
- [ ] Billing overview and payment tracking
- [ ] Export reports (CSV/PDF)

**Design & UX:**
- [ ] Modern, clean, professional repair shop UI
- [ ] Tablet-friendly responsive form (touch-optimized)
- [ ] Smooth animations and transitions
- [ ] Mobile-responsive dashboard
- [ ] Investor-demo quality polish

### Out of Scope

- WhatsApp/SMS notifications — high complexity and cost, defer to v2
- Customer login/accounts — customers track via email link only
- Online payment gateway integration (Razorpay/Stripe) — v1 tracks payment status manually, v2 adds gateway
- Multi-branch support — single shop for v1
- Mobile native app — web-first, responsive design covers tablet/mobile
- Real-time chat with customers — not needed for repair workflow
- Inventory management — separate concern, not core to repair tracking
- Video uploads — images sufficient for device documentation

## Context

- **Business:** Computer and laptop repair shop (Siya's International)
- **Team size:** 2 staff (1 manager, 1 technician)
- **Target deployment:** Railway or Render (simple cloud hosting for investor demos)
- **Primary device:** Shop tablet for customer intake, desktop/laptop for staff dashboard
- **Customer interaction:** Walk-in → fill form on tablet → receive email updates → pick up repaired device
- **Revenue model:** Service fees for repairs
- **Audience for demo:** Investors — needs to look polished and professional
- **Developer:** Prateek (solo developer)

## Constraints

- **Tech Stack**: Django (Python) with HTML/CSS/JS frontend — Python-centric, using Django's built-in features (ORM, auth, admin, email)
- **Database**: SQLite for development, PostgreSQL for production (Railway/Render default)
- **Deployment**: Must be deployable on Railway or Render with minimal configuration
- **Authentication**: Django built-in auth only — no third-party auth services
- **Notifications**: Email only for v1 (Python `smtplib` or Django email backend)
- **Budget**: Minimal — use free tiers where possible (Railway/Render free plans)
- **Timeline**: Investor-ready demo as primary milestone

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Django over FastAPI | Django includes admin panel, ORM, auth, forms, templates — everything needed out of the box. FastAPI would require assembling these separately. | — Pending |
| No customer accounts | Simplifies architecture. Customers only need a tracking link — no password management, no login friction. | — Pending |
| Email-only notifications | WhatsApp Business API requires approval and costs money. Email is free and sufficient for v1. | — Pending |
| SQLite → PostgreSQL migration path | Start with SQLite for fast development, deploy with PostgreSQL on Railway/Render. Django ORM makes this seamless. | — Pending |
| Manual payment tracking over payment gateway | Avoids payment gateway integration complexity and fees for v1. Most repair shop payments are cash/UPI in-person. | — Pending |
| Server-rendered templates over SPA | Django templates + HTMX/vanilla JS keeps the stack simple and Python-centric. No build step, no Node.js dependency. | — Pending |

## Project Report

A detailed project report will be maintained throughout all phases of development, documenting:
- Phase objectives and deliverables
- Technical decisions made during implementation
- Challenges encountered and solutions applied
- Test results and verification evidence
- Progress metrics and timeline

**Developer:** Prateek
**Report Location:** `.planning/REPORT.md` (created and updated at each phase transition)

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-05-16 after initialization*
