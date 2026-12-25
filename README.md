<p align="center"><img src="assets/banner.svg" alt="v360-ppcs banner" width="100%"></p>

<p align="center">🌐 <a href="README.md">English</a> · <a href="README.ru.md">Русский</a></p>

<h1 align="center">V360 Pro PPCS Client</h1>

<p align="center">Experimental independent Python client for V360 Pro PPCS cameras: live H.264/G.711 via your own ARM64 PPCS runtime.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-client-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/H.264-%2B%20G.711-555555?style=flat-square" alt="H.264 + G.711">
  <img src="https://img.shields.io/badge/runtime-Android%20ARM64-3DDC84?style=flat-square&logo=android&logoColor=white" alt="Android ARM64 runtime">
  <img src="https://img.shields.io/badge/status-experimental%20%2F%20unofficial-orange?style=flat-square" alt="Experimental, unofficial">
  <img src="https://img.shields.io/badge/notes-in%20Russian-blue?style=flat-square" alt="Research notes in Russian">
  <img src="https://img.shields.io/github/stars/FoxCoderGit/v360-ppcs?style=flat-square" alt="GitHub stars">
</p>

Russian guide and Python code for working with your own V360 Pro camera
outside the mobile app. The analysis covers `com.dayunlinks.cloudbirds`
7.2.4/710. This is a separate PPCS protocol; the HSC code from V380 is not
used here.

> **Research notes are in Russian.** This README is an English overview; the
> detailed specification under `docs/` is written in Russian.
>
> This is a library and research implementation — installing the Python
> package alone does not turn it into a ready surveillance service. Viewing
> requires your own APK, the native PPCS SDK and a compatible Android ARM64
> runtime; those binaries and vendor keys are not distributed. The vendor
> cloud dependency remains, and RTSP/ONVIF is not confirmed for the tested
> camera.

## What works / what doesn't

| Capability | Status |
| --- | --- |
| Account | Login/list request building and field AES; sending is done by the calling code |
| Live view | PPCS via a separate ARM64 process, login confirmation, video and audio |
| Reconnection | New process/decoder, keyframe wait, 2–60 second delay |
| Controls and SD | Command formats recovered; on-device function **not confirmed** |
| Website, S3, continuous recording | **Not implemented** for V360 yet |

## Verified on real hardware

On the author's own CFMS / type 80 camera: H.264 at 640×720 and G.711 A-law
were received, and FFmpeg decoded a video frame. Two consecutive
`LiveSession` runs each produced 30 video frames and 48/49 audio packets and
closed cleanly. Physical device disconnect and long-running operation with
recovery are **not yet tested**. The observed 15 fps / 8 kHz is not guaranteed
for other cameras.

## Protocol components

```mermaid
flowchart LR
    ACC[Account requests<br/>login / list · field AES] --> CLOUD[Vendor cloud]
    PY[Python client] -->|separate process| RT[Your ARM64 PPCS runtime<br/>native SDK, not included]
    RT <--> CAM[V360 Pro camera<br/>PPCS]
    RT --> MEDIA[H.264 video · G.711 audio]
    MEDIA --> REC[Reconnect: new process/decoder,<br/>keyframe wait, 2–60 s delay]
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -p 'test_*.py'
```

25 offline tests cover packet boundaries, fragmentation, AES, login refusal,
keyframe waiting, the watchdog during continuing audio, a repeated session,
SD page parsing and raw video saving.

With the runtime and a private profile prepared as described in the
quickstart, a short capture on Linux from the repository root looks like:

```bash
python -m client --profile /private/camera.json --output sample.es --seconds 15
```

The program prints the confirmed codec and the number of received frames.
The output file contains the raw video stream without audio.

## Documentation

- [Connection, runtime and live-client example](docs/quickstart.md) (Russian)
- [Account, protocol, RPC and timestamps](docs/protocol.md) (Russian)
- [Validation](VALIDATION.md), [third-party components](THIRD_PARTY.md),
  [secrets policy](SECURITY.md)

### Specification by section (Russian)

[Architecture](docs/01-overview.md) ·
[Cloud API](docs/02-cloud-api.md) ·
[Authentication](docs/03-authentication.md) ·
[Cryptography](docs/04-cryptography.md) ·
[Transport](docs/05-transport.md) ·
[Packet formats](docs/06-packet-format.md) ·
[Video](docs/07-video.md) ·
[Audio](docs/08-audio.md) ·
[Command catalog](docs/09-commands.md) ·
[SD recordings](docs/10-sd-recordings.md) ·
[Device settings](docs/11-device-settings.md) ·
[Events](docs/12-events.md) ·
[Reconnection](docs/13-reconnection.md) ·
[Error codes](docs/14-error-codes.md) ·
[Compatibility](docs/15-compatibility.md) ·
[Validation results](docs/16-validation.md) ·
[Unknowns](docs/17-unknowns.md)

## Safety and legal notes

- Unofficial, independent, experimental research for interoperability with
  **your own** camera and account. Not affiliated with V360 Pro or its vendor.
- Analyzed APK SHA-256:
  `0092e5f235768731f6a78383bbef26de865e412c6a83faafc8c89e21817ab53d`.
- The repository contains no real IDs, accounts, keys, recordings or private
  server addresses. Keep your camera profile private (outside the repo).
- Only use this with devices and accounts you own or are authorized to test.

## More projects by FoxCoderGit

- [v380-hsc-manual](https://github.com/FoxCoderGit/v380-hsc-manual) — unofficial V380 Pro HSC protocol manual (in Russian) with a Python reference client.
- [icsee-funsdk](https://github.com/FoxCoderGit/icsee-funsdk) — unofficial Python research library for iCSee (Xiongmai FunSDK).
- [apk-inspector](https://github.com/FoxCoderGit/apk-inspector) — inspect APK/XAPK/APKM/ZIP files locally in your browser, no upload.
