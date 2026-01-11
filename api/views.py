from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.db import transaction
import boto3
from django.conf import settings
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
        """Get statistics of penerima bantuan"""
        from django.db.models import Count, Sum, Avg
        
        total_penerima = self.get_queryset().count()
        total_anggota_keluarga = self.get_queryset().aggregate(
            total=Sum('jumlah_anggota_keluarga')
        )['total'] or 0
        
        avg_pendapatan = self.get_queryset().aggregate(
            avg=Avg('pendapatan_per_bulan')
        )['avg'] or 0
        
        by_kecamatan = self.get_queryset().values(
            'kecamatan__nama'
        ).annotate(
            total=Count('id')
        ).order_by('-total')
        
        by_jenis_bantuan = self.get_queryset().values(
            'jenis_bantuan__nama'
        ).annotate(
            total=Count('id')
        ).order_by('-total')
        
        return Response({
            'total_penerima': total_penerima,
            'total_anggota_keluarga': total_anggota_keluarga,
            'rata_rata_pendapatan': float(avg_pendapatan),
            'per_kecamatan': list(by_kecamatan),
            'per_jenis_bantuan': list(by_jenis_bantuan),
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