# Text Reader

A small web app that reads text from a photo or your camera. The image goes to a
Python server (PaddleOCR), which returns the lines of text with a confidence
score. Lines the reader is less sure about are marked "uncertain".

Status: early prototype. Tested on macOS with Chrome only.

## What you need

- Python 3.12
- Node.js 20.19 or newer (or 22.12 or newer)
- Internet the first time: the reading models are downloaded on the first start

## Run the backend (Python)

First time only:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install paddlepaddle==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
python -m pip install -r requirements.txt
```

Every time:

```bash
cd backend
source .venv/bin/activate
python -m uvicorn main:app --reload
```

Wait for "OCR engine ready" and "Application startup complete". The first start
can take a few minutes while the models download. To check it works, open
http://127.0.0.1:8000/docs in your browser.

## Run the frontend (React)

First time only:

```bash
cd frontend
npm install
```

Every time, in a second terminal:

```bash
cd frontend
npm run dev
```

Open the address it prints (normally http://localhost:5173) in Chrome.

## How to use

1. Choose a photo, or press Start camera and then Capture photo.
2. Press Read text.
3. Check the lines. Lines marked "Uncertain" may contain mistakes.
4. Press Copy text to copy the result, or Clear to start again.

## Things to know

- The camera only works on localhost or https pages.
- The app talks to the server at http://127.0.0.1:8000 (set in frontend/src/api.ts).
- The server only accepts requests from http://localhost:5173 and
  http://127.0.0.1:5173 (set in backend/main.py).
- Blurry, tiny or glare-covered text is often misread. A high confidence does not
  guarantee the text is right.

## Troubleshooting

- "Can't reach the text-reading service": the backend is not running. Start it
  as described above.
- Camera blocked: click the icon at the left of Chrome's address bar and allow
  the camera, then reload. On a Mac, also check System Settings > Privacy &
  Security > Camera.
- No text found: use more light, hold the camera steady, and move closer.