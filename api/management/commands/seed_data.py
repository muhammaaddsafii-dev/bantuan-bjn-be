from django.core.management.base import BaseCommand
from api.models import Kecamatan, JenisBantuan


class Command(BaseCommand):
    help = 'Seed database with default data'

    def handle(self, *args, **kwargs):
        self.stdout.write('Seeding data...')
        
        # Kecamatan data
        kecamatan_list = [
            'Bojonegoro Kota', 'Balen', 'Baureno', 'Bubulan', 'Dander',
            'Gayam', 'Gondang', 'Kalitidu', 'Kanor', 'Kapas', 'Kasiman',
            'Kedewan', 'Kedungadem', 'Kepohbaru', 'Malo', 'Margomulyo',
            'Ngambon', 'Ngasem', 'Ngraho', 'Padangan', 'Purwosari',
            'Sekar', 'Sugihwaras', 'Sukosewu', 'Sumberrejo', 'Temayang',
            'Trucuk'
        ]
        
        for nama in kecamatan_list:
            obj, created = Kecamatan.objects.get_or_create(nama=nama)
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created: Kecamatan {nama}'))
            else:
                self.stdout.write(f'- Already exists: Kecamatan {nama}')
        
        # Jenis Bantuan data
        jenis_bantuan_list = ['PKH', 'BPNT', 'BST', 'BLT', 'Raskin']
        
        for nama in jenis_bantuan_list:
            obj, created = JenisBantuan.objects.get_or_create(nama=nama)
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created: Jenis Bantuan {nama}'))
            else:
                self.stdout.write(f'- Already exists: Jenis Bantuan {nama}')
        
        self.stdout.write(self.style.SUCCESS('\n✅ Successfully seeded data!'))