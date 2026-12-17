# SOAP Service to manage legacy documents via Nextcloud and REST
import base64
from spyne import Application, rpc, ServiceBase, String, Iterable, Unicode
from spyne.protocol.soap import Soap11
from spyne.server.django import DjangoApplication
import requests
from requests.auth import HTTPBasicAuth
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
import xml.etree.ElementTree as ET

REST_API_URL = "http://127.0.0.1:8000/handle_soap_document/"
REST_API_USERNAME = settings.REST_API_USERNAME
REST_API_PASSWORD = settings.REST_API_PASSWORD

NEXTCLOUD_URL = settings.NEXTCLOUD_URL
NEXTCLOUD_USERNAME = settings.NEXTCLOUD_USERNAME
NEXTCLOUD_PASSWORD = settings.NEXTCLOUD_PASSWORD

class LegacyDocumentService(ServiceBase):
    """SOAP Service to manage legacy documents via Nextcloud and REST."""

    # 1. **Fetch Document List**
    @rpc(_returns=Iterable(String))
    def get_document_list(ctx):
        """Fetch the list of documents from Nextcloud."""
        response = requests.request(
            "PROPFIND",
            f"{NEXTCLOUD_URL}/{NEXTCLOUD_USERNAME}/legacy_documents/",
            auth=HTTPBasicAuth(NEXTCLOUD_USERNAME, NEXTCLOUD_PASSWORD)
        )
        if response.status_code == 207:  # Multi-status success
            documents = []
            # Parse the XML response to handle namespaces
            root = ET.fromstring(response.text)
            
            # Iterate over all href elements with namespace handling
            for href in root.findall('.//{DAV:}href'):
                document_path = href.text
                if document_path.endswith("/"):  # Skip directories
                    continue
                document_name = document_path.split("/")[-1]
                documents.append(document_name)
            return documents
        else:
            raise Exception(f"Failed to fetch document list: {response.status_code}, {response.text}")

     # 2. **Fetch PDF Content**
    @rpc(String, _returns=Unicode)
    def get_pdf_content(ctx, document_name):
        """Fetch the content of a PDF document."""
        file_url = f"{NEXTCLOUD_URL}/{NEXTCLOUD_USERNAME}/legacy_documents/{document_name}"
        response = requests.get(file_url, auth=HTTPBasicAuth(NEXTCLOUD_USERNAME, NEXTCLOUD_PASSWORD))
        if response.status_code == 200:
            return base64.b64encode(response.content).decode('utf-8')  # Return PDF content as Base64
        else:
            raise Exception(f"Failed to fetch document: {response.status_code}, {response.text}")

    # 3. **Upload PDF Document**
    @rpc(String, Unicode, _returns=String)
    def create_pdf_document(ctx, document_name, content):
        """Upload a new PDF document to Nextcloud."""
        if not document_name.endswith(".pdf"):
            raise Exception("Document must have a '.pdf' extension.")

        file_url = f"{NEXTCLOUD_URL}/{NEXTCLOUD_USERNAME}/legacy_documents/{document_name}"

        try:
            # Decode the Base64 content
            file_content = base64.b64decode(content)

        except Exception as e:
            raise Exception(f"Failed to decode content: {str(e)}")

        # Upload the decoded content to Nextcloud
        headers = {"Content-Type": "application/octet-stream"}  # Ensure binary upload
        response = requests.put(
            file_url,
            data=file_content,
            auth=HTTPBasicAuth(NEXTCLOUD_USERNAME, NEXTCLOUD_PASSWORD),
            headers=headers
        )

        if response.status_code in [201, 204]:
            return f"PDF document '{document_name}' successfully uploaded."
        else:
            pass
            raise Exception(f"Failed to upload document: {response.status_code}, {response.text}")

    # 4. **Update PDF Document**
    @rpc(String, Unicode, _returns=String)
    def update_pdf_document(ctx, document_name, content):
        """Update the content of an existing PDF document."""
        return LegacyDocumentService.create_pdf_document(ctx, document_name, content)

    # 5. **Delete PDF Document**
    @rpc(String, _returns=String)
    def delete_pdf_document(ctx, document_name):
        """Delete a PDF document from Nextcloud."""
        file_url = f"{NEXTCLOUD_URL}/{NEXTCLOUD_USERNAME}/legacy_documents/{document_name}"
        response = requests.delete(file_url, auth=HTTPBasicAuth(NEXTCLOUD_USERNAME, NEXTCLOUD_PASSWORD))
        if response.status_code == 204:  # No Content = Successfully Deleted
            return f"PDF document '{document_name}' successfully deleted."
        else:
            raise Exception(f"Failed to delete document: {response.status_code}, {response.text}")

    #SEND TO REST 
    @rpc(String, _returns=String)
    def send_document_to_rest(ctx, document_name):
        """Send document to REST API."""
        file_url = f"{NEXTCLOUD_URL}/{NEXTCLOUD_USERNAME}/legacy_documents/{document_name}"
        
        # Fetch the file content from Nextcloud
        response = requests.get(file_url, auth=HTTPBasicAuth(NEXTCLOUD_USERNAME, NEXTCLOUD_PASSWORD))
        if response.status_code == 200:
            file_content = base64.b64encode(response.content).decode('utf-8')  # Encode content as Base64

            # Prepare REST API request payload
            data = {
                "document_name": document_name,
                "content": file_content,  # Base64-encoded content
            }
            headers = {
                "Authorization": f"Basic {base64.b64encode(f'{REST_API_USERNAME}:{REST_API_PASSWORD}'.encode()).decode()}",
                "Content-Type": "application/json"
            }

            # Send the file content to the REST API
            rest_response = requests.post(REST_API_URL, json=data, headers=headers)
            if rest_response.status_code == 201:
                return f"Document '{document_name}' successfully sent to REST API."
            else:
                return f"Failed to send document to REST API: {rest_response.status_code}, {rest_response.text}"
        else:
            return f"Failed to fetch document from Nextcloud: {response.status_code}, {response.text}"

# Create the SOAP application
application = Application(
    [LegacyDocumentService],
    'spyne.examples.legacy_document',
    in_protocol=Soap11(validator='lxml'),
    out_protocol=Soap11()
)

# Create the Django application
legacy_document_service_app = csrf_exempt(DjangoApplication(application))
