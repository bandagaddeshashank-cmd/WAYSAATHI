"""Management command to seed the configurable 3-floor demonstration hospital."""

from django.core.management.base import BaseCommand

from apps.hospital.demo_seed import seed_demo_hospital


class Command(BaseCommand):
    help = 'Seed a configurable 3-floor demonstration hospital with all 10 initial departments.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Delete and recreate the demonstration hospital dataset.',
        )

    def handle(self, *args, **options):
        hospital = seed_demo_hospital(reset=options['reset'])
        self.stdout.write(
            self.style.SUCCESS(
                f'Demo hospital ready: "{hospital.name}" (id={hospital.pk}, '
                f'floors={hospital.floors.count()}, '
                f'departments={hospital.departments.count()}, '
                f'locations={hospital.locations.count()}, '
                f'connections={hospital.connections.count()})'
            )
        )
