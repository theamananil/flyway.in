import getpass
from django.apps import AppConfig


class AppConfig(AppConfig):
    name = 'app'

    def ready(self):
        try:
            from django.contrib.auth.management.commands import createsuperuser

            def custom_createsuperuser_handle(self, *args, **options):
                from django.contrib.auth.models import User

                self.stdout.write(self.style.MIGRATE_HEADING("--- Create Executive Superuser ---"))

                full_name = ""
                while not full_name.strip():
                    full_name = input("Full Name: ").strip()
                    if not full_name:
                        self.stderr.write("Error: Full Name cannot be blank.")

                email = ""
                while not email.strip():
                    email = input("Email Address: ").strip()
                    if not email:
                        self.stderr.write("Error: Email Address cannot be blank.")
                    elif '@' not in email:
                        self.stderr.write("Error: Please enter a valid email address.")

                base_username = email.split('@')[0]
                username = base_username
                counter = 1
                while User.objects.filter(username=username).exists():
                    username = f"{base_username}{counter}"
                    counter += 1

                password = ""
                while True:
                    pwd1 = getpass.getpass("Password: ")
                    pwd2 = getpass.getpass("Password (again): ")
                    if not pwd1:
                        self.stderr.write("Error: Password cannot be blank.")
                    elif pwd1 != pwd2:
                        self.stderr.write("Error: Your passwords did not match.")
                    else:
                        password = pwd1
                        break

                name_parts = full_name.split(maxsplit=1)
                first_name = name_parts[0]
                last_name = name_parts[1] if len(name_parts) > 1 else ""

                User.objects.create_superuser(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )
                self.stdout.write(self.style.SUCCESS(f"Superuser '{full_name}' ({email}) created successfully!"))

            createsuperuser.Command.handle = custom_createsuperuser_handle
        except Exception:
            pass
