# YouTube-to-MP3-MP4-Converter

A Flask web app for previewing supported YouTube URLs and converting media
files uploaded from your computer. The YouTube feature embeds a video using
YouTube's privacy-enhanced player; it does not download or convert YouTube
videos. Only upload media you own or are authorized to use.

## Use the app

The home page shows the file upload panel first, followed by the YouTube
preview panel.

## Technology stack

- Frontend: HTML, CSS, and JavaScript served by Flask
- Backend: Python, Flask, and REST API
- Database: SQLite and Flask-SQLAlchemy
- Media inspection and conversion: FFprobe and FFmpeg
- Deployment: Docker, Google Cloud Run, and GitHub Actions
- Development/AI assistance: GitHub Copilot

### Convert an uploaded file

1. Choose an audio or video file.
2. Select **MP3 audio** or **MP4 video**.
3. Select **Upload and convert**. A download link appears when conversion
   finishes.

MP3 output contains audio only. MP4 output from a video uses H.264 video and
AAC audio when an audio track is present. MP4 output from an audio-only file,
including an MP3 with embedded cover art, uses a 1280x720 black background,
MPEG-4 Part 2 video, and AAC audio.

### Preview a YouTube video

Enter an HTTP or HTTPS URL from `youtube.com`, `www.youtube.com`,
`m.youtube.com`, or `youtu.be`. Supported URL paths are watch pages, Shorts,
and embed URLs. The URL must contain a valid 11-character video ID. The app
loads the video in YouTube's privacy-enhanced embedded player.

## Supported media and limits

Accepted upload filename extensions are MP4, MOV, MKV, WebM, AVI, MP3, WAV,
M4A, AAC, FLAC, and OGG. FFprobe checks the media container, streams, and
duration; the filename extension must match the detected format. Embedded
cover art is not treated as a video stream.

- Maximum upload size: 500 MiB.
- Maximum source duration: 2 hours.
- Maximum converted output size: less than 1 GiB.
- Media inspection timeout: 60 seconds.
- Conversion timeout: 30 minutes. Upload and conversion are synchronous.
- MP3 output requires an audio track. MP4 output from a video can omit audio
  when the source has no audio track.

## API

- `GET /api/health` checks that the app can query its database and returns
  `{"status":"ok"}`. It does not check whether FFmpeg or FFprobe is installed.
- `POST /api/convert` accepts multipart form fields `file` and
  `output_format` (`mp3` or `mp4`). On success it returns HTTP 201 and JSON
  containing an `id`, output `filename`, and relative `download_url`.
- `GET /api/download/<job_id>` downloads a completed conversion. It returns
  404 if the job or output file is unavailable.

Errors are returned as JSON. Common statuses include 400 for missing input or
an invalid output format, 413 for a request body over the server limit, 415
for an unsupported file type, 422 for invalid media, an upload over 500 MiB,
or a conversion failure, 503 when FFmpeg/FFprobe is unavailable, and 500 for
a storage or database failure. FFmpeg conversion failures include up to 1000
characters of FFmpeg error output to help diagnose the problem.

## Storage and configuration

Uploaded originals and converted files are stored under
`instance/media_jobs/<job_id>/`. Conversion metadata is stored in SQLite at
`instance/app.sqlite` by default. Set `DATABASE_URL` to use a different
database. In the Docker image, the server listens on port 8080; the `PORT`
environment variable can change that port.

Successful job files are retained until manually removed; failed-job files
are normally cleaned up. Automatic expiration and user authentication are not
implemented. Cloud Run's local filesystem and SQLite data are ephemeral and
local to an instance. A deployment that needs persistent files or multiple
instances should use managed storage and a managed database, and should add
authentication, request controls, and a retention policy.

## Run locally

Use Python 3.12 and install FFmpeg and FFprobe so both commands are available
on `PATH`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app wsgi run --debug
```

Open `http://127.0.0.1:5000`. Check media-tool installation with:

```powershell
ffmpeg -version
ffprobe -version
```

Run the tests with:

```powershell
python -m pytest
```

## Run with Docker

The Dockerfile installs FFmpeg/FFprobe and starts the app with Gunicorn on port
8080. Docker must be installed and running.

```powershell
docker build -t media-converter .
docker run --rm -p 8080:8080 media-converter
```

Open `http://localhost:8080`. The health endpoint is at
`http://localhost:8080/api/health`. With `--rm`, the container and its local
uploads are removed when it stops.

## Deploy to Google Cloud Run

The GitHub Actions workflow runs tests and deploys to Cloud Run on pushes to
`main`. Configure these GitHub Actions secrets:

- `GCP_SA_KEY`: service-account JSON credentials.
- `GCP_PROJECT_ID`: Google Cloud project ID.
- `GCP_REGION`: Cloud Run region, such as `us-central1`.

The service account needs permission to build and deploy to Cloud Run. The
workflow uses a long-lived JSON key; restrict its permissions, keep it in
GitHub Secrets, and rotate it if exposed. Workload Identity Federation is
preferable when available.

The deployed service is named `youtube-media-converter`. After a successful
deployment, find its URL in Google Cloud Console under Cloud Run > Services.
