#!/usr/bin/env python3
"""Encrypted-backup companion for Supabase Auth inventory and Storage objects.

This exports Auth user records as a recovery inventory (not credential/session
restoration) and copies Storage bucket definitions plus object bytes. The caller
must encrypt the resulting directory before publishing or uploading it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


PER_PAGE = 1000
OBJECT_PAGE = 100
EXCLUDED_BUCKETS = {"orbit-backups"}
BUCKET_FIELDS = ("id", "name", "public", "file_size_limit", "allowed_mime_types")


class ApiError(RuntimeError):
    pass


def api_request(base_url: str, key: str, method: str, path: str,
                body: bytes | None = None, content_type: str = "application/json",
                extra_headers: dict[str, str] | None = None) -> bytes:
    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    if body is not None:
        headers["Content-Type"] = content_type
    if extra_headers:
        headers.update(extra_headers)
    req = Request(base_url.rstrip("/") + path, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=120) as response:
            return response.read()
    except HTTPError as exc:
        detail = exc.read(2048).decode("utf-8", "replace")
        raise ApiError(f"{method} {path}: HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise ApiError(f"{method} {path}: {exc}") from exc


def json_request(base_url: str, key: str, method: str, path: str,
                 payload: dict | None = None) -> object:
    body = None if payload is None else json.dumps(payload, separators=(",", ":")).encode()
    raw = api_request(base_url, key, method, path, body)
    return json.loads(raw) if raw else None


def safe_object_path(root: Path, bucket: str, object_name: str) -> Path:
    rel = PurePosixPath(bucket) / PurePosixPath(object_name)
    if rel.is_absolute() or any(part in ("", ".", "..") for part in rel.parts):
        raise ApiError(f"Storage path inseguro: {bucket}/{object_name}")
    target = root.joinpath(*rel.parts)
    target.parent.mkdir(parents=True, exist_ok=True)
    resolved_root = root.resolve()
    if resolved_root not in target.resolve().parents:
        raise ApiError(f"Storage path fora do diretório de backup: {bucket}/{object_name}")
    return target


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def export_auth(base_url: str, key: str, output: Path) -> int:
    users: list[dict] = []
    page = 1
    while True:
        query = urlencode({"page": page, "per_page": PER_PAGE})
        result = json_request(base_url, key, "GET", f"/auth/v1/admin/users?{query}")
        if not isinstance(result, dict) or not isinstance(result.get("users"), list):
            raise ApiError("Resposta inesperada da listagem administrativa do Auth")
        batch = result["users"]
        users.extend(batch)
        if len(batch) < PER_PAGE:
            break
        page += 1
        if page > 100000:
            raise ApiError("Paginação do Auth excedeu o limite de segurança")
    output.mkdir(parents=True, exist_ok=True)
    (output / "users.json").write_text(
        json.dumps({"count": len(users), "users": users}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return len(users)


def list_bucket_objects(base_url: str, key: str, bucket: str,
                        prefix: str = "") -> list[tuple[str, dict]]:
    found: list[tuple[str, dict]] = []
    offset = 0
    while True:
        result = json_request(
            base_url, key, "POST",
            f"/storage/v1/object/list/{quote(bucket, safe='')}",
            {"prefix": prefix, "limit": OBJECT_PAGE, "offset": offset,
             "sortBy": {"column": "name", "order": "asc"}},
        )
        if not isinstance(result, list):
            raise ApiError(f"Listagem inesperada do bucket {bucket!r}")
        for item in result:
            name = item.get("name")
            if not isinstance(name, str) or not name or name in (".", ".."):
                raise ApiError(f"Nome de objeto inválido no bucket {bucket!r}")
            full_name = f"{prefix}/{name}" if prefix else name
            if item.get("id") is None:
                found.extend(list_bucket_objects(base_url, key, bucket, full_name))
            else:
                found.append((full_name, item))
        if len(result) < OBJECT_PAGE:
            break
        offset += len(result)
    return found


def export_storage(base_url: str, key: str, output: Path) -> tuple[int, int]:
    buckets = json_request(base_url, key, "GET", "/storage/v1/bucket")
    if not isinstance(buckets, list):
        raise ApiError("Resposta inesperada ao listar buckets do Storage")
    selected = []
    for bucket in buckets:
        if not isinstance(bucket, dict) or not bucket.get("id"):
            raise ApiError("Definição de bucket inválida")
        if bucket["id"] in EXCLUDED_BUCKETS:
            continue
        selected.append({field: bucket.get(field) for field in BUCKET_FIELDS})
    storage_root = output / "storage"
    object_root = storage_root / "objects"
    object_root.mkdir(parents=True, exist_ok=True)
    (storage_root / "buckets.json").write_text(
        json.dumps(selected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    manifest: list[dict] = []
    total_bytes = 0
    for bucket in selected:
        bucket_id = bucket["id"]
        objects = list_bucket_objects(base_url, key, bucket_id)
        for object_name, metadata in objects:
            encoded = quote(object_name, safe="/")
            raw = api_request(
                base_url, key, "GET",
                f"/storage/v1/object/authenticated/{quote(bucket_id, safe='')}/{encoded}",
            )
            target = safe_object_path(object_root, bucket_id, object_name)
            target.write_bytes(raw)
            digest = sha256_file(target)
            item_metadata = metadata.get("metadata") or {}
            manifest.append({
                "bucket": bucket_id,
                "path": object_name,
                "size": target.stat().st_size,
                "sha256": digest,
                "content_type": item_metadata.get("mimetype") or item_metadata.get("contentType") or "application/octet-stream",
                "cache_control": item_metadata.get("cacheControl"),
            })
            total_bytes += target.stat().st_size
    (storage_root / "manifest.json").write_text(
        json.dumps({"bucket_count": len(selected), "object_count": len(manifest),
                    "total_bytes": total_bytes, "objects": manifest},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return len(selected), len(manifest)


def restore_storage(base_url: str, key: str, input_dir: Path) -> tuple[int, int]:
    storage_root = input_dir / "storage"
    buckets = json.loads((storage_root / "buckets.json").read_text(encoding="utf-8"))
    manifest = json.loads((storage_root / "manifest.json").read_text(encoding="utf-8"))
    existing = json_request(base_url, key, "GET", "/storage/v1/bucket")
    if not isinstance(existing, list):
        raise ApiError("Não foi possível consultar buckets do destino local")
    existing_by_id = {item.get("id"): item for item in existing if isinstance(item, dict)}
    for bucket in buckets:
        bucket_id = bucket["id"]
        if bucket_id in existing_by_id:
            current = existing_by_id[bucket_id]
            for field in ("public", "file_size_limit", "allowed_mime_types"):
                if current.get(field) != bucket.get(field):
                    raise ApiError(f"Configuração divergente do bucket {bucket_id}: {field}")
        else:
            json_request(base_url, key, "POST", "/storage/v1/bucket", bucket)
    restored = 0
    for item in manifest["objects"]:
        bucket = item["bucket"]
        object_name = item["path"]
        source = safe_object_path(storage_root / "objects", bucket, object_name)
        if not source.is_file() or sha256_file(source) != item["sha256"]:
            raise ApiError(f"Arquivo local ausente ou com hash inválido: {bucket}/{object_name}")
        headers = {"x-upsert": "true"}
        content_type = item.get("content_type") or "application/octet-stream"
        if item.get("cache_control"):
            headers["cache-control"] = str(item["cache_control"])
        encoded = quote(object_name, safe="/")
        api_request(
            base_url, key, "POST",
            f"/storage/v1/object/{quote(bucket, safe='')}/{encoded}",
            source.read_bytes(), content_type,
            headers,
        )
        check = api_request(
            base_url, key, "GET",
            f"/storage/v1/object/authenticated/{quote(bucket, safe='')}/{encoded}",
        )
        if hashlib.sha256(check).hexdigest() != item["sha256"]:
            raise ApiError(f"Hash divergente após restaurar: {bucket}/{object_name}")
        restored += 1
    if restored != manifest["object_count"]:
        raise ApiError("Quantidade de objetos restaurados não confere com o manifesto")
    return len(buckets), restored


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("export", "restore"))
    parser.add_argument("--url", required=True, help="URL base do Supabase")
    parser.add_argument("--key-env", default="SUPABASE_SERVICE_ROLE_KEY")
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args()
    key = os.environ.get(args.key_env, "")
    if not key:
        raise SystemExit(f"Variável {args.key_env} não definida")
    if args.mode == "export":
        auth_count = export_auth(args.url, key, args.directory / "auth")
        bucket_count, object_count = export_storage(args.url, key, args.directory)
        print(f"AUTH_INVENTORY_USERS={auth_count}")
        print(f"STORAGE_BUCKETS={bucket_count}")
        print(f"STORAGE_OBJECTS={object_count}")
    else:
        bucket_count, object_count = restore_storage(args.url, key, args.directory)
        print(f"STORAGE_BUCKETS_RESTORED={bucket_count}")
        print(f"STORAGE_OBJECTS_RESTORED_AND_HASH_VERIFIED={object_count}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ApiError, OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"RECOVERY_RESOURCE_BACKUP_ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
