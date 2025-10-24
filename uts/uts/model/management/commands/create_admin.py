from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

from uts.model.models import AppUser


class Command(BaseCommand):
    help = 'Create a default admin user and AppUser (username=admin, password=adminpass).'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='admin')
        parser.add_argument('--email', default='admin@example.com')
        parser.add_argument('--password', default='admin123')

    def handle(self, *args, **options):
        username = options['username']
        email = options['email']
        password = options['password']

        if User.objects.filter(username=username).exists():
            user = User.objects.get(username=username)
            created = False
            self.stdout.write(self.style.WARNING(f"User '{username}' already exists."))
        else:
            user = User.objects.create_superuser(username=username, email=email, password=password)
            created = True
            self.stdout.write(self.style.SUCCESS(f"Created superuser '{username}'"))

        # ensure AppUser exists and is admin
        au, a_created = AppUser.objects.get_or_create(user=user, defaults={'category': 'admin'})
        if not a_created and au.category != 'admin':
            au.category = 'admin'
            au.save()
        if created:
            self.stdout.write(self.style.SUCCESS(f"AppUser for '{username}' created with category=admin"))
        else:
            self.stdout.write(self.style.SUCCESS(f"AppUser for '{username}' ready (category={au.category})"))
