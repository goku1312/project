import csv
import io
from django.http import JsonResponse
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework import status
from .models import User
from .serializers import UserSerializer

@api_view(['GET'])
def get_users(request):
    users = User.objects.all().order_by('-created_at')
    serializer = UserSerializer(users, many=True)
    return Response({
        'count': users.count(),
        'users': serializer.data
    })

@api_view(['POST'])
@parser_classes([MultiPartParser])
def upload_csv(request):
    if 'file' not in request.FILES:
        return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)
    
    file = request.FILES['file']
    
    if not file.name.endswith('.csv'):
        return Response({'error': 'Only CSV files allowed'}, status=status.HTTP_400_BAD_REQUEST)
    
    successful = 0
    rejected = 0
    errors = []
    
    try:
        csv_data = file.read().decode('utf-8')
        reader = csv.DictReader(io.StringIO(csv_data))
        
        for row_num, row in enumerate(reader, start=2):
            try:
                try:
                    row['age'] = int(row['age'])
                except:
                    errors.append({
                        'row': row_num,
                        'field': 'age',
                        'error': 'Invalid age format'
                    })
                    rejected += 1
                    continue
                
                serializer = UserSerializer(data=row)
                if serializer.is_valid():
                    if User.objects.filter(email=row['email']).exists():
                        errors.append({
                            'row': row_num,
                            'field': 'email',
                            'error': 'Email already exists'
                        })
                        rejected += 1
                    else:
                        serializer.save()
                        successful += 1
                else:
                    for field, field_errors in serializer.errors.items():
                        for error in field_errors:
                            errors.append({
                                'row': row_num,
                                'field': field,
                                'error': str(error)
                            })
                    rejected += 1
                    
            except Exception as e:
                errors.append({
                    'row': row_num,
                    'field': 'general',
                    'error': str(e)
                })
                rejected += 1
        
        return Response({
            'successful_records': successful,
            'rejected_records': rejected,
            'validation_errors': errors
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
