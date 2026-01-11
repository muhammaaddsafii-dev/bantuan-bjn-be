from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.db import transaction
from django.db.models import Count, Sum, Avg, Q, Case, When, IntegerField, DecimalField
from django.db.models.functions import TruncMonth, TruncYear
import boto3
from django.conf import settings
from decimal import Decimal
from .models import Kecamatan, JenisBantuan, PenerimaBantuan, Photo
from .serializers import (
    KecamatanSerializer, JenisBantuanSerializer,
    PenerimaBantuanSerializer, PenerimaBantuanCreateUpdateSerializer,
    PhotoSerializer
)


class KecamatanViewSet(viewsets.ModelViewSet):
    queryset = Kecamatan.objects.all().order_by('nama')
    serializer_class = KecamatanSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(nama__icontains=search)
        return queryset


class JenisBantuanViewSet(viewsets.ModelViewSet):
    queryset = JenisBantuan.objects.all().order_by('nama')
    serializer_class = JenisBantuanSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(nama__icontains=search)
        return queryset


class PenerimaBantuanViewSet(viewsets.ModelViewSet):
    queryset = PenerimaBantuan.objects.all().select_related(
        'kecamatan', 'jenis_bantuan'
    ).prefetch_related('photos').order_by('-created_at')
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return PenerimaBantuanCreateUpdateSerializer
        return PenerimaBantuanSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by kecamatan
        kecamatan_id = self.request.query_params.get('kecamatan', None)
        if kecamatan_id:
            queryset = queryset.filter(kecamatan_id=kecamatan_id)
        
        # Filter by jenis bantuan
        jenis_bantuan_id = self.request.query_params.get('jenis_bantuan', None)
        if jenis_bantuan_id:
            queryset = queryset.filter(jenis_bantuan_id=jenis_bantuan_id)
        
        # Search by nama kepala keluarga
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(nama_kepala_keluarga__icontains=search)
        
        # Filter by desa
        desa = self.request.query_params.get('desa', None)
        if desa:
            queryset = queryset.filter(nama_desa__icontains=desa)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get comprehensive statistics of penerima bantuan"""
        queryset = self.get_queryset()
        
        # Basic counts
        total_penerima = queryset.count()
        total_anggota_keluarga = queryset.aggregate(
            total=Sum('jumlah_anggota_keluarga')
        )['total'] or 0
        
        # Income statistics
        avg_pendapatan = queryset.aggregate(
            avg=Avg('pendapatan_per_bulan')
        )['avg'] or Decimal('0')
        
        total_pendapatan = queryset.aggregate(
            total=Sum('pendapatan_per_bulan')
        )['total'] or Decimal('0')
        
        # Economic status classification
        sangat_miskin = queryset.filter(pendapatan_per_bulan__lt=1000000).count()
        miskin = queryset.filter(
            pendapatan_per_bulan__gte=1000000,
            pendapatan_per_bulan__lt=2000000
        ).count()
        rentan_miskin = queryset.filter(pendapatan_per_bulan__gte=2000000).count()
        
        # Location data
        total_with_location = queryset.filter(
            latitude__isnull=False,
            longitude__isnull=False
        ).count()
        
        unique_kecamatan = queryset.values('kecamatan').distinct().count()
        unique_desa = queryset.values('nama_desa').distinct().count()
        
        # Distribution by kecamatan
        by_kecamatan = queryset.values(
            'kecamatan__nama'
        ).annotate(
            total=Count('id'),
            sangat_miskin=Count('id', filter=Q(pendapatan_per_bulan__lt=1000000)),
            miskin=Count('id', filter=Q(
                pendapatan_per_bulan__gte=1000000,
                pendapatan_per_bulan__lt=2000000
            )),
            rentan_miskin=Count('id', filter=Q(pendapatan_per_bulan__gte=2000000))
        ).order_by('-total')[:10]  # Top 10 kecamatan
        
        # Distribution by jenis bantuan
        by_jenis_bantuan = queryset.values(
            'jenis_bantuan__nama'
        ).annotate(
            total=Count('id'),
            percentage=Count('id') * 100.0 / total_penerima if total_penerima > 0 else 0
        ).order_by('-total')
        
        # Monthly trend (last 12 months)
        from datetime import datetime, timedelta
        from django.utils import timezone
        
        twelve_months_ago = timezone.now() - timedelta(days=365)
        monthly_trend = queryset.filter(
            created_at__gte=twelve_months_ago
        ).annotate(
            month=TruncMonth('created_at')
        ).values('month').annotate(
            total=Count('id'),
            sangat_miskin=Count('id', filter=Q(pendapatan_per_bulan__lt=1000000)),
            miskin=Count('id', filter=Q(
                pendapatan_per_bulan__gte=1000000,
                pendapatan_per_bulan__lt=2000000
            )),
            rentan_miskin=Count('id', filter=Q(pendapatan_per_bulan__gte=2000000))
        ).order_by('month')
        
        # Yearly trend
        yearly_trend = queryset.annotate(
            year=TruncYear('created_at')
        ).values('year').annotate(
            total=Count('id'),
            total_anggota=Sum('jumlah_anggota_keluarga'),
            rata_rata_pendapatan=Avg('pendapatan_per_bulan')
        ).order_by('year')
        
        # Top 5 desa with most recipients
        top_desa = queryset.values('nama_desa', 'kecamatan__nama').annotate(
            total=Count('id')
        ).order_by('-total')[:5]
        
        return Response({
            # Overview
            'total_penerima': total_penerima,
            'total_anggota_keluarga': int(total_anggota_keluarga),
            'rata_rata_pendapatan': float(avg_pendapatan),
            'total_pendapatan': float(total_pendapatan),
            
            # Economic status
            'status_ekonomi': {
                'sangat_miskin': {
                    'total': sangat_miskin,
                    'percentage': round(sangat_miskin / total_penerima * 100, 2) if total_penerima > 0 else 0
                },
                'miskin': {
                    'total': miskin,
                    'percentage': round(miskin / total_penerima * 100, 2) if total_penerima > 0 else 0
                },
                'rentan_miskin': {
                    'total': rentan_miskin,
                    'percentage': round(rentan_miskin / total_penerima * 100, 2) if total_penerima > 0 else 0
                }
            },
            
            # Location
            'lokasi': {
                'total_dengan_koordinat': total_with_location,
                'total_kecamatan': unique_kecamatan,
                'total_desa': unique_desa
            },
            
            # Distributions
            'distribusi_kecamatan': [
                {
                    'nama': item['kecamatan__nama'],
                    'total': item['total'],
                    'sangat_miskin': item['sangat_miskin'],
                    'miskin': item['miskin'],
                    'rentan_miskin': item['rentan_miskin']
                }
                for item in by_kecamatan
            ],
            
            'distribusi_jenis_bantuan': [
                {
                    'nama': item['jenis_bantuan__nama'],
                    'total': item['total'],
                    'percentage': round(item['percentage'], 2)
                }
                for item in by_jenis_bantuan
            ],
            
            'distribusi_desa_teratas': [
                {
                    'nama_desa': item['nama_desa'],
                    'kecamatan': item['kecamatan__nama'],
                    'total': item['total']
                }
                for item in top_desa
            ],
            
            # Trends
            'trend_bulanan': [
                {
                    'bulan': item['month'].strftime('%Y-%m') if item['month'] else None,
                    'total': item['total'],
                    'sangat_miskin': item['sangat_miskin'],
                    'miskin': item['miskin'],
                    'rentan_miskin': item['rentan_miskin']
                }
                for item in monthly_trend
            ],
            
            'trend_tahunan': [
                {
                    'tahun': item['year'].year if item['year'] else None,
                    'total': item['total'],
                    'total_anggota': item['total_anggota'],
                    'rata_rata_pendapatan': float(item['rata_rata_pendapatan']) if item['rata_rata_pendapatan'] else 0
                }
                for item in yearly_trend
            ]
        })


class PhotoViewSet(viewsets.ModelViewSet):
    queryset = Photo.objects.all().order_by('-created_at')
    serializer_class = PhotoSerializer
    parser_classes = (MultiPartParser, FormParser)
    
    def get_queryset(self):
        queryset = super().get_queryset()
        penerima_id = self.request.query_params.get('penerima_bantuan', None)
        if penerima_id:
            queryset = queryset.filter(penerima_bantuan_id=penerima_id)
        return queryset
    
    @action(detail=False, methods=['post'])
    def upload(self, request):
        """Upload photo to S3 and save record"""
        file = request.FILES.get('file')
        penerima_bantuan_id = request.data.get('penerima_bantuan')
        
        if not file or not penerima_bantuan_id:
            return Response(
                {'error': 'File and penerima_bantuan are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Check if penerima bantuan exists
            penerima = PenerimaBantuan.objects.get(id=penerima_bantuan_id)
            
            # Upload to S3
            s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_S3_REGION_NAME
            )
            
            # Generate unique filename
            import uuid
            from pathlib import Path
            file_extension = Path(file.name).suffix
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            s3_key = f"bantuan-bojonegoro/{unique_filename}"
            
            # Upload file
            s3_client.upload_fileobj(
                file,
                settings.AWS_STORAGE_BUCKET_NAME,
                s3_key,
                ExtraArgs={'ACL': 'public-read'}
            )
            
            # Generate URL
            file_url = f"https://{settings.AWS_S3_CUSTOM_DOMAIN}/{s3_key}"
            
            # Save to database
            photo = Photo.objects.create(
                penerima_bantuan=penerima,
                file_path=file_url
            )
            
            serializer = self.get_serializer(photo)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except PenerimaBantuan.DoesNotExist:
            return Response(
                {'error': 'Penerima bantuan not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def destroy(self, request, *args, **kwargs):
        """Delete photo from S3 and database"""
        instance = self.get_object()
        
        try:
            # Delete from S3
            s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_S3_REGION_NAME
            )
            
            # Extract S3 key from URL
            from urllib.parse import urlparse
            parsed_url = urlparse(instance.file_path)
            s3_key = parsed_url.path.lstrip('/')
            
            s3_client.delete_object(
                Bucket=settings.AWS_STORAGE_BUCKET_NAME,
                Key=s3_key
            )
            
        except Exception as e:
            print(f"Error deleting from S3: {e}")
        
        # Delete from database
        instance.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)