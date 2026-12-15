# sullam-audio

Audio clips for the A1 lessons of the blog سُلّم الضاد (https://sullam-aldad.blogspot.com/).

- Voice: Microsoft neural voice `ar-EG-SalmaNeural`, generated with the open-source `edge-tts` client.
- One clip per listen control on each lesson. Every clip is trimmed of leading and trailing silence,
  lightly compressed, mono, 24 kHz, 48 kbps MP3, normalised to about -18 LUFS.
- `manifest.json` maps each clip id to its Arabic text and file path, so any clip can be regenerated.
- Lesson folders: `a1-01/` (الدرس ١) and `a1-02/` (الدرس ٢).

Clip ids are the first 10 hex characters of the SHA-1 of the exact Arabic string, so the same text always
maps to the same file name.
