import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

CAPABILITY_IMAGE_METADATA = "image.metadata"
CAPABILITY_OBJECT_LIST = "storage.object.list"


class InfraiError(Exception):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(str(detail))
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = None if body is None else json.dumps(body).encode()
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(4):
            request = Request(self.base_url + path, data=payload, headers=headers, method=method)
            try:
                with urlopen(request, timeout=30) as response:
                    status, raw = response.status, response.read()
            except HTTPError as exc:
                status, raw = exc.code, exc.read()
            except URLError as exc:
                if attempt == 3:
                    raise InfraiError("transport", str(exc), 0)
                time.sleep(2 ** attempt)
                continue
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if status == 429 and attempt < 3:
                    delay = int(getattr(response, "headers", {}).get("Retry-After", 2 ** attempt)) if 'response' in locals() else 2 ** attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "request_failed"), error, status)
            return envelope
        raise InfraiError("request_failed", {}, 429)

    def list_objects(self, bucket: str) -> List[Dict[str, Any]]:
        return self._request("GET", f"/v1/storage/object/list/{bucket}").get("data", {}).get("items", [])

    def metadata(self, image: str) -> Dict[str, Any]:
        return self._request("POST", "/v1/image/metadata", {"image": image}).get("data", {})


@dataclass(frozen=True)
class MaintenanceRequest:
    object_key: str
    width: int
    height: int
    format: str
    reason: str


@dataclass(frozen=True)
class TenantDocument:
    object_key: str
    format: str
    dimensions: str


@dataclass(frozen=True)
class InspectionReminder:
    object_key: str
    reason: str


@dataclass(frozen=True)
class LibraryIndex:
    maintenance: List[MaintenanceRequest]
    tenant_documents: List[TenantDocument]
    inspections: List[InspectionReminder]


def index_library(client: InfraiClient, bucket: str, image_loader: Callable[[str], str]) -> LibraryIndex:
    maintenance, documents, inspections = [], [], []
    for item in client.list_objects(bucket):
        key = item.get("key") or item.get("name")
        if not key:
            continue
        metadata = client.metadata(image_loader(key))
        width, height = int(metadata.get("width", 0)), int(metadata.get("height", 0))
        fmt = str(metadata.get("format", "unknown"))
        if width < 800 or height < 600:
            maintenance.append(MaintenanceRequest(key, width, height, fmt, "image dimensions need review"))
        elif fmt.lower() in {"pdf", "doc", "docx"}:
            documents.append(TenantDocument(key, fmt, f"{width}x{height}"))
        else:
            inspections.append(InspectionReminder(key, "schedule next visual inspection"))
    return LibraryIndex(maintenance, documents, inspections)


def load_image(key: str) -> str:
    return key


def main() -> None:
    api_key = os.environ["INFRAI_API_KEY"]
    bucket = os.environ.get("INFRAI_BUCKET", "property-media")
    client = InfraiClient(api_key, os.environ.get("INFRAI_BASE_URL", "https://api.infrai.cc"))
    result = index_library(client, bucket, load_image)
    print(json.dumps({"maintenance": [r.__dict__ for r in result.maintenance], "tenant_documents": [r.__dict__ for r in result.tenant_documents], "inspections": [r.__dict__ for r in result.inspections]}, indent=2))


if __name__ == "__main__":
    main()
