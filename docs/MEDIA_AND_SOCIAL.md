# OrbitalSAR Reflex — Media & Launch Archive

This document archives the official launch posts, demo video, and reproducible media generation scripts for **OrbitalSAR Reflex** (*NASA Space Apps Challenge 2026 — Dancing with the SARs*).

---

## Official Launch Posts

- **X (Twitter):** [https://x.com/pCwOrM/status/2128084436583411880](https://x.com/pCwOrM/status/2128084436583411880)
- **LinkedIn (ITouch Systems):** [https://www.linkedin.com/posts/itouchsys_nasaspaceapps-spaceapps2026-nisar-activity-7533851550818062336-G_T_](https://www.linkedin.com/posts/itouchsys_nasaspaceapps-spaceapps2026-nisar-activity-7533851550818062336-G_T_)

---

## Demo Video & Reproducible Pipeline

- **Video Asset:** [`assets/orbitalsar_reflex_demo.mp4`](../assets/orbitalsar_reflex_demo.mp4) (`1280×720`, `30 fps`, `10.0 s`, `H.264 + AAC 48 kHz Stereo`)
- **Audio Synthesis Script:** [`scripts/media/make_audio.py`](../scripts/media/make_audio.py) — Generates a 53-TET prime-harmonic & Riemann-zero Hilbert sonification panned in real time to the NASA NISAR L2 GCOV/GUNW wipe divider, locking on a harmonic chord as the 24-byte CRC-16 packet seals.
- **Video Renderer Script:** [`scripts/media/render_video.py`](../scripts/media/render_video.py) — Composites the Göksu Delta (`-6.02 dB` flood inundation, `42.59 mm/24h` Meteomatics rain) multi-layer SAR wipe comparator, 24-byte (`<IffffBBH`) packet encoder, and real-time FFT spectrum bars, muxed via FFmpeg.
