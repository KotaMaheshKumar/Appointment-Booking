from django.core.management.base import BaseCommand, CommandError

from bookings.reminders import send_due_reminders


class Command(BaseCommand):
    help = "Email reminders for appointments in the next 24 hours."

    def handle(self, *args, **options):
        sent, failed = send_due_reminders()
        self.stdout.write(f"Reminders sent: {sent}")
        if failed:
            # A non-zero exit lets the server's scheduler report the problem.
            raise CommandError(f"Reminders failed: {failed}")
