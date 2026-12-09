import argparse
import logging
import tarfile
import zlib
from collections.abc import Sequence
from pathlib import Path

EXTENSIONS = (".tar", ".tar.gz")
logger = logging.getLogger(__name__)


def extract_files(
    folder_path: str | Path,
    extensions: Sequence[str] = EXTENSIONS,
) -> tuple[int, int]:
    """Extrae cada TAR en su carpeta y devuelve (extraídos, fallidos)."""
    folder = Path(folder_path).expanduser()
    if not folder.is_dir():
        raise NotADirectoryError(f"La ruta no es una carpeta: {folder}")

    # Armamos la lista antes de extraer para procesar solo los TAR iniciales.
    suffixes = tuple(ext.lower() for ext in extensions)
    archives = sorted(
        path
        for path in folder.rglob("*")
        if path.name.lower().endswith(suffixes)
        and not path.is_symlink()
        and path.is_file()
    )

    extracted = 0
    failed = 0

    for path in archives:
        try:
            with tarfile.open(path, mode="r:*", errorlevel=2) as archive:
                archive.extractall(path=path.parent, filter="data")
        except (tarfile.TarError, OSError, EOFError, zlib.error) as exc:
            failed += 1
            logger.error("Error al extraer %s: %s", path, exc)
        else:
            extracted += 1
            logger.info("Extraído: %s", path)

    return extracted, failed


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extrae archivos TAR en sus carpetas."
    )
    parser.add_argument(
        "carpeta", type=Path, help="Carpeta donde iniciar la búsqueda"
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        extracted, failed = extract_files(args.carpeta)
    except OSError as exc:
        parser.error(str(exc))

    logger.info("Extraídos: %d | Fallidos: %d", extracted, failed)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
