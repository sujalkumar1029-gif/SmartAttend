# SmartAttend

**Attendance from a single classroom photo.**

A teacher points a phone at the room, uploads the shot, and the roll is marked — present, absent, with a confidence score for every student. No turnstiles, no RFID cards, no students queueing at a sensor.

Built with **YOLOv8** for person detection, **DeepFace/FaceNet** for 128-dimensional face embeddings, and **Flask** for everything around it: roles, approvals, enrollment, reports, and the boring parts that decide whether a system survives a real semester.

> Co-owned with [@srj7042](https://github.com/srj7042).

[![CI](https://github.com/sujalkumar1029-gif/SmartAttend/actions/workflows/ci.yml/badge.svg)](https://github.com/sujalkumar1029-gif/SmartAttend/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-3.0-000000?logo=flask)
![YOLOv8](https://img.shields.io/badge/YOLOv8-medium-111F68)
![FaceNet](https://img.shields.io/badge/FaceNet-128d-FF6F00)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Why this exists

Roll call costs five to ten minutes of every lecture and still gets fudged. Biometric turnstiles cost money, and proxy attendance defeats them anyway. A camera already exists in every teacher's pocket — the missing piece is a pipeline that is strict enough to be trusted and honest enough to say *"I don't know"* instead of guessing.

That last part is the design rule here: **a wrong "present" is worse than an "absent" the teacher can override.**

## How it works

```text
classroom photo(s)
      │
      ▼
┌─────────────────────────────────────────────┐
│ 1 · DETECT            ai/detector.py        │
│ YOLOv8m · imgsz 1280 · class 0 (person)     │
│ conf 0.20 (0.15 deep scan) · IoU 0.45       │
│ box mapped to original res · head crop 45%  │
└─────────────────────┬───────────────────────┘
                      ▼
┌─────────────────────────────────────────────┐
│ 2 · ENCODE            DeepFace / FaceNet    │
│ opencv detector backend (alignment matters) │
│ 128-d embedding per crop                    │
└─────────────────────┬───────────────────────┘
                      ▼
┌─────────────────────────────────────────────┐
│ 3 · MATCH             cosine similarity     │
│ every enrolled embedding per student        │
│ gate ≥ 0.60 (≥ 0.65 deep scan)              │
│ best match wins · one student, one seat     │
└─────────────────────┬───────────────────────┘
                      ▼
┌─────────────────────────────────────────────┐
│ 4 · RECONCILE                               │
│ highest confidence kept across photos       │
│ unmatched → absent, never a guess           │
│ teacher reviews, overrides, finalizes       │
└─────────────────────────────────────────────┘
```

**Deep scan** is the retry: it lowers the detection threshold and raises the match gate. The project's evaluation notes put the gain at roughly 15–20% more matches on blurry, backlit, or profile-heavy photos. It is slower and stricter, so it is opt-in per session.

## Features

| Area | What's there |
|---|---|
| **Roles** | Admin and teacher accounts, with an approval workflow before a teacher can mark a subject |
| **Enrollment** | Multiple photos per student → multiple embeddings; add, delete and inspect photos per student |
| **Roster** | Manual entry, CSV import, class/section/division management, subject assignment |
| **Attendance** | Multi-photo upload, AI pass, deep-scan retry, manual override, finalize-and-lock a session |
| **Reporting** | Per-subject analytics, weekly charts, monthly reports, CSV export of records and rosters |
| **Accountability** | Every record stores `method`, `ai_confidence`, `marked_by`, `is_manual_override`, `is_finalized` |
| **Admin** | Departments, classes, faculty removal, staff activity log, discrepancy reports |
| **Ops** | First-run DB creation and seeding, local model cache, upload size cap (16 MB), allowed image types |

## Architecture

```text
SmartAttend/
├── app.py                  app factory, blueprint registration, first-run seed
├── config.py               SECRET_KEY, SQLite URI, upload limits
├── extensions.py           db, login_manager
├── models.py               User · Department · Class · Subject · Student
│                           AttendanceRecord · ApprovalRequest · DiscrepancyReport
├── ai/
│   ├── detector.py         YOLOv8 detection → head crop → FaceNet embedding → cosine match
│   └── recognizer.py       multi-photo orchestration, thresholding, per-student results
├── routes/
│   ├── auth.py             login · register · logout
│   ├── admin.py            departments · classes · approvals · analytics · staff log
│   └── teacher.py          dashboard · classes · lectures · mark-attendance · records · export
├── templates/              Jinja2 UI (admin / teacher / auth)
├── download_models.py      pre-fetch YOLOv8m + FaceNet weights
└── test_accuracy.py        manual detection/encoding accuracy harness
```

The AI layer is imported **inside** the request handler, not at module load. That keeps the web app importable — and testable — without TensorFlow, and it keeps model loading out of the request path until a photo actually arrives.

## Quickstart

**Requirements:** Python 3.11, ~2 GB of disk for model weights (more for the Docker image).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python download_models.py        # YOLOv8m + FaceNet, cached locally
python app.py                    # http://localhost:5000
```

The database, tables, and the first admin account are created on first boot. There is **no default password**: either set one explicitly, or the app generates a strong password and prints it once to the console.

```bash
export ADMIN_USERNAME="admin"                     # optional, defaults to "admin"
export ADMIN_EMAIL="admin@your-domain.tld"        # optional
export ADMIN_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(16))')"
```

If `ADMIN_PASSWORD` is omitted, the generated password appears once in the startup output — copy it then, because it is not stored anywhere. `SECRET_KEY` is handled the same way: set it in production, otherwise a random key is generated and persisted to `instance/secret_key` with `0600` permissions.

### Docker

```bash
docker build -t smartattend .
docker run -p 5000:5000 \
  -e SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')" \
  -e ADMIN_PASSWORD="change-me-before-first-boot" \
  -v "$PWD/instance:/app/instance" \
  -v "$PWD/uploads:/app/uploads" \
  smartattend
```

Mount both volumes or the database and every uploaded photo disappear with the container. The image is large because TensorFlow, Ultralytics and OpenCV ship inside it; run **one** worker — each extra worker loads its own copy of the models.

## Configuration

| Variable | Default | Notes |
|---|---|---|
| `SECRET_KEY` | generated, persisted to `instance/secret_key` | **Set it explicitly in production** |
| `ADMIN_USERNAME` | `admin` | Bootstrap account, created only when the users table is empty |
| `ADMIN_EMAIL` | `admin@smartattend.local` | Bootstrap account email |
| `ADMIN_NAME` | `System Administrator` | Display name |
| `ADMIN_PASSWORD` | random, printed once | If unset, the generated password is shown on first boot and never stored |
| `SQLALCHEMY_DATABASE_URI` | `sqlite:///smartattend.db` | Swap for Postgres in `config.py` if you need concurrency |
| `UPLOAD_FOLDER` | `./uploads` | Per-session subfolders |
| `MAX_CONTENT_LENGTH` | 16 MB | Per request |

Match thresholds live in `ai/recognizer.py` (0.60 normal, 0.65 deep scan) and the detector settings in `ai/detector.py`.

## Evaluation notes

- **Detection:** YOLOv8m at `imgsz=1280`, `IoU=0.45`, person class only; images wider than 3000 px are downscaled before inference and boxes are mapped back.
- **Encoding:** FaceNet via DeepFace with the OpenCV backend. Alignment is not cosmetic — enrolled and query embeddings must be produced the same way or the distances drift.
- **Matching:** cosine similarity against every enrolled embedding per student; best score wins; below the gate the student is **absent**, not "probably present".
- **Throughput:** documented as under ~10 s per photo on the development machine, CPU-only. A single photo per session is usually enough; multi-photo sessions take the best confidence per student.

These are engineering thresholds, not a peer-reviewed benchmark. There is no labelled test set in the repo yet — see the roadmap.

## Known limitations

- **No liveness check.** A printed photo of a student can pass. Treat this as attendance *assistance*, not proof.
- **Image quality dominates.** Blur, severe backlight, masks, and faces turned away will produce absences; deep scan helps, it does not fix physics.
- **SQLite.** Fine for a department, wrong for a campus. Single writer, and the AI work runs in the request.
- **Bootstrap account only.** The admin is created only when the users table is empty; there is no self-service password rotation or user-management UI for it yet. Reset it with `python reset_admin.py --yes` and the `ADMIN_*` variables.
- **No automated tests for the AI path.** `test_accuracy.py` is a manual harness that writes annotated images and crops for inspection.

## Roadmap

- [ ] Liveness / anti-spoofing check before an embedding is accepted
- [ ] Postgres + a job queue so long sessions don't hold a request open
- [ ] Labelled evaluation set with precision/recall per lighting condition
- [ ] Unit tests for matching, thresholding, and the attendance reconciliation rules
- [ ] Per-face review UI (accept/reject a single match without re-running the batch)

## License

MIT — see [LICENSE](LICENSE).
