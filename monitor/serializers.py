from rest_framework import serializers
from .models import Keyword, ContentItem, Flag

class KeywordSerializer(serializers.ModelSerializer):
    class Meta:
        model = Keyword
        fields = '__all__'

class FlagSerializer(serializers.ModelSerializer):
    keyword_name = serializers.CharField(source='keyword.name', read_only=True)
    content_title = serializers.CharField(source='content_item.title', read_only=True)
    content_source = serializers.CharField(source='content_item.source', read_only=True)

    class Meta:
        model = Flag
        fields = '__all__'
        read_only_fields = ['keyword', 'content_item', 'score']