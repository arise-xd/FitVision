# FitVision

FitVision is a university project for exercise technique analysis using computer vision and machine learning.

The planned application allows users to upload an exercise video, select the camera view, and receive feedback for individual repetitions. The initial focus is squat analysis from side and front views.

## Current Status

The components are being developed separately. The complete mobile-backend-ML workflow is not connected yet.

### Implemented in main

- Video validation, metadata extraction, and frame-by-frame reading using OpenCV.
- Body landmark extraction using MediaPipe Pose Landmarker.
- A frame-by-frame pose inspection tool.
- Side-view squat repetition detection based on knee angles.
- Frame numbers and timestamps for the start, bottom, and end of each detected repetition.
- Automated Python tests.
- A Java/Spring Boot backend with an analysis creation API and S3-compatible upload URL generation.
- Video upload confirmation endpoint.
- PostgreSQL database for storing analysis tasks.
- RabbitMQ integration with the Transactional Outbox pattern.
- Local Docker Compose configuration for MinIO, PostgreSQL and RabbitMQ.
- Flutter application with video recording, gallery selection and analysis result screens using mock API responses.
- GitHub Actions for Python checks, backend builds, Flutter tests and Android APK builds.

### In Progress

- Testing repetition detection on real videos.
- Pose filtering and preprocessing of unreliable landmarks — [PR #28](https://github.com/arise-xd/FitVision/pull/28).
- Front-view squat repetition detection.
- Backend integration with the ML service — [PR #36](https://github.com/arise-xd/FitVision/pull/36).
- Implementation of the ML service API using FastAPI.
- Agreement on the shared analysis result format and API contracts.

### Next Steps

- Integrate pose filtering into squat repetition detection.
- Test communication between the backend and the ML service.
- Connect the Flutter application to the backend API.
- Test the complete video analysis workflow on a mobile device.
- Prepare labeled data and train models for predefined technique errors.

## ML Processing

Video -> Frames -> Body Landmarks -> Movement Features -> Repetition Detection

The current side-view implementation uses knee angles to detect completed repetitions. Technique error classification is a later stage.

Strong motion blur may produce landmark jumps and false repetitions. The current detection thresholds require further testing on different recordings.

## Technologies

- ML: Python 3.11, OpenCV, MediaPipe, NumPy.
- ML service (in development): FastAPI, Pydantic, SQLite.
- Backend: Java 17, Spring Boot, Gradle, Spring Data JPA.
- Frontend: Flutter, Dart.
- Infrastructure: PostgreSQL, RabbitMQ, MinIO, Docker Compose.
- Development tools: uv, pytest, Ruff, GitHub Actions.

## Repository Structure

```text
fitvision_ml/
├── core/              # Shared video and pose processing
└── squat/
    ├── side/          # Side-view analysis
    └── front/         # Front-view analysis (in development)

scripts/               # Model download and pose inspection
tests/                 # Python tests

backend-new/           # Spring Boot backend and local infrastructure

lib/                   # Flutter application source code
test/                  # Flutter tests
android/               # Android platform configuration
web/                   # Web platform configuration
windows/               # Windows platform configuration

.github/workflows/     # CI configuration
```

## Run the ML Pipeline

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run:

```bash
git clone https://github.com/arise-xd/FitVision.git
cd FitVision
uv python install
uv sync --locked
uv run --locked python scripts/download_models.py
```

Use a local side-view squat video. Replace `path/to/video.mp4` with its actual path.

Inspect body landmarks frame by frame:

```bash
uv run --locked python -m scripts.inspect_pose "path/to/video.mp4"
```

Press a key to advance to the next frame or `q` to exit.

Detect repetitions:

```bash
uv run --locked python -m fitvision_ml.squat.side.repetitions "path/to/video.mp4" --side left
```

Use `--side right` to track the right leg.

The command prints the number of completed repetitions and their start, bottom, and end timestamps.

Videos and model files are stored locally and are not included in the repository.

## Run the Backend

Install Java 17 and Docker with Docker Compose.

Start the local infrastructure:

```bash
cd backend-new
docker compose up -d
```

Open the MinIO console at http://localhost:9011 and create the `fitvision-uploads` bucket.

Start the Spring Boot application:

```bash
# macOS / Linux
bash gradlew bootRun

# Windows
gradlew.bat bootRun
```

The backend runs at http://localhost:8080.

## Run the Mobile Application

Install the Flutter SDK and connect an Android device or start an emulator.

From the repository root, run:

```bash
flutter pub get
flutter run
```

The application currently uses mock API responses.

## Development Checks

```bash
uv run --locked python -m pytest -v
uv run --locked ruff check .
uv run --locked ruff format --check .
```

Backend build, from `backend-new/`:

```bash
# macOS / Linux
bash gradlew build

# Windows
gradlew.bat build
```
Flutter checks, from the repository root:

```bash
flutter analyze
flutter test
flutter build apk --debug
```

## Project Links

- [Project Vision](https://github.com/arise-xd/FitVision/wiki/Project-Vision)
- [Development Board](https://github.com/users/arise-xd/projects/1)
- [Wiki](https://github.com/arise-xd/FitVision/wiki)
- [Software Requirements Specification](docs/SRS.md)
