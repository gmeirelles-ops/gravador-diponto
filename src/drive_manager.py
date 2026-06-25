"""
Google Drive / local folder sync for product firmware packages.

Each product folder must contain:
  - Onde Gravar.txt  (addresses + .bin filenames, one per line)
  - All .bin files referenced in that manifest

Example Onde Gravar.txt:
  bootloader.bin 0x0
  partition-table.bin 0x8000
  ota_data_initial.bin 0x9000
  app.bin 0x10000

drive_folder_id: local path (G:\\...) or Google Drive API folder ID.
"""

from __future__ import annotations

import base64
import hashlib
import io
import shutil
from pathlib import Path
from typing import Callable, Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from flash_manifest import (
    MANIFEST_FILENAMES,
    find_audio_subfolder,
    find_manifest_path,
    get_audio_slot_filename,
)

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
SYNC_SUFFIXES = (".bin", ".txt")


class DriveManager:
    def __init__(
        self,
        credentials_path: Path,
        cache_dir: Path,
        on_status: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.credentials_path = credentials_path
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.on_status = on_status
        self._service = None

    def _notify(self, message: str) -> None:
        if self.on_status:
            self.on_status(message)

    @staticmethod
    def is_local_folder_ref(folder_ref: str) -> bool:
        if "\\" in folder_ref or "/" in folder_ref:
            return True
        return len(folder_ref) > 1 and folder_ref[1] == ":"

    def _product_cache_dir(self, product_id: str) -> Path:
        return self.cache_dir / product_id

    def _get_service(self):
        if self._service is None:
            if not self.credentials_path.is_file():
                raise FileNotFoundError(
                    f"credentials.json não encontrado em {self.credentials_path}. "
                    "Para pasta local (G:\\...), credentials.json não é necessário."
                )
            creds = service_account.Credentials.from_service_account_file(
                str(self.credentials_path), scopes=SCOPES
            )
            self._service = build("drive", "v3", credentials=creds, cache_discovery=False)
        return self._service

    @staticmethod
    def _md5_hex(path: Path) -> str:
        return hashlib.md5(path.read_bytes()).hexdigest()

    @staticmethod
    def _md5_base64_to_hex(md5_b64: str) -> str:
        return base64.b64decode(md5_b64).hexdigest()

    def _files_to_sync(self, source: Path) -> list[Path]:
        find_manifest_path(source)
        files = [p for p in source.iterdir() if p.is_file() and p.suffix.lower() in SYNC_SUFFIXES]
        manifest_names = {n.lower() for n in MANIFEST_FILENAMES}
        if not any(p.name.lower() in manifest_names for p in files):
            raise FileNotFoundError(
                f"'Onde Gravar.txt' não encontrado em:\n  {source}"
            )
        return files

    def _needs_sync(self, source_files: list[Path], cache_dir: Path) -> bool:
        if not cache_dir.is_dir():
            return True
        for src in source_files:
            dest = cache_dir / src.name
            if not dest.is_file():
                return True
            if self._md5_hex(src) != self._md5_hex(dest):
                return True
        return False

    def _copy_to_cache(self, source_files: list[Path], cache_dir: Path) -> Path:
        cache_dir.mkdir(parents=True, exist_ok=True)
        for src in source_files:
            shutil.copy2(src, cache_dir / src.name)
        return cache_dir

    def _apply_selected_audio(
        self, source: Path, cache_dir: Path, audio_filename: str
    ) -> None:
        audio_dir = find_audio_subfolder(source)
        if not audio_dir:
            raise FileNotFoundError(
                f"Pasta de áudios não encontrada em:\n  {source}"
            )
        audio_src = audio_dir / audio_filename
        if not audio_src.is_file():
            raise FileNotFoundError(
                f"Áudio '{audio_filename}' não encontrado em:\n  {audio_dir}"
            )
        slot_name = get_audio_slot_filename(source)
        shutil.copy2(audio_src, cache_dir / slot_name)
        self._notify(f"Áudio selecionado: {audio_filename}")

    def _sync_local_folder(
        self,
        folder_ref: str,
        product_id: str,
        selected_audio: Optional[str] = None,
    ) -> Path:
        source = Path(folder_ref)
        if not source.is_dir():
            raise FileNotFoundError(f"Pasta local não encontrada:\n  {source}")

        source_files = self._files_to_sync(source)
        cache_dir = self._product_cache_dir(product_id)

        if self._needs_sync(source_files, cache_dir):
            self._notify("Sincronizando firmwares da pasta local...")
            self._copy_to_cache(source_files, cache_dir)
            self._notify("Arquivos prontos.")
        else:
            self._notify("Usando cache local...")

        if selected_audio:
            self._apply_selected_audio(source, cache_dir, selected_audio)

        find_manifest_path(cache_dir)
        return cache_dir

    def _list_remote_folder_files(self, folder_id: str) -> list[dict]:
        service = self._get_service()
        query = f"'{folder_id}' in parents and trashed=false"
        result = (
            service.files()
            .list(q=query, fields="files(id,name,size,md5Checksum)", pageSize=100)
            .execute()
        )
        files = result.get("files", [])
        return [
            f
            for f in files
            if any(f["name"].lower().endswith(suffix) for suffix in SYNC_SUFFIXES)
            or f["name"].lower() in {n.lower() for n in MANIFEST_FILENAMES}
        ]

    def _download_file(self, file_id: str, dest: Path) -> None:
        service = self._get_service()
        dest.parent.mkdir(parents=True, exist_ok=True)
        request = service.files().get_media(fileId=file_id)
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        dest.write_bytes(buffer.getvalue())

    def _remote_file_stale(self, dest: Path, remote_meta: dict) -> bool:
        if not dest.is_file():
            return True
        if dest.stat().st_size != int(remote_meta.get("size", 0)):
            return True
        remote_md5 = remote_meta.get("md5Checksum")
        if remote_md5:
            return self._md5_hex(dest) != self._md5_base64_to_hex(remote_md5)
        return False

    def _sync_remote_folder(self, folder_id: str, product_id: str) -> Path:
        cache_dir = self._product_cache_dir(product_id)
        remote_files = self._list_remote_folder_files(folder_id)
        if not remote_files:
            raise FileNotFoundError(
                f"Nenhum .bin ou Onde Gravar.txt na pasta Drive {folder_id}"
            )

        stale = False
        for meta in remote_files:
            dest = cache_dir / meta["name"]
            if self._remote_file_stale(dest, meta):
                stale = True
                break

        if stale or not cache_dir.is_dir():
            self._notify("Baixando pacote de firmware...")
            cache_dir.mkdir(parents=True, exist_ok=True)
            for meta in remote_files:
                self._download_file(meta["id"], cache_dir / meta["name"])
            self._notify("Download concluído.")
        else:
            self._notify("Usando cache local...")

        find_manifest_path(cache_dir)
        return cache_dir

    def prepare_product_folder(
        self,
        folder_ref: str,
        product_id: str,
        selected_audio: Optional[str] = None,
    ) -> Path:
        """Sync product folder (bins + Onde Gravar.txt) to cache and return cache path."""
        if self.is_local_folder_ref(folder_ref):
            return self._sync_local_folder(folder_ref, product_id, selected_audio)

        try:
            return self._sync_remote_folder(folder_ref, product_id)
        except Exception as exc:
            cache_dir = self._product_cache_dir(product_id)
            try:
                find_manifest_path(cache_dir)
                self._notify("Sem internet — usando cache local.")
                return cache_dir
            except FileNotFoundError:
                pass
            raise RuntimeError(
                f"Falha ao obter firmware e cache indisponível: {exc}"
            ) from exc
