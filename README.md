# 🛡 SafeWatch — Privacy-Preserving Long-Lie Detection System

A lightweight demo prototype that uses computer vision to detect when an
elderly resident has been lying on the floor for too long, raises a severity-graded
alert, stores the event in Supabase, and surfaces everything on a clean caregiver
analytics dashboard.

> **Not for clinical use.** This is a proof-of-concept prototype.

---

## 📸 Screenshots

| Landing Page | Dashboard |
|---|---|
| _How It Works page with animated hero_ | _KPI cards, 4 charts, event table_ |

---

## ✨ What Makes This Innovative

| Feature | Why it matters |
|---|---|
| **Zero-ML inference** | Uses OpenCV background subtraction + bounding-box geometry — no GPU, no heavy model, runs on a Raspberry Pi |
| **Privacy-by-design** | Only posture & motion *scores* leave the device. No faces, no video stored, no PII |
| **Modular state machine** | `IDLE → DOWN → ALERTING` transitions are easy to audit and tune independently of CV code |
| **Adaptive severity** | Alerts auto-graded `low / medium / high` by duration so caregivers can triage at a glance |
| **Offline-first mock mode** | Entire system runs without a webcam or Supabase account — great for demos and CI |
| **Serverless backend** | Supabase gives a production Postgres + REST API with zero server management |

---

## 🗂 Project Structure

```
long_lie_detector/
├── README.md
├── requirements.txt
├── .env.example
│
├── config.py            # All tunable parameters in one place
├── app.py               # Flask web app (dashboard + API routes)
├── main.py              # CV detection loop (run separately)
├── supabase_client.py   # Thin Supabase wrapper with mock fallback
│
├── detector/
│   ├── pose_detector.py   # Bounding-box aspect-ratio posture analysis
│   ├── motion_tracker.py  # Frame-diff motion scoring
│   └── long_lie_logic.py  # IDLE → DOWN → ALERTING state machine
│
├── dashboard/
│   ├── analytics.py       # KPI + chart data computations
│   └── charts.py          # JSON serialiser for Chart.js
│
├── data/
│   └── sample_events.csv  # 20 realistic mock alert rows
│
├── static/
│   └── style.css          # Dark medical-grade UI
│
├── templates/
│   ├── index.html         # "How It Works" landing page
│   └── dashboard.html     # Caregiver analytics dashboard
│
└── utils/
    ├── helpers.py          # UUID, timestamp, human-duration helpers
    └── logger.py           # Shared logging config
```

---

## 🚀 Quick Start

### 1. Create & activate a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up environment variables

```bash
cp .env.example .env
```

Edit `.env`:

| Variable | Description | Default |
|---|---|---|
| `SUPABASE_URL` | Your Supabase project URL | _(empty)_ |
| `SUPABASE_KEY` | Supabase anon/service key | _(empty)_ |
| `MOCK_MODE` | `true` = no DB/webcam needed | `true` |
| `LONG_LIE_THRESHOLD` | Seconds before alert fires | `30` |
| `CAMERA_INDEX` | Webcam index | `0` |
| `ZONE` | Room name for events | `living_room` |

> **Running without Supabase?** Leave `MOCK_MODE=true` — the dashboard
> will use `data/sample_events.csv` automatically.

### 4. Run the dashboard

```bash
python app.py
```

Open **http://localhost:5000** in your browser.

- `/` → How It Works page
- `/dashboard` → Caregiver analytics dashboard
- `/api/events` → Raw JSON event list
- `/api/kpis` → JSON KPI summary

### 5. Run the detector (optional — needs webcam)

In a **separate terminal**:

```bash
# Live webcam
python main.py

# Simulated session (no webcam needed)
python main.py --mock

# Use a video file
python main.py --video path/to/clip.mp4
```

Press **Q** in the video window to stop.

---

## 🗄 Supabase Setup

### SQL — create the events table

Run this in your Supabase SQL editor:

```sql
create table public.long_lie_events (
  event_id         text primary key,
  user_id          text not null,
  timestamp_start  timestamptz not null,
  timestamp_end    timestamptz,
  duration_seconds integer,
  severity         text check (severity in ('low','medium','high')),
  zone             text,
  status           text default 'active' check (status in ('active','resolved')),
  movement_score   numeric(6,2),
  posture_score    numeric(5,3),
  created_at       timestamptz default now()
);

-- Index for dashboard queries
create index on public.long_lie_events (timestamp_start desc);
create index on public.long_lie_events (status);

-- Enable Row Level Security (recommended)
alter table public.long_lie_events enable row level security;

-- Allow all reads (adjust for your auth setup)
create policy "read all" on public.long_lie_events
  for select using (true);

-- Allow inserts from service role
create policy "insert from service" on public.long_lie_events
  for insert with check (true);
```

### Seed with sample data

Once your Supabase credentials are in `.env`, run:

```bash
curl -X POST http://localhost:5000/api/seed
```

---

## ⚙️ How Detection Works

```
Webcam frame
    │
    ▼
PoseDetector          ← MOG2 background subtraction
  bounding box        ← finds person silhouette
  aspect ratio        ← wide bbox = person lying down
  posture_score       ← 0.0 (flat) → 1.0 (upright)
    │
    ▼
MotionTracker         ← frame-diff pixel averaging
  movement_score      ← 0 (still) → 100 (active)
    │
    ▼
LongLieStateMachine   ← IDLE → DOWN → ALERTING
  threshold timer     ← alert when down ≥ N seconds
    │
    ▼
Alert event           ← saved to Supabase / logged
```

### Posture heuristic

```
posture_score = clamp(1.0 - (aspect_ratio - 0.5) / 1.5, 0, 1)

aspect_ratio = bbox_width / bbox_height
  < 0.9  → very upright  (standing)
  > 1.1  → likely lying  (horizontal)
```

### Severity thresholds

| Duration | Severity |
|---|---|
| < 60 s | low |
| 60 – 179 s | medium |
| ≥ 180 s | high |

---

## 🔧 Extending the Project

- **Replace the heuristic with MediaPipe Pose** — uncomment `mediapipe` in
  `requirements.txt`, then update `pose_detector.py` to use
  `mp.solutions.pose` landmark y-coordinates for more accurate posture scoring.
- **Add SMS / push notifications** — call Twilio or Firebase from the
  `on_alert_fired()` callback in `main.py`.
- **Add multi-resident support** — add a `resident_id` selector to the `.env`
  and dashboard query.
- **WebSocket live feed** — replace polling with Flask-SocketIO to push new
  alerts to the dashboard in real time.

---

## 📋 Dependencies

| Package | Purpose |
|---|---|
| `flask` | Web dashboard & API |
| `opencv-python` | Webcam capture + image processing |
| `numpy` | Frame arithmetic |
| `supabase` | Database client |
| `python-dotenv` | `.env` loading |

---

## 📄 Licence

MIT — free to use, modify, and distribute for non-clinical purposes.
