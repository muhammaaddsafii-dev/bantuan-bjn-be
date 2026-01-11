from django.contrib import admin
from .models import Kecamatan, JenisBantuan, PenerimaBantuan, Photo


@admin.register(Kecamatan)
class KecamatanAdmin(admin.ModelAdmin):
    list_display = ['id', 'nama', 'created_at', 'updated_at']
    search_fields = ['nama']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(JenisBantuan)
class JenisBantuanAdmin(admin.ModelAdmin):
    list_display = ['id', 'nama', 'created_at', 'updated_at']
    search_fields = ['nama']
    readonly_fields = ['created_at', 'updated_at']


class PhotoInline(admin.TabularInline):
    model = Photo
    extra = 1
    readonly_fields = ['created_at', 'updated_at']


@admin.register(PenerimaBantuan)
class PenerimaBantuanAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'nama_kepala_keluarga', 'kecamatan',
        'nama_desa', 'jenis_bantuan', 'pendapatan_per_bulan',
        'created_at'
    ]
    list_filter = ['kecamatan', 'jenis_bantuan', 'created_at']
    search_fields = ['nama_kepala_keluarga', 'nama_desa', 'alamat']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [PhotoInline]
    
    fieldsets = (
        ('Informasi Kepala Keluarga', {
            'fields': ('nama_kepala_keluarga', 'jumlah_anggota_keluarga')
        }),
        ('Lokasi', {
            'fields': ('kecamatan', 'nama_desa', 'alamat', 'latitude', 'longitude')
        }),
        ('Bantuan', {
            'fields': ('jenis_bantuan', 'pendapatan_per_bulan')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ['id', 'penerima_bantuan', 'file_path', 'created_at']
    list_filter = ['created_at']
    search_fields = ['penerima_bantuan__nama_kepala_keluarga']
    readonly_fields = ['created_at', 'updated_at']