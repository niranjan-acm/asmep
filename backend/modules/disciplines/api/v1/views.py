from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.disciplines.registry import all_disciplines


class DisciplineSerializer(serializers.Serializer):
    key = serializers.CharField()
    label = serializers.CharField()
    review_checklist = serializers.ListField(child=serializers.CharField())


class DisciplineListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=DisciplineSerializer(many=True))
    def get(self, request):
        return Response(
            [{"key": d.key, "label": d.label, "review_checklist": d.review_checklist} for d in all_disciplines()]
        )
