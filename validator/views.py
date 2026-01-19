import shutil
from pathlib import Path

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse

from .models import ImageAnalysis
from .utils import (
    analyze_images,
    extract_zip_to_temp,
    is_valid_zip_file,
    iter_image_files,
    summarize_results,
)


def upload_view(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        upload = request.FILES.get("dataset")
        if not upload:
            return render(request, "validator/upload.html", {"error": "Please upload a ZIP file."})

        # Validate that the uploaded file is a ZIP file before processing
        is_valid, error_message = is_valid_zip_file(upload)
        if not is_valid:
            return render(request, "validator/upload.html", {"error": error_message})

        # Only proceed with ZIP extraction if validation passed
        temp_dir = extract_zip_to_temp(upload)
        try:
            image_files = list(iter_image_files(temp_dir))
            records = analyze_images(image_files)
            request.session["last_run"] = True
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

        if not records:
            return render(
                request,
                "validator/upload.html",
                {"error": "No valid images found in the ZIP. Only JPG and PNG are supported."},
            )

        return redirect(reverse("validation_result"))

    return render(request, "validator/upload.html")


def result_view(request: HttpRequest) -> HttpResponse:
    records = list(ImageAnalysis.objects.all())
    if not records:
        return redirect(reverse("upload"))

    summary = summarize_results(records)
    return render(
        request,
        "validator/result.html",
        {
            "records": records,
            "summary": summary,
            "blur_threshold": getattr(settings, "IMAGE_BLUR_THRESHOLD", 100.0),
        },
    )
