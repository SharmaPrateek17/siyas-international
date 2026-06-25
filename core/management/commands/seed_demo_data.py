"""
Management command: seed_demo_data
Creates realistic demo data for investor presentations.

Usage: python manage.py seed_demo_data
       python manage.py seed_demo_data --clear  (wipe and reseed)
"""

import random
from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone


CUSTOMER_DATA = [
    ('Rahul Sharma', 'rahul.sharma@gmail.com', '9876543210'),
    ('Priya Patel', 'priya.patel@yahoo.com', '9812345678'),
    ('Amit Singh', 'amit.singh@outlook.com', '9901234567'),
    ('Sunita Reddy', 'sunita.reddy@gmail.com', '9834567890'),
    ('Vikram Nair', 'vikram.nair@hotmail.com', '9767890123'),
    ('Ananya Gupta', 'ananya.g@gmail.com', '9845678901'),
    ('Rohan Mehta', 'rohan.mehta@gmail.com', '9923456789'),
    ('Divya Krishnan', 'divya.k@outlook.com', '9890123456'),
    ('Suresh Joshi', 'suresh.j@yahoo.com', '9756789012'),
    ('Neha Agarwal', 'neha.agarwal@gmail.com', '9867890123'),
    ('Kiran Rao', 'kiran.rao@gmail.com', '9912345678'),
    ('Pooja Sharma', 'pooja.s@gmail.com', '9823456789'),
]

DEVICE_DATA = [
    ('laptop', 'Dell Inspiron 15', 'Screen cracked after drop, touchpad not working'),
    ('laptop', 'HP Pavilion 14', 'Laptop not turning on, battery issue'),
    ('laptop', 'Lenovo ThinkPad X1', 'Keyboard keys sticking, some not registering'),
    ('desktop', 'Assembled PC (i5 10th Gen)', 'Blue screen of death, frequent restarts'),
    ('laptop', 'Apple MacBook Air M1', 'Charging port loose, not charging properly'),
    ('phone', 'Samsung Galaxy S23', 'Screen shattered, touch not responding'),
    ('tablet', 'iPad Air 5th Gen', 'Camera not working, software issues'),
    ('laptop', 'ASUS VivoBook 15', 'Overheating, shuts down randomly'),
    ('desktop', 'Dell OptiPlex 7090', 'Hard drive failure, data recovery needed'),
    ('laptop', 'Acer Aspire 5', 'Wi-Fi adapter not detected, no internet'),
    ('printer', 'HP LaserJet Pro', 'Paper jam, printer offline'),
    ('laptop', 'MSI Gaming GF63', 'GPU overheating, thermal paste replacement needed'),
    ('phone', 'OnePlus 11', 'Speaker not working, audio issues'),
    ('laptop', 'Samsung Galaxy Book2', 'Hinge broken, screen wobbles'),
    ('desktop', 'Lenovo IdeaCentre', 'RAM upgrade and SSD installation'),
]

LINE_ITEMS = [
    ('Screen Replacement', 1, Decimal('4500')),
    ('Battery Replacement', 1, Decimal('2200')),
    ('Keyboard Replacement', 1, Decimal('1800')),
    ('Thermal Paste + Cleaning', 1, Decimal('800')),
    ('RAM Upgrade (8GB)', 1, Decimal('2800')),
    ('SSD Installation (512GB)', 1, Decimal('4200')),
    ('Data Recovery Service', 1, Decimal('3500')),
    ('Motherboard Repair', 1, Decimal('3000')),
    ('Wi-Fi Card Replacement', 1, Decimal('1500')),
    ('Charging Port Repair', 1, Decimal('1200')),
    ('Operating System Reinstallation', 1, Decimal('600')),
    ('Labour Charges', 1, Decimal('500')),
    ('Screen Digitizer', 1, Decimal('2800')),
    ('Hinge Repair', 1, Decimal('1600')),
]


class Command(BaseCommand):
    help = 'Seed demo data for investor presentation'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing data before seeding')

    def handle(self, *args, **options):
        from accounts.models import StaffUser
        from customers.models import Customer
        from tickets.models import RepairTicket, DeviceImage, TicketStatusLog
        from billing.models import Invoice, InvoiceItem, Payment

        if options['clear']:
            self.stdout.write(' Clearing existing data...')
            Payment.objects.all().delete()
            Invoice.objects.all().delete()
            TicketStatusLog.objects.all().delete()
            RepairTicket.objects.all().delete()
            Customer.objects.all().delete()
            StaffUser.objects.filter(is_superuser=False).delete()
            self.stdout.write(self.style.SUCCESS('  [OK] Cleared'))

        self.stdout.write('\n[*] Seeding demo data for Siya\'s International...\n')

        # 1. Create staff users
        self.stdout.write('[*] Creating staff accounts...')
        manager, _ = StaffUser.objects.get_or_create(
            username='manager',
            defaults={
                'first_name': 'Siya',
                'last_name': 'Patel',
                'email': 'manager@siyasinternational.com',
                'role': StaffUser.Role.MANAGER,
                'is_staff': True,
            }
        )
        manager.set_password('demo1234')
        manager.save()

        tech1, _ = StaffUser.objects.get_or_create(
            username='prateek',
            defaults={
                'first_name': 'Prateek',
                'last_name': 'Sharma',
                'email': 'prateek@siyasinternational.com',
                'role': StaffUser.Role.TECHNICIAN,
                'phone': '9876543200',
            }
        )
        tech1.set_password('demo1234')
        tech1.save()

        tech2, _ = StaffUser.objects.get_or_create(
            username='rahul_tech',
            defaults={
                'first_name': 'Rahul',
                'last_name': 'Verma',
                'email': 'rahul@siyasinternational.com',
                'role': StaffUser.Role.TECHNICIAN,
                'phone': '9876543211',
            }
        )
        tech2.set_password('demo1234')
        tech2.save()
        self.stdout.write(self.style.SUCCESS('   3 staff accounts (manager / prateek / rahul_tech, password: demo1234)'))

        # 2. Create customers
        self.stdout.write(' Creating customers...')
        customers = []
        for full_name, email, phone in CUSTOMER_DATA:
            cust, _ = Customer.objects.get_or_create(
                email=email,
                defaults={'full_name': full_name, 'phone': phone}
            )
            customers.append(cust)
        self.stdout.write(self.style.SUCCESS(f'   {len(customers)} customers'))

        # 3. Create tickets across different dates and statuses
        self.stdout.write(' Creating repair tickets...')
        technicians = [tech1, tech2, None]
        statuses_weighted = (
            [RepairTicket.Status.ON_REVIEW] * 4 +
            [RepairTicket.Status.IN_PROGRESS] * 5 +
            [RepairTicket.Status.RESOLVED] * 9 +
            [RepairTicket.Status.REJECTED] * 2
        )

        tickets_created = []
        now = timezone.now()

        for i, (device_type, brand_model, problem) in enumerate(DEVICE_DATA):
            customer = customers[i % len(customers)]
            status = statuses_weighted[i % len(statuses_weighted)]
            days_ago = random.randint(1, 45)
            created_time = now - timedelta(days=days_ago, hours=random.randint(0, 12))
            technician = random.choice(technicians)

            ticket = RepairTicket(
                customer=customer,
                device_type=device_type,
                brand_model=brand_model,
                problem_description=problem,
                status=status,
                assigned_to=technician,
                estimated_cost=Decimal(str(random.choice([1500, 2000, 2800, 3500, 4500, 6000, 8000]))),
                internal_notes=f'Customer dropped off device on {created_time.strftime("%d %b %Y")}.' if i % 3 == 0 else '',
            )
            ticket.save()

            # Set created_at to past (requires update after save)
            RepairTicket.objects.filter(pk=ticket.pk).update(
                created_at=created_time,
                updated_at=created_time + timedelta(hours=random.randint(1, 24)),
            )

            # Create status log
            TicketStatusLog.objects.create(
                ticket=ticket,
                old_status=RepairTicket.Status.ON_REVIEW,
                new_status=RepairTicket.Status.ON_REVIEW,
                note='Repair request received from customer.',
                timestamp=created_time,
            )

            if status in (RepairTicket.Status.IN_PROGRESS, RepairTicket.Status.RESOLVED, RepairTicket.Status.REJECTED):
                TicketStatusLog.objects.create(
                    ticket=ticket,
                    old_status=RepairTicket.Status.ON_REVIEW,
                    new_status=RepairTicket.Status.IN_PROGRESS,
                    changed_by=tech1,
                    note='Device inspected. Fault identified. Repair in progress.',
                    timestamp=created_time + timedelta(hours=4),
                )

            if status == RepairTicket.Status.RESOLVED:
                TicketStatusLog.objects.create(
                    ticket=ticket,
                    old_status=RepairTicket.Status.IN_PROGRESS,
                    new_status=RepairTicket.Status.RESOLVED,
                    changed_by=tech1,
                    note='Repair completed successfully. Device tested and ready for pickup.',
                    timestamp=created_time + timedelta(days=random.randint(1, 3)),
                )

            if status == RepairTicket.Status.REJECTED:
                TicketStatusLog.objects.create(
                    ticket=ticket,
                    old_status=RepairTicket.Status.IN_PROGRESS,
                    new_status=RepairTicket.Status.REJECTED,
                    changed_by=manager,
                    note='Repair not economically viable. Cost of repair exceeds device value.',
                    timestamp=created_time + timedelta(days=1),
                )

            tickets_created.append(ticket)

        self.stdout.write(self.style.SUCCESS(f'   {len(tickets_created)} tickets'))

        # 4. Create invoices for resolved tickets
        self.stdout.write(' Creating invoices...')
        invoices_created = 0
        for ticket in tickets_created:
            if ticket.status != RepairTicket.Status.RESOLVED:
                continue
            if hasattr(ticket, 'invoice'):
                continue

            invoice = Invoice(
                ticket=ticket,
                customer=ticket.customer,
                created_by=manager,
                tax_rate=Decimal('18.00'),
            )
            invoice.save()

            # Add 1-3 line items
            num_items = random.randint(1, 3)
            selected_items = random.sample(LINE_ITEMS, min(num_items, len(LINE_ITEMS)))
            for desc, qty, price in selected_items:
                InvoiceItem.objects.create(
                    invoice=invoice,
                    description=desc,
                    quantity=qty,
                    unit_price=price,
                )

            invoice.calculate_totals()
            invoice.save()

            # Record payment for some invoices
            payment_choice = random.choice(['paid', 'partial', 'pending'])
            if payment_choice == 'paid':
                Payment.objects.create(
                    invoice=invoice,
                    amount=invoice.total,
                    method=random.choice(['cash', 'online']),
                    recorded_by=manager,
                    notes='Full payment received.',
                )
                invoice.amount_paid = invoice.total
                invoice.payment_status = Invoice.PaymentStatus.PAID
                invoice.save()
            elif payment_choice == 'partial':
                partial = (invoice.total / 2).quantize(Decimal('0.01'))
                Payment.objects.create(
                    invoice=invoice,
                    amount=partial,
                    method='cash',
                    recorded_by=manager,
                    notes='Partial advance received.',
                )
                invoice.amount_paid = partial
                invoice.payment_status = Invoice.PaymentStatus.PARTIAL
                invoice.save()

            invoices_created += 1

        self.stdout.write(self.style.SUCCESS(f'   {invoices_created} invoices'))

        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS(' Demo data seeded successfully!\n'))
        self.stdout.write(' Summary:')
        self.stdout.write(f'   Staff:     3 accounts')
        self.stdout.write(f'   Customers: {Customer.objects.count()}')
        self.stdout.write(f'   Tickets:   {RepairTicket.objects.count()}')
        self.stdout.write(f'   Invoices:  {Invoice.objects.count()}')
        self.stdout.write(f'   Payments:  {Payment.objects.count()}')
        self.stdout.write('\n Login credentials:')
        self.stdout.write('   Manager:    username=manager   password=demo1234')
        self.stdout.write('   Technician: username=prateek  password=demo1234')
        self.stdout.write('='*50 + '\n')
