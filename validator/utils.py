import hashlib
import io
import os
import tempfile
import zipfile
from typing import Dict, Iterable, List, Tuple

import numpy as np
from PIL import Image

from django.conf import settings
from .models import ImageAnalysis


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def is_valid_zip_file(uploaded_file) -> Tuple[bool, str]:
    """
    Validate that the uploaded file is a ZIP file.
    Checks file extension, content type, and file signature (magic bytes).
    
    Returns:
        tuple: (is_valid: bool, error_message: str)
        If is_valid is True, error_message is empty.
        If is_valid is False, error_message contains the reason.
    """
    # Check file extension (first quick check)
    filename = uploaded_file.name.lower()
    if not filename.endswith('.zip'):
        return False, "Please upload a ZIP file only. Image files are not supported."
    
    # Check file signature (magic bytes) - most reliable check
    # ZIP files start with: PK\x03\x04 (local file header) or PK\x05\x06 (empty archive)
    # or PK\x07\x08 (spanned archive)
    try:
        # Read first 4 bytes without consuming the file
        file_position = uploaded_file.tell()
        first_bytes = uploaded_file.read(4)
        uploaded_file.seek(file_position)  # Reset file pointer
        
        if len(first_bytes) < 4:
            return False, "Please upload a ZIP file only. Image files are not supported."
        
        # Check for ZIP file signatures
        zip_signatures = [
            b'PK\x03\x04',  # Standard ZIP file
            b'PK\x05\x06',  # Empty ZIP archive
            b'PK\x07\x08',  # Spanned ZIP archive
        ]
        
        if first_bytes not in zip_signatures:
            return False, "Please upload a ZIP file only. Image files are not supported."
        
        return True, ""
    except Exception:
        # If we can't read the file, reject it
        return False, "Please upload a ZIP file only. Image files are not supported."


def average_hash(image: Image.Image, hash_size: int = 8) -> str:
    """Compute a simple average hash (aHash) for perceptual similarity."""
    gray_image = image.convert("L").resize((hash_size, hash_size), Image.Resampling.LANCZOS)
    pixels = np.array(gray_image, dtype=np.float32)
    avg = pixels.mean()
    bits = pixels > avg
    # Pack bits into hexadecimal string for compact storage
    bit_string = "".join("1" if b else "0" for b in bits.flatten())
    return f"{int(bit_string, 2):0{hash_size * hash_size // 4}x}"


def blur_score_variance(image: Image.Image) -> float:
    """
    Approximate blur detection using grayscale variance.
    Higher variance => sharper image. Lower => blurrier.
    """
    gray = image.convert("L")
    pixels = np.array(gray, dtype=np.float32)
    return float(pixels.var())


def extract_zip_to_temp(uploaded_file) -> str:
    """Extract the uploaded ZIP to a temporary directory and return its path."""
    tmp_dir = tempfile.mkdtemp(prefix="dataset_")
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp_zip:
        for chunk in uploaded_file.chunks():
            tmp_zip.write(chunk)
        tmp_zip_path = tmp_zip.name

    with zipfile.ZipFile(tmp_zip_path, "r") as archive:
        archive.extractall(tmp_dir)

    os.unlink(tmp_zip_path)
    return tmp_dir


def iter_image_files(root_dir: str) -> Iterable[str]:
    """Yield file paths for supported image types within the extracted directory."""
    for dirpath, _, filenames in os.walk(root_dir):
        for name in filenames:
            ext = os.path.splitext(name)[1].lower()
            if ext in SUPPORTED_EXTENSIONS:
                yield os.path.join(dirpath, name)


def analyze_images(file_paths: Iterable[str]) -> List[ImageAnalysis]:
    """
    Analyze images and persist results to the database.
    Duplicate detection uses perceptual average hash equality.
    """
    ImageAnalysis.objects.all().delete()
    hash_registry: Dict[str, Tuple[str, ImageAnalysis]] = {}
    results: List[ImageAnalysis] = []
    threshold = getattr(settings, "IMAGE_BLUR_THRESHOLD", 100.0)

    for path in file_paths:
        try:
            with open(path, "rb") as f:
                image_bytes = f.read()
            image = Image.open(io.BytesIO(image_bytes))
            image.load()
        except Exception:
            # Skip unreadable files without stopping the batch
            continue

        width, height = image.size
        blur_value = blur_score_variance(image)
        is_blurry = blur_value < threshold
        hash_value = average_hash(image)

        duplicate_of = ""
        is_duplicate = False
        if hash_value in hash_registry:
            is_duplicate = True
            duplicate_of = hash_registry[hash_value][0]
        else:
            hash_registry[hash_value] = (os.path.basename(path), None)

        record = ImageAnalysis.objects.create(
            filename=os.path.basename(path),
            width=width,
            height=height,
            resolution=width * height,
            blur_score=blur_value,
            is_blurry=is_blurry,
            image_hash=hash_value,
            is_duplicate=is_duplicate,
            duplicate_of=duplicate_of,
        )

        # Keep reference to the first record for duplicates
        if not is_duplicate:
            hash_registry[hash_value] = (record.filename, record)

        results.append(record)

    # Post-process to ensure duplicate_of references the first seen duplicate
    for record in results:
        if record.is_duplicate and record.image_hash in hash_registry:
            primary = hash_registry[record.image_hash][0]
            if record.duplicate_of != primary:
                record.duplicate_of = primary
                record.save(update_fields=["duplicate_of"])

    return results


def summarize_results(records: List[ImageAnalysis]) -> dict:
    """Compute dataset-level summary statistics from analyzed records."""
    total = len(records)
    blurry = sum(1 for r in records if r.is_blurry)
    duplicates = sum(1 for r in records if r.is_duplicate)
    size_distribution = [r.width * r.height for r in records]
    resolutions = [f"{r.width}x{r.height}" for r in records]
    resolution_counts: Dict[str, int] = {}
    for res in resolutions:
        resolution_counts[res] = resolution_counts.get(res, 0) + 1

    return {
        "total": total,
        "blurry": blurry,
        "duplicates": duplicates,
        "size_distribution": size_distribution,
        "resolution_counts": resolution_counts,
    }
