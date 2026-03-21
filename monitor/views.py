from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, generics
from .models import Keyword, Flag
from .serializers import KeywordSerializer, FlagSerializer
from .services import run_scan
from .fetcher import fetch_and_store_content

class KeywordCreateView(APIView):
    def post(self, request):
        serializer = KeywordSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

class ScanView(APIView):
    def post(self, request):
        content_items = fetch_and_store_content()
        result = run_scan(content_items)
        return Response(result)

class FlagListView(generics.ListAPIView):
    queryset = Flag.objects.select_related('keyword', 'content_item').all()
    serializer_class = FlagSerializer

class FlagUpdateView(generics.UpdateAPIView):
    queryset = Flag.objects.all()
    serializer_class = FlagSerializer
    http_method_names = ['patch']

    def perform_update(self, serializer):
        flag = self.get_object()
        new_status = self.request.data.get('status')
        # Snapshot the content's last_updated when marking irrelevant
        if new_status == 'irrelevant':
            serializer.save(content_snapshot_time=flag.content_item.last_updated)
        else:
            serializer.save()