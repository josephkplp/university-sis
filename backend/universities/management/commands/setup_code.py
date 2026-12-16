"""Print a one-time code for the on-premise install screen."""

from django.core.management.base import BaseCommand

from universities.services import needs_install, new_setup_code


class Command(BaseCommand):
    """``manage.py setup_code [--if-needed]``.

    The install screen asks for this code so that only someone with access to
    the server can create the installation's university. Each run replaces the
    previous code. With ``--if-needed`` it does nothing once installed.
    """

    help = "Create a one-time setup code for the on-premise install screen."

    def add_arguments(self, parser):
        """Declare ``--if-needed``."""
        parser.add_argument("--if-needed", action="store_true")

    def handle(self, *args, **options):
        """Print a fresh code while the installation still needs one."""
        if not needs_install():
            if not options["if_needed"]:
                self.stdout.write("Nothing to do: this installation already has its university (or is hosted).")
            return
        code = new_setup_code()
        line = "=" * 64
        self.stdout.write(
            f"\n{line}\n  FIRST-RUN SETUP\n  Open this server's address in a browser and enter the setup code:\n\n"
            f"      {code}\n\n  Lost it? Run: docker compose exec api python manage.py setup_code\n{line}\n"
        )
