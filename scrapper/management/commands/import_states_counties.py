import csv
from django.core.management.base import BaseCommand
from scrapper.models import State, County

class Command(BaseCommand):
    help = "Import States and Counties from CSV files"

    def handle(self, *args, **kwargs):

        # -------- Import States --------
        with open('states.csv', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                State.objects.get_or_create(
                    code=row['state_code'].upper(),
                    defaults={'name': row['state_name']}
                )

        self.stdout.write(self.style.SUCCESS("States imported successfully"))

        # -------- Import Counties --------
        with open('county_list.csv', newline='', ) as f:
            reader = csv.DictReader(f)
            for row in reader:
                print(row)
                try:
                    state = State.objects.get(code=row['state_code'].upper())
                    County.objects.get_or_create(
                        state=state,
                        name=row['county_name'],
                        defaults={
                            'base_url': row['base_url'],
                            'is_active': row['is_active'].lower() == 'true'
                        }
                    )
                except State.DoesNotExist:
                    self.stdout.write(
                        self.style.WARNING(f"State not found: {row['state_code']}")
                    )

        self.stdout.write(self.style.SUCCESS("Counties imported successfully"))
