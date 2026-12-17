from django.core.management.base import BaseCommand
from django.contrib.auth.models import Permission, Group, User
from django.contrib.contenttypes.models import ContentType
from documents.models import Document, Workflow

class Command(BaseCommand):
    help = 'Create the application groups and assign permissions'

    def handle(self, *args, **kwargs):
        # Créer les groupes s'ils n'existent pas
        admin_group, _ = Group.objects.get_or_create(name='Administrator')
        manager_group, _ = Group.objects.get_or_create(name='Manager')
        employee_group, _ = Group.objects.get_or_create(name='Employee')

        # Set up content types
        document_ct = ContentType.objects.get_for_model(Document)
        workflow_ct = ContentType.objects.get_for_model(Workflow)
        
        # Fetch permissions
        admin_permissions = Permission.objects.filter(content_type__in=[document_ct, workflow_ct])

        # Manager permissions: Can manage workflows, but also change documents
        manager_permissions = Permission.objects.filter(
            content_type=document_ct,
            codename='change_document'
        ) | Permission.objects.filter(content_type=workflow_ct)  # Add workflow-related permissions

        # Employee permissions: Limited to uploading, viewing, changing, and deleting their own documents
        employee_permissions = Permission.objects.filter(
            content_type=document_ct,
            codename__in=['add_document', 'view_document', 'change_document', 'delete_document']
        )

        # Set permissions for each group
        admin_group.permissions.set(admin_permissions)
        manager_group.permissions.set(manager_permissions)
        employee_group.permissions.set(employee_permissions)
