"""Restore a SHA-256 pinned release from operator-owned, RLS-protected storage."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

MAX_BYTES = 8 * 1024 * 1024


def restore(pool, destination: Path, digest: str, model: str, segmentation: str) -> Path:
    if not pool or not model or not segmentation:
        raise ValueError("Frozen archive needs a database and both version pins.")
    destination.mkdir(parents=True, exist_ok=True)
    with pool.connection() as connection:
        rows = connection.execute("""
            select payload from retainiq_artifacts.bundle_chunks
            where archive_sha256=%s order by part limit 257
        """, (digest,)).fetchall()
    data = b"".join(bytes(row["payload"]) for row in rows)
    if len(data) > MAX_BYTES or sha256(data).hexdigest() != digest:
        raise ValueError("Frozen archive integrity check failed.")
    registries = {("retainiq-ml", model), ("retainiq-segmentation", segmentation)}
    with ZipFile(BytesIO(data)) as archive:
        files = [item for item in archive.infolist() if not item.is_dir()]
        if sum(item.file_size for item in files) > MAX_BYTES:
            raise ValueError("Frozen archive exceeds the unpacked size limit.")
        for item in files:
            path = Path(item.filename)
            if tuple(path.parts[:2]) not in registries or ".." in path.parts or len(path.parts) < 3:
                raise ValueError("Unexpected frozen archive member.")
            target = destination / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as output:
                output.write(archive.read(item))
    return destination
