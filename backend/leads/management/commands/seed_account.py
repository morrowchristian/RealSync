"""Seed an account with realistic sample data for demos and screenshots.

Usage:
    python manage.py seed_account [--username christian]

Idempotent: re-running does not duplicate leads, estimates, contracts,
or follow-ups. Sample people are fictional (example.com / 555 numbers).
"""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from contracts.models import Contract, Estimate
from leads.models import FollowUp, Lead

LEADS = [
    ("Sarah Mitchell", "sarah.mitchell@example.com", "(423) 555-0142",
     "214 Oakwood Drive, Cleveland, TN 37312", "new", "referral", "phone", "",
     "Kitchen faucet leaking at the base and garbage disposal humming. "
     "Wants both looked at this week.", 1),
    ("James Carter", "james.carter@example.com", "(423) 555-0117",
     "88 Bent Creek Lane, Cleveland, TN 37323", "contacted", "website", "email", "",
     "AC running constantly upstairs. Asked for a replacement quote and "
     "financing options.", 3),
    ("Emily Rodriguez", "emily.rodriguez@example.com", "(423) 555-0163",
     "1205 Mouse Creek Road, Cleveland, TN 37312", "qualified", "social_media",
     "either", "",
     "Primary bathroom remodel - walk-in shower, tile, double vanity. "
     "Budget confirmed, wants start date in January.", 5),
    ("David Thompson", "david.thompson@example.com", "(423) 555-0109",
     "47 Rolling Hills Drive, Charleston, TN 37310", "converted", "referral",
     "phone", "",
     "50-gallon water heater replacement. Signed and scheduled.", 9),
    ("Lisa Nguyen", "lisa.nguyen@example.com", "(423) 555-0135",
     "631 Georgetown Road, Cleveland, TN 37311", "new", "walk_in", "email", "",
     "200-amp panel upgrade before adding a hot tub circuit.", 0),
    ("Robert Hayes", "robert.hayes@example.com", "(423) 555-0128",
     "19 Pine Forest Court, Cleveland, TN 37323", "contacted", "advertising",
     "phone", "",
     "Roof leak over the garage after the last storm. Also asked about "
     "gutter guards.", 4),
    ("Amanda Brooks", "amanda.brooks@example.com", "(423) 555-0151",
     "902 Keith Street NW, Cleveland, TN 37311", "qualified", "website",
     "email", "Brooks Property Group",
     "Deck repair and railing replacement on a rental property. Needs "
     "itemized estimate for owner approval.", 6),
    ("Michael Turner", "michael.turner@example.com", "(423) 555-0174",
     "3550 Peerless Road, Cleveland, TN 37312", "lost", "other", "either", "",
     "Chose another contractor on price for the kitchen remodel. Keep in "
     "touch for spring.", 12),
]

ESTIMATES = [
    ("emily.rodriguez@example.com", "Primary bathroom remodel",
     "Walk-in shower, tile, double vanity, fixtures.", "18450.00", "sent", 2),
    ("david.thompson@example.com", "50-gallon water heater replacement",
     "Unit, expansion tank, haul-away included.", "2150.00", "won", 8),
    ("amanda.brooks@example.com", "Deck repair and railing replacement",
     "Replace rotted boards, new aluminum railing.", "4875.00", "followed_up", 3),
    ("james.carter@example.com", "3-ton AC system replacement",
     "16 SEER condenser and air handler.", "9200.00", "sent", 1),
]

CONTRACTS = [
    ("david.thompson@example.com", "signed"),
    ("emily.rodriguez@example.com", "pending"),
]

FOLLOW_UPS = [
    ("sarah.mitchell@example.com", None,
     "Call Sarah about faucet and disposal visit", 1, False),
    ("james.carter@example.com", "3-ton AC system replacement",
     "Follow up on AC estimate", 2, False),
    ("emily.rodriguez@example.com", "Primary bathroom remodel",
     "Check contract signature", 4, False),
    ("robert.hayes@example.com", None, "Send gutter guard pricing", 6, False),
    ("david.thompson@example.com", None,
     "Confirm water heater install window", -1, True),
]


class Command(BaseCommand):
    help = "Seed an account with sample leads, estimates, contracts, follow-ups."

    def add_arguments(self, parser):
        parser.add_argument("--username", default="christian")

    def handle(self, *args, **options):
        User = get_user_model()
        try:
            agent = User.objects.get(username=options["username"])
        except User.DoesNotExist:
            raise CommandError(f"No user named {options['username']!r}")

        now = timezone.now()
        today = now.date()

        leads = {}
        for (name, email, phone, addr, status, source, contact,
             company, notes, days) in LEADS:
            lead, _ = Lead.objects.get_or_create(
                agent=agent, email=email,
                defaults=dict(
                    full_name=name, phone=phone, property_address=addr,
                    status=status, lead_source=source,
                    preferred_contact=contact, company=company, notes=notes,
                    created_at=now - timedelta(days=days),
                ),
            )
            leads[email] = lead

        estimates = {}
        for email, title, desc, amount, status, days in ESTIMATES:
            est, _ = Estimate.objects.get_or_create(
                lead=leads[email], title=title,
                defaults=dict(
                    description=desc, amount=Decimal(amount), status=status,
                    date_sent=today - timedelta(days=days),
                ),
            )
            estimates[title] = est

        for email, status in CONTRACTS:
            lead = leads[email]
            if not Contract.objects.filter(lead=lead, status=status).exists():
                contract = Contract(lead=lead, status=status)
                contract.document.save(
                    f"contract-{lead.id}.pdf",
                    ContentFile(b"%PDF-1.4 seed contract\n"),
                    save=True,
                )

        for email, est_title, title, due_in, done in FOLLOW_UPS:
            FollowUp.objects.get_or_create(
                lead=leads[email], title=title,
                defaults=dict(
                    estimate=estimates.get(est_title) if est_title else None,
                    due_date=today + timedelta(days=due_in),
                    completed=done,
                ),
            )

        self.stdout.write(self.style.SUCCESS(
            "Seeded: {} leads, {} estimates, {} contracts, {} follow-ups".format(
                Lead.objects.filter(agent=agent).count(),
                Estimate.objects.filter(lead__agent=agent).count(),
                Contract.objects.filter(lead__agent=agent).count(),
                FollowUp.objects.filter(lead__agent=agent).count(),
            )
        ))
