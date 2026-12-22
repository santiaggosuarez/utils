"""Busca carpetas '1_real', divide su contenido y genera archivos .tar.gz."""

import errno
import logging
import os
import re
import select
import shutil
import sys
import tarfile
import time
import traceback
from typing import List, Optional


logging.basicConfig(level=logging.INFO)

RELATED_FILES_PATTERN = re.compile(r"(.+?-origin).*")


def compress_to_tar_gz(filename: str, path_folder: str) -> None:
    """Comprime una carpeta y conserva su nombre dentro del archivo generado."""
    logging.info("Compressing %s...", filename)

    if not filename.endswith(".tar.gz"):
        filename += ".tar.gz"

    output_path = os.path.join(os.path.dirname(path_folder), filename)
    no_space_message_shown = False

    while True:
        try:
            with tarfile.open(output_path, "w:gz") as archive:
                archive.add(
                    path_folder,
                    arcname=os.path.basename(path_folder),
                )

            logging.info("%s has been compressed!", filename)
            return

        except OSError as error:
            if error.errno != errno.ENOSPC:
                logging.error("OSError: %s", error)
                return

            if not no_space_message_shown:
                logging.error(
                    "No space left on device. Press 'Enter' to finish execution "
                    "or wait for available space in memory to retry:"
                )
                no_space_message_shown = True

            readable_streams, _, _ = select.select(
                [sys.stdin], [], [], 5
            )

            if readable_streams:
                logging.info("Execution finished manually.")
                return

        except Exception as error:
            logging.error(
                "Error compressing %s. Details: %s\n\n%s",
                filename,
                error,
                traceback.format_exc(),
            )
            return

        time.sleep(5)


def get_related_files(
    main_file: str,
    all_files_in_directory: List[str],
) -> List[str]:
    """Agrupa los nombres que comparten el prefijo terminado en '-origin'."""
    match = RELATED_FILES_PATTERN.match(main_file)

    if not match:
        return [main_file]

    prefix = match.group(1)

    return [
        name
        for name in all_files_in_directory
        if name.startswith(prefix)
    ]


def split_targz_folder(
    source_folder: str,
    targz_basename: str,
    max_size_gb: float,
    max_images: Optional[int],
) -> None:
    """Divide y comprime el contenido, agrupando los archivos relacionados.

    El tamaño se calcula sobre los archivos originales. El límite de archivos
    por parte equivale al doble de max_images. Un valor vacío desactiva este
    último límite.
    """
    max_size = float(max_size_gb) * (2**30)

    total_size = sum(
        os.path.getsize(os.path.join(source_folder, name))
        for name in os.listdir(source_folder)
        if os.path.isfile(os.path.join(source_folder, name))
    )

    max_images = None if not max_images else int(max_images)

    parts_by_size = -(-total_size // max_size)
    parts_by_images = (
        -(-len(os.listdir(source_folder)) // (max_images * 2))
        if max_images
        else parts_by_size
    )

    total_parts = int(max(parts_by_size, parts_by_images))

    if total_parts == 1:
        compress_to_tar_gz(f"{targz_basename}.tar.gz", source_folder)
        return

    if total_parts == 0:
        return

    parent_folder = os.path.dirname(source_folder)
    source_folder_name = os.path.basename(source_folder)

    part = 1
    current_folder_size = 0
    current_file_count = 0

    logging.info(
        "Max size %s GB and image limit %s, split into %s parts.",
        max_size_gb,
        max_images,
        total_parts,
    )

    for file_name in sorted(os.listdir(source_folder)):
        file_path = os.path.join(source_folder, file_name)

        if not os.path.isfile(file_path):
            continue

        related_files = get_related_files(
            file_name,
            os.listdir(source_folder),
        )

        total_related_size = sum(
            os.path.getsize(os.path.join(source_folder, name))
            for name in related_files
        )

        exceeds_size = (
            current_folder_size + total_related_size > max_size
        )

        exceeds_file_count = (
            max_images is not None
            and current_file_count + len(related_files) > max_images * 2
        )

        if exceeds_size or exceeds_file_count:
            part += 1
            current_folder_size = 0
            current_file_count = 0

        destination_folder = os.path.join(
            parent_folder,
            f"{targz_basename}-part_{part}_of_{total_parts}",
            source_folder_name,
        )
        os.makedirs(destination_folder, exist_ok=True)

        for related_file in related_files:
            shutil.move(
                os.path.join(source_folder, related_file),
                os.path.join(destination_folder, related_file),
            )

        current_folder_size += total_related_size
        current_file_count += len(related_files)

    for part_number in range(1, part + 1):
        part_folder = os.path.join(
            parent_folder,
            f"{targz_basename}-part_{part_number}_of_{total_parts}",
        )
        folder_to_compress = os.path.join(
            part_folder,
            source_folder_name,
        )
        tar_filename = os.path.join(
            parent_folder,
            f"{targz_basename}-part_{part_number}_of_{part}.tar.gz",
        )

        compress_to_tar_gz(tar_filename, folder_to_compress)

        for file_name in os.listdir(folder_to_compress):
            file_path = os.path.join(folder_to_compress, file_name)

            if os.path.isfile(file_path):
                shutil.move(
                    file_path,
                    os.path.join(source_folder, file_name),
                )

        shutil.rmtree(part_folder)


def process_folder(root_path: str) -> None:
    """Busca carpetas '1_real' y las procesa con 1 GiB y 20.000 imágenes."""
    for current_folder, directories, _ in os.walk(root_path):
        if "1_real" in directories:
            source_folder = os.path.join(current_folder, "1_real")
            logging.info("Procesando: %s", source_folder)

            targz_basename = os.path.basename(
                os.path.dirname(source_folder)
            )

            split_targz_folder(
                source_folder,
                targz_basename,
                1,
                20_000,
            )
            logging.info("-------")


root_path = ""
process_folder(root_path)
logging.info("Final de la ejecución.")
