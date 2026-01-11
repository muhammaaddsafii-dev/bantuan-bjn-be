from rest_framework import serializers
from .models import Kecamatan, JenisBantuan, PenerimaBantuan, Photo


class KecamatanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Kecamatan
        fields = ['id', 'nama', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class JenisBantuanSerializer(serializers.ModelSerializer):
    class Meta:
        model = JenisBantuan
        fields = ['id', 'nama', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class PhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Photo
        fields = ['id', 'penerima_bantuan', 'file_path', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class PenerimaBantuanSerializer(serializers.ModelSerializer):
    photos = PhotoSerializer(many=True, read_only=True)
    kecamatan_nama = serializers.CharField(source='kecamatan.nama', read_only=True)
    jenis_bantuan_nama = serializers.CharField(source='jenis_bantuan.nama', read_only=True)

    class Meta:
        model = PenerimaBantuan
        fields = [
            'id', 'nama_kepala_keluarga', 'jumlah_anggota_keluarga',
            'kecamatan', 'kecamatan_nama', 'nama_desa', 'alamat',
            'jenis_bantuan', 'jenis_bantuan_nama', 'pendapatan_per_bulan',
            'latitude', 'longitude', 'photos',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class PenerimaBantuanCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PenerimaBantuan
        fields = [
            'id', 'nama_kepala_keluarga', 'jumlah_anggota_keluarga',
            'kecamatan', 'nama_desa', 'alamat', 'jenis_bantuan',
            'pendapatan_per_bulan', 'latitude', 'longitude',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']