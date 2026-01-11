from django.core.management.base import BaseCommand
from api.models import Kecamatan, JenisBantuan, PenerimaBantuan, Photo
from decimal import Decimal
import random


class Command(BaseCommand):
    help = 'Create dummy data for Penerima Bantuan'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=50,
            help='Number of dummy records to create (default: 50)'
        )

    def handle(self, *args, **kwargs):
        count = kwargs['count']
        
        self.stdout.write('Creating dummy data...')
        
        # Data dummy nama kepala keluarga
        nama_depan = [
            'Ahmad', 'Budi', 'Citra', 'Dedi', 'Eko', 'Fajar', 'Guntur', 'Hadi',
            'Indra', 'Joko', 'Kartini', 'Lestari', 'Made', 'Nur', 'Oka',
            'Putri', 'Qori', 'Rizki', 'Siti', 'Tono', 'Umar', 'Vina', 'Wati',
            'Yanto', 'Zainal', 'Ani', 'Bambang', 'Dewi', 'Eka', 'Fitri'
        ]
        
        nama_belakang = [
            'Santoso', 'Wijaya', 'Pratama', 'Kurniawan', 'Hidayat', 'Setiawan',
            'Permana', 'Nugroho', 'Saputra', 'Wibowo', 'Kusuma', 'Pranoto',
            'Utomo', 'Hakim', 'Rohman', 'Basuki', 'Suryanto', 'Handoko',
            'Cahyono', 'Riyanto', 'Susanto', 'Mulyono', 'Wardoyo', 'Sudirman',
            'Gunawan', 'Firmansyah', 'Syahputra', 'Hermawan', 'Irawan', 'Jaya'
        ]
        
        # Data dummy nama desa
        desa_list = [
            'Sukorejo', 'Kauman', 'Ledokkulon', 'Mojokampung', 'Kadipaten',
            'Sumbang', 'Sukosari', 'Ngumpakdalem', 'Tapelan', 'Padangan',
            'Ngringinrejo', 'Panjunan', 'Kalangan', 'Gondang', 'Banjaran',
            'Kepohkencono', 'Ngasem', 'Ngraho', 'Balen', 'Dander',
            'Sugihwaras', 'Trucuk', 'Malo', 'Bubulan', 'Margomulyo',
            'Kasiman', 'Kalitidu', 'Kanor', 'Sumberrejo', 'Temayang'
        ]
        
        # Data dummy jalan
        jalan_list = [
            'Jl. Merdeka', 'Jl. Sudirman', 'Jl. Diponegoro', 'Jl. Gatot Subroto',
            'Jl. Ahmad Yani', 'Jl. Veteran', 'Jl. Pahlawan', 'Jl. Raya Desa',
            'Jl. Mawar', 'Jl. Melati', 'Jl. Anggrek', 'Jl. Kenanga',
            'Jl. Teratai', 'Jl. Dahlia', 'Jl. Kartini', 'Jl. Cut Nyak Dien',
            'Jl. Dewi Sartika', 'Jl. Pangeran Diponegoro', 'Jl. Hasanudin',
            'Jl. Imam Bonjol'
        ]
        
        # Koordinat area Bojonegoro (latitude, longitude)
        # Bojonegoro terletak di sekitar -7.15, 111.88
        base_lat = -7.150370
        base_lon = 111.882050
        
        # Get all kecamatan dan jenis bantuan
        kecamatan_list = list(Kecamatan.objects.all())
        jenis_bantuan_list = list(JenisBantuan.objects.all())
        
        if not kecamatan_list:
            self.stdout.write(self.style.ERROR('❌ No Kecamatan found! Run: python manage.py seed_data'))
            return
        
        if not jenis_bantuan_list:
            self.stdout.write(self.style.ERROR('❌ No Jenis Bantuan found! Run: python manage.py seed_data'))
            return
        
        # Create dummy data
        created_count = 0
        for i in range(count):
            try:
                nama_kk = f"{random.choice(nama_depan)} {random.choice(nama_belakang)}"
                jumlah_anggota = random.randint(2, 8)
                kecamatan = random.choice(kecamatan_list)
                desa = random.choice(desa_list)
                jalan = random.choice(jalan_list)
                nomor = random.randint(1, 999)
                alamat = f"{jalan} No. {nomor}, RT {random.randint(1, 10):02d}/RW {random.randint(1, 5):02d}"
                jenis_bantuan = random.choice(jenis_bantuan_list)
                
                # Pendapatan acak antara 500rb - 3jt
                pendapatan = Decimal(random.randint(500000, 3000000))
                
                # Generate koordinat acak di sekitar Bojonegoro
                # Radius sekitar 0.3 derajat (sekitar 33km)
                lat_offset = random.uniform(-0.3, 0.3)
                lon_offset = random.uniform(-0.3, 0.3)
                latitude = Decimal(str(round(base_lat + lat_offset, 6)))
                longitude = Decimal(str(round(base_lon + lon_offset, 6)))
                
                # Create penerima bantuan
                penerima = PenerimaBantuan.objects.create(
                    nama_kepala_keluarga=nama_kk,
                    jumlah_anggota_keluarga=jumlah_anggota,
                    kecamatan=kecamatan,
                    nama_desa=desa,
                    alamat=alamat,
                    jenis_bantuan=jenis_bantuan,
                    pendapatan_per_bulan=pendapatan,
                    latitude=latitude,
                    longitude=longitude
                )
                
                created_count += 1
                
                if (i + 1) % 10 == 0:
                    self.stdout.write(f'Created {i + 1}/{count} records...')
                
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Error creating record {i+1}: {str(e)}'))
        
        self.stdout.write(self.style.SUCCESS(f'\n✅ Successfully created {created_count} dummy Penerima Bantuan!'))
        
        # Show statistics
        total = PenerimaBantuan.objects.count()
        self.stdout.write(f'\n📊 Total Penerima Bantuan in database: {total}')