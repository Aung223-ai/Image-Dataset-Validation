## Image Dataset Validation Web App

Minimal Django web app for validating image datasets used in AI workflows. Users upload a ZIP archive of images and receive a basic quality report.

### Features
- **ZIP file upload only**: Accepts a single `.zip` file input; individual image uploads are not supported.
- **Image dataset validation**: Extracts the ZIP, scans supported images (JPG/PNG), and computes basic statistics such as blur score and duplicates.
- **Error handling for non-ZIP files**: Safely rejects non-ZIP uploads with a clear error message.

### Tech stack
- **Backend**: Django (Python)
- **Imaging**: Pillow
- **Numeric/array ops**: NumPy
- **Database**: SQLite (default)

### Setup & local development
1. **Clone the repository**
   ```bash
   git clone <your-repo-url>.git
   cd image-dataset-validation
   ```
2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
4. **Apply database migrations**
   ```bash
   python manage.py migrate
   ```
5. **Run the development server**
   ```bash
   python manage.py runserver
   ```
6. Open `http://127.0.0.1:8000` in your browser and upload a ZIP file containing images.

### Configuration
- **`IMAGE_BLUR_THRESHOLD`**: Environment variable; variance below this value is considered blurry (default `100.0`).
- **`DEBUG`, `ALLOWED_HOSTS`**: Standard Django settings controlled via environment variables.

