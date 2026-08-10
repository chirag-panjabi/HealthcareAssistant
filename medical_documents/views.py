from rest_framework import generics, permissions

from .models import MedicalDocument
from .serializers import MedicalDocumentSerializer


class MedicalDocumentUploadView(generics.CreateAPIView):

    queryset = MedicalDocument.objects.all()

    serializer_class = MedicalDocumentSerializer

    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):

        uploaded_file = self.request.FILES["file"]

        serializer.save(
            user=self.request.user,
            document_name=uploaded_file.name,
            document_type=uploaded_file.content_type,
        )


class MedicalDocumentListView(generics.ListAPIView):
    serializer_class = MedicalDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MedicalDocument.objects.filter(user=self.request.user)


class MedicalDocumentDetailView(generics.RetrieveAPIView):
    serializer_class = MedicalDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MedicalDocument.objects.filter(user=self.request.user)


class MedicalDocumentDeleteView(generics.DestroyAPIView):
    serializer_class = MedicalDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MedicalDocument.objects.filter(user=self.request.user)
