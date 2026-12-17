import io
import secrets
import tempfile
from unittest.mock import patch
from django.contrib.auth.models import User, Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from PyPDF2 import PdfWriter
from rest_framework.test import APITestCase
from .models import Document


@override_settings(USE_RL=False, NEXTCLOUD_ENABLED=False)
class DocumentTests(APITestCase):
    def setUp(self):
        call_command("setup_roles")
        self.secret = secrets.token_urlsafe(24)
        self.employee = User.objects.create_user("reader", password=self.secret)
        self.employee.groups.add(Group.objects.get(name="Employee"))

    def test_login(self):
        result = self.client.post("/users/api/login/", dict(username="reader", password=self.secret))
        self.assertEqual(result.json()["role"], "Employee")
        self.assertIn("access_token", result.json())

    def test_employee_scope(self):
        Document.objects.create(title="Other", status="Draft", type="Report")
        self.client.force_authenticate(self.employee)
        self.assertEqual(self.client.get("/documents/documents/").json(), [])
        self.assertEqual(self.client.get("/api/users/").status_code, 403)

    @patch("documents.views.classifier", return_value={"labels": ["Report"]})
    @patch("documents.views.summarizer", return_value=[{"summary_text": "Example"}])
    def test_upload(self, summary, classification):
        self.client.force_authenticate(self.employee)
        stream = io.BytesIO()
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        writer.write(stream)
        file = SimpleUploadedFile("example.pdf", stream.getvalue(), content_type="application/pdf")
        with tempfile.TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder):
            response = self.client.post("/documents/documents/", {
                "file_path": file, "title": "Example", "status": "Submitted"
            }, format="multipart")
            self.assertEqual(response.status_code, 201, response.data)
            self.assertEqual(Document.objects.get().uploaded_by, self.employee)
