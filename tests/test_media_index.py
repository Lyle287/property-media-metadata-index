import unittest
from src.media_index import InfraiClient, index_library


class FakeClient(InfraiClient):
    def __init__(self):
        pass

    def list_objects(self, bucket):
        return [{"key": "unit-7/front.jpg"}, {"key": "lease.pdf"}]

    def metadata(self, image):
        return {"width": 640, "height": 480, "format": "jpeg"} if image == "front" else {"width": 1200, "height": 900, "format": "pdf"}


class IndexDecisionTest(unittest.TestCase):
    def test_dimensions_drive_maintenance_and_documents_use_metadata(self):
        result = index_library(FakeClient(), "media", lambda key: "front" if key.endswith("jpg") else "lease")
        self.assertEqual(result.maintenance[0].object_key, "unit-7/front.jpg")
        self.assertEqual(result.tenant_documents[0].format, "pdf")
        self.assertEqual(result.inspections, [])


if __name__ == "__main__":
    unittest.main()
