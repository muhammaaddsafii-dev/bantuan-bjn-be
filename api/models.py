from django.db import models


class Kecamatan(models.Model):
    nama = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'kecamatan'
        verbose_name_plural = 'Kecamatan'

    def __str__(self):
        return self.nama


class JenisBantuan(models.Model):
    nama = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'jenis_bantuan'
        verbose_name_plural = 'Jenis Bantuan'

    def __str__(self):
        return self.nama


class PenerimaBantuan(models.Model):
    nama_kepala_keluarga = models.CharField(max_length=200)
    jumlah_anggota_keluarga = models.IntegerField()
    kecamatan = models.ForeignKey(
        Kecamatan, 
        on_delete=models.PROTECT,
        related_name='penerima_bantuan'
    )
    nama_desa = models.CharField(max_length=100)
    alamat = models.TextField()
    jenis_bantuan = models.ForeignKey(
        JenisBantuan,
        on_delete=models.PROTECT,
        related_name='penerima_bantuan'
    )
    pendapatan_per_bulan = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Lokasi disimpan sebagai latitude dan longitude terpisah
    latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'penerima_bantuan'
        verbose_name_plural = 'Penerima Bantuan'

    def __str__(self):
        return f"{self.nama_kepala_keluarga} - {self.jenis_bantuan.nama}"


class Photo(models.Model):
    penerima_bantuan = models.ForeignKey(
        PenerimaBantuan,
        on_delete=models.CASCADE,
        related_name='photos'
    )
    file_path = models.URLField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'photo'
        verbose_name_plural = 'Photos'

    def __str__(self):
        return f"Photo {self.id} - {self.penerima_bantuan.nama_kepala_keluarga}"