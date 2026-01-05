"""
Django management command to run Huey consumer.
"""
from django.core.management.base import BaseCommand
from app.huey import huey


class Command(BaseCommand):
    help = 'Run Huey consumer for async task processing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--workers',
            type=int,
            default=4,
            help='Number of worker threads'
        )

    def handle(self, *args, **options):
        workers = options.get('workers', 4)
        self.stdout.write(self.style.SUCCESS(f'Starting Huey consumer with {workers} workers...'))
        self.stdout.flush()
        
        # Run Huey consumer - create consumer and run
        from huey.consumer import Consumer
        consumer = Consumer(huey, workers=workers, worker_type='thread')
        consumer.run()
