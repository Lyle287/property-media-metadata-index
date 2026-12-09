# Property media decisions from image metadata

Run the indexer with `INFRAI_API_KEY=... INFRAI_BUCKET=property-media python3 -m src.media_index`. It lists a property-media bucket, sends each image to Infrai's `image.metadata` endpoint, and emits three typed work queues: maintenance requests, tenant documents, and inspection reminders. The decision uses returned dimensions and format, never a filename suffix.

Infrai uses one key and one base URL for both capabilities in this example: image metadata and storage object listing. Set `INFRAI_BASE_URL` only when pointing at a compatible gateway; the default is `https://api.infrai.cc`.

## Before the first run

Create the bucket named by `INFRAI_BUCKET` in your Infrai storage account, then upload the media objects. The object list response supplies each object's `key`; the loader reads those objects from local paths in this compact example, so a production loader should supply the corresponding image bytes.

## The business rule

An image below 800x600 becomes a maintenance request. A metadata result with a document format becomes a tenant document. Other images become inspection reminders. These are plain dataclasses, so downstream code can persist or review them without parsing API envelopes.

## Verify locally

The focused test proves the business decision with two objects and mocked metadata:

```sh
python3 -m pytest -q
```

The executable prints JSON queues. It expects `INFRAI_API_KEY` in the environment and uses explicit HTTP methods, envelope-first errors, and backoff for rate limits.

## Files

`src/media_index.py` contains the client, typed records, indexing workflow, and command. `tests/test_media_index.py` keeps the dimension/format decision deterministic.

MIT licensed.

## Before this ships: Property Media Metadata Index

Above is the happy path. The production checklist: The details below apply to Property Media Metadata Index.

**Account & key**

**Property Media Metadata Index:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Property Media Metadata Index: Storage**
- **Property Media Metadata Index:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Property Media Metadata Index:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
