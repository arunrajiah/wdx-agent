<p align="center"><a href="https://wlnw.org"><img src="https://raw.githubusercontent.com/wlnw-org/wildnetwork/main/public/logo.svg" width="72" alt="Wildlife Network logo" /></a></p>

# wdx-agent

Send the wildlife detections your device already makes to an open, global map.

Part of [Wildlife Network](https://wlnw.org).

`wdx-agent` is a small, free program for a Raspberry Pi (or any Linux or macOS machine). It reads detections from BirdNET-Pi, BirdNET-Go, a camera trap classifier, or a bat detector, converts them to the open [WDX](https://github.com/arunrajiah/wildlife-detection-exchange) format, and pushes them to [Wildlife Network](https://wlnw.org) or any other WDX endpoint.

- One Python file. Standard library only. No pip, no Docker.
- Works offline: it catches up by itself when the network returns.
- Private by default: coordinates are rounded to about 1 km before they leave your device.
- Apache 2.0 licensed.

> Part of an open wildlife toolkit. Not sure this is the project you need? See [which project to use](#part-of-an-open-wildlife-toolkit).

## Contents

- [Quick start](#quick-start)
- [Capture setups](#capture-setups)
  - [Acoustic station with BirdNET-Pi](#acoustic-station-with-birdnet-pi)
  - [Acoustic station with BirdNET-Go](#acoustic-station-with-birdnet-go)
  - [Camera trap with SpeciesNet](#camera-trap-with-speciesnet)
  - [Camera trap with MegaDetector and a species classifier (AddaxAI, EcoAssist)](#camera-trap-with-megadetector-and-a-species-classifier)
  - [Home camera with Frigate](#home-camera-with-frigate)
  - [Bat detector with BatDetect2](#bat-detector-with-batdetect2)
  - [Any detections table (CSV)](#any-detections-table-csv)
  - [Anything else: write WDX to a file](#anything-else-write-wdx-to-a-file)
- [Configuration reference](#configuration-reference)
- [Privacy](#privacy)
- [How it behaves](#how-it-behaves)
- [Troubleshooting](#troubleshooting)
- [Uninstall](#uninstall)
- [Part of an open wildlife toolkit](#part-of-an-open-wildlife-toolkit)
- [Contributing and governance](#contributing-and-governance)

## Quick start

> **Already on BirdWeather?** If your station uploads to BirdWeather (a PUC, or BirdNET-Pi or BirdNET-Go with BirdWeather enabled), it is already included in Wildlife Network. Do not install the agent as well, or the same detections will be counted twice.

New to all this, or choosing what to build? Start with the step by step guide: https://wlnw.org/contribute

On a Raspberry Pi that already runs BirdNET-Pi or BirdNET-Go:

```bash
curl -fsSL https://wlnw.org/agent/install.sh | bash
```

The installer:

1. finds your BirdNET database,
2. registers a device key for your station (no account needed),
3. writes `/etc/wdx-agent.ini`,
4. checks that it can read the detections and that the server accepts the key, and says plainly what to fix if not,
5. installs and starts a `wdx-agent` systemd service.

**Already have a key** (from BirdEcho or the API)? Let the installer ask for it, so it is not saved in your shell history:

```bash
curl -fsSL https://wlnw.org/agent/install.sh | WDX_KEY_PROMPT=1 bash
```

Paste the key when asked; it is not shown. Or keep the key in a file that only you can read and pass `WDX_KEY_FILE=/path/to/key` instead (the first line is used). `WDX_KEY=<key>` still works, but the key then stays in your shell history.

The BirdEcho app gives you this command with your station's key and device id filled in (`WDX_KEY=... WDX_DEVICE_ID=...`). The device id turns on health reports, so BirdEcho can show whether the station is sending.

**Updating or changing the key.** Run the same command again. It keeps your settings and your key, takes a new key when you pass `WDX_KEY_PROMPT=1` or `WDX_KEY_FILE`, and moves agents that still send to the old `wildnetwork.arunrajiah.com` address to wlnw.org. Once a day the agent checks `https://wlnw.org/agent/VERSION`; when a newer version exists, the log says so (`journalctl -u wdx-agent`), and health reports include it.

Your detections appear on the map within a minute or two. Watch the agent work:

```bash
journalctl -u wdx-agent -f
```

Prefer to read before you run? The installer is [install.sh](install.sh), about 200 lines. You can also do every step by hand, see [Manual install](#manual-install).

## Capture setups

You need two things: something that detects animals, and this agent to share what it finds.

### Acoustic station with BirdNET-Pi

**Hardware:** Raspberry Pi 4B, 5, 3B+ or Zero 2 W, a 32 GB or larger microSD card, a USB microphone or a USB sound card with a lavalier microphone, and a weatherproof box if it lives outside. Power over USB or PoE.

**Software:** install [BirdNET-Pi](https://github.com/Nachtzuster/BirdNET-Pi) following its guide, and set your latitude and longitude in its settings. BirdNET-Pi stores every detection in `~/BirdNET-Pi/scripts/birds.db`.

**Share:** run the quick start command. The agent reads the `detections` table and uses the coordinates stored with each detection.

### Acoustic station with BirdNET-Go

**Hardware:** same as above. BirdNET-Go also runs well on a mini PC or NAS, and can listen to RTSP streams from IP cameras.

**Software:** install [BirdNET-Go](https://github.com/tphakala/birdnet-go). It stores detections in a SQLite file named `birdnet.db` (location depends on how you installed it).

**Share:** run the quick start command. If the installer cannot find the database, tell it where it is:

```bash
curl -fsSL https://wlnw.org/agent/install.sh | WDX_SOURCE=birdnet-go WDX_PATH=/path/to/birdnet.db bash
```

The agent reads both BirdNET-Go datastores: the newer one (`detections` table) and the older one (`notes` table). It checks which one it has at start; for a layout it does not know it logs one warning and sends nothing, so update the agent when BirdNET-Go changes its database. After BirdNET-Go migrates an old database, detections that were already sent keep their ids, so nothing is counted twice. Detections BirdNET-Go marks as unlikely for your location, and non-species labels such as noise, are skipped.

Event times are sent as true UTC instants. The newer datastore stores each detection as a Unix timestamp, so the time zone of the computer or of BirdNET-Go makes no difference. The older `notes` datastore stores the local date and time of BirdNET-Go's container; the agent reads them in this computer's time zone, so keep both on the same zone (BirdNET-Go's installer sets the container's `TZ` from the host). If the zone changes while detections are still waiting to be sent, `notes_zone_before` tells the agent which zone the earlier rows were written in.

### Camera trap with SpeciesNet

**Hardware:** any trail camera. Copy images from the SD card to a computer or Pi, or use a cellular camera that uploads to a folder.

**Software:** classify the images with [SpeciesNet](https://github.com/google/cameratrapai):

```bash
pip install speciesnet
python -m speciesnet.scripts.run_model --folders /data/camtrap/2026-10 --predictions_json /data/camtrap/2026-10/predictions.json
```

**Share:** point the agent at the folder that holds the `predictions.json` files. Camera traps have no GPS in the file the agent reads, so give the location:

```bash
curl -fsSL https://wlnw.org/agent/install.sh | WDX_SOURCE=speciesnet WDX_PATH=/data/camtrap WDX_LAT=11.41 WDX_LON=76.69 bash
```

The agent skips blanks, humans and vehicles, and anything below `min_confidence`. The event time is the image file's modification time, so keep timestamps when copying (`cp -p`, `rsync -t`). One agent serves one location: for several cameras, run one config per camera with its own coordinates.

For sensitive species, raise the rounding (`round_coords = 1` is about 11 km) or do not share that camera.

### Camera trap with MegaDetector and a species classifier

**Software:** [MegaDetector](https://github.com/agentmorris/MegaDetector) finds animals in camera trap images; a species classifier then names them. [AddaxAI](https://addaxdatascience.com/addaxai/) (formerly EcoAssist) runs both and writes the standard MegaDetector batch output file (a JSON with `images`, `detection_categories` and `classification_categories`). Other tools that write that format work too.

**Share:** point the agent at the folder holding the output files and give the camera's location.

```bash
curl -fsSL https://wlnw.org/agent/install.sh | WDX_SOURCE=megadetector WDX_PATH=/data/camtrap WDX_LAT=-1.29 WDX_LON=36.82 bash
```

How the agent treats these files:

- MegaDetector alone only says "animal", so images without a species classification send nothing.
- Only animal boxes with a detection score of at least `min_detection` (default 0.2) count, and only their top classification. Each image gives one event per species, with the best score, if it reaches `min_confidence`.
- Class names must name a taxon: a scientific name (`Vulpes vulpes`), `Common (Scientific)`, `Scientific (Common)`, or a SpeciesNet taxonomy string. For models that use common names only, add a `species_map` CSV (`red fox,Vulpes vulpes`, one per line).
- The time comes from the image's `datetime` field, else from the file name, else the image file's modification time. The animal's box is sent with the event; the image itself is not.
- Images taken at most `sequence_gap_seconds` (default 60) after the previous one are marked as one sequence (WDX 0.5 `group`), so a burst of ten photos of one deer counts once. The same applies to SpeciesNet, and each Frigate event is one sequence. Set `sequence_gap_seconds = 0` to turn this off.

### Home camera with Frigate

**Software:** [Frigate](https://frigate.video) records home and garden cameras and labels what it sees. Its optional bird classification (Settings, Enrichments) names the bird species as a sub label.

**Share:** point the agent at Frigate's address (the internal API port, 5000, or the authenticated port with `api_token` set) and give the camera's location.

```bash
curl -fsSL https://wlnw.org/agent/install.sh | WDX_SOURCE=frigate WDX_PATH=http://frigate.local:5000 WDX_LAT=40.71 WDX_LON=-74.01 bash
```

How the agent treats Frigate events:

- Only finished events are sent, so the final label is used. The first run starts with the last day.
- Frigate's bird sub label is a common name such as `Blue Jay`. The agent turns it into the scientific name with the same label list Frigate uses, downloaded once next to the state file.
- People, vehicles and generic labels (`bird`, `animal`, `dog` and so on unless mapped) are never sent. A sub label that is already a scientific name is used as is.
- Generic labels such as `deer` or `fox` are sent only when your `species_map` CSV says which species lives at your site (`deer,Odocoileus virginianus`).
- Pets: leave `cat` and `dog` out of the map. One agent serves one place; the camera name goes into the event's file name only.

### Bat detector with BatDetect2

**Hardware:** an ultrasonic recorder. An [AudioMoth](https://www.openacousticdevices.info/audiomoth) at a 250 kHz or higher sample rate is the common low cost choice; Song Meter Mini Bat, Pettersson and Batlogger units work the same way. Schedule it from dusk to dawn.

**Software:** [BatDetect2](https://github.com/macaodha/batdetect2) finds and classifies echolocation calls. It writes one result file per recording:

```bash
pip install batdetect2
batdetect2 detect /data/bats/2026-09-30 /data/bats/results 0.3
```

**Share:** point the agent at the results folder and give the detector's location.

```bash
curl -fsSL https://wlnw.org/agent/install.sh | WDX_SOURCE=batdetect2 WDX_PATH=/data/bats/results WDX_LAT=51.51 WDX_LON=-0.13 bash
```

How the agent treats bat data:

- BatDetect2 reports every single call. A bat flying past produces many, so the agent sends **one event per species per recording**, with the highest class probability, and only if at least `min_calls` calls (default 2) pass `min_confidence`. The species of one recording share a bout (WDX 0.5 `group`).
- The recording's start time is read from its file name (`20260930_213000.WAV`). AudioMoth names files in UTC; if your recorder uses local time, set `filename_timezone = local`. Without a time in the name, the file's modification time is used.
- BatDetect2's default model is trained on UK bat species. Elsewhere, use a model trained for your species, or expect wrong names.
- Species level identification of bats from calls is uncertain, particularly within *Myotis*. Consider a higher `min_confidence` (0.8) for bats.

### Any detections table (CSV)

Kaleidoscope, SonoBat, the BTO Acoustic Pipeline and most other tools can export a table of detections. The `csv` source reads any of them: you tell it which columns hold what. Check the names against your own file's header row.

```ini
[agent]
source = csv
path = /data/bats/id.csv
latitude = 40.02
longitude = -75.31
sensor_model = Song Meter Mini Bat
classifier = Kaleidoscope Pro
classifier_version = 5.6

csv_species = AUTO ID
csv_confidence = MATCH RATIO
csv_date = DATE
csv_time = TIME
csv_datetime_format = %Y-%m-%d %H:%M:%S
csv_file = IN FILE
; optional: a two column file (code, scientific name) when the table uses codes such as EPTFUS
csv_species_map = /data/bats/codes.csv
```

| Key | Meaning |
|---|---|
| `csv_species` | Column with the species. Scientific names are best. Required. |
| `csv_datetime`, or `csv_date` + `csv_time` | When. ISO 8601 is read directly; otherwise give `csv_datetime_format`. Required. |
| `csv_datetime_format` | A Python `strptime` format, for example `%d/%m/%Y %H:%M:%S`. |
| `csv_timezone` | `local` (default) or `utc`, for times without an offset. |
| `csv_confidence`, `csv_confidence_scale` | Score column, and `100` if it is a percentage. Without a column, every row counts as 1.0. |
| `csv_common`, `csv_file`, `csv_latitude`, `csv_longitude` | Optional columns. |
| `csv_species_map` | Two column CSV translating codes to scientific names. |
| `csv_delimiter` | `,` by default; `\t` for tab separated files. |
| `sensor_type` | `acoustic-recorder` (default) or `camera-trap`. |
| `system` | What the server records as the source. `other` by default; register your key with the same value. |

Rows marked `NoID`, `Noise` or `Unknown`, rows below `min_confidence`, and rows that cannot be read are skipped. The agent remembers how many rows it has sent, so **only append** to the file: do not re-sort or rewrite it.

### Anything else: write WDX to a file

Frigate, MegaDetector, Animl, a custom model, a notebook: if your tool can append one JSON object per line to a file, the agent can ship it.

```ini
source = ndjson
path = /var/lib/mytool/events.wdx.ndjson
```

Each line must be a valid [WDX 0.1 event](https://github.com/arunrajiah/wildlife-detection-exchange/blob/main/SPEC.md). Minimal example:

```json
{"wdx":"0.1","eventId":"mytool:cam7:000123","eventStart":"2026-10-01T06:12:03+05:30","deployment":{"deploymentId":"cam7","latitude":13.08,"longitude":80.27,"sensorType":"camera-trap"},"detection":{"scientificName":"Panthera pardus","confidence":0.93,"classifier":{"name":"MyModel","version":"1.2"}},"source":{"system":"other"}}
```

Register the key with `"source": "other"` and set `source.system` to `other` in your events.

## Manual install

```bash
sudo mkdir -p /opt/wdx-agent
sudo curl -fsSL https://raw.githubusercontent.com/arunrajiah/wdx-agent/main/wdx_agent.py -o /opt/wdx-agent/wdx_agent.py

# get a device key (shown once)
curl -X POST https://wlnw.org/api/v1/register \
  -H 'content-type: application/json' \
  -d '{"name":"my-garden","source":"birdnet-pi"}'

sudo nano /etc/wdx-agent.ini     # see the reference below
python3 /opt/wdx-agent/wdx_agent.py --config /etc/wdx-agent.ini --dry-run   # prints events, sends nothing
python3 /opt/wdx-agent/wdx_agent.py --config /etc/wdx-agent.ini --once      # sends one batch
```

Then install [wdx-agent.service](wdx-agent.service) into `/etc/systemd/system/`, replace `__USER__` with your user name, and run `sudo systemctl enable --now wdx-agent`.

## Configuration reference

`/etc/wdx-agent.ini`

| Key | Default | Meaning |
|---|---|---|
| `endpoint` | `https://wlnw.org/api/v1/events` | Where events are sent. Any WDX endpoint works. |
| `api_key` | none | Device key from registration. Tied to one `source`. |
| `source` | `birdnet-pi` | `birdnet-pi`, `birdnet-go`, `speciesnet`, `megadetector`, `frigate`, `batdetect2`, `csv` or `ndjson`. |
| `path` | none | Database file, predictions folder, NDJSON file, or for `frigate` the Frigate address. |
| `station_id` | derived from hostname and machine id | Stable id for this device. |
| `station_name` | empty | Optional public label. Leave empty to stay anonymous. |
| `latitude`, `longitude` | empty | Used when the source has no coordinates (always for camera traps). |
| `round_coords` | `2` | Decimals kept. 2 is about 1 km, 1 is about 11 km, 3 is about 110 m. |
| `min_confidence` | `0.7` | Detections below this are never sent. |
| `min_calls` | `2` | `batdetect2` only: calls needed in a recording before a species is reported. |
| `species_map` | empty | `megadetector` and `frigate`: CSV of label to scientific name, for labels that are not scientific names. |
| `min_detection` | `0.2` | `megadetector` only: lowest MegaDetector box score that counts. |
| `sequence_gap_seconds` | `60` | `megadetector` and `speciesnet`: images this close together form one sequence. `0` turns it off. |
| `api_token` | empty | `frigate` only: bearer token for Frigate's authenticated port. |
| `filename_timezone` | `utc` | `batdetect2` only: `utc` or `local`, for the time in recording file names. |
| `notes_zone_before` | empty | BirdNET-Go `notes` datastore only: `<id> <zone>` pairs, comma separated (for example `1520 Etc/UTC`). Rows up to that id were written in that time zone instead of the local one. The Wildlife Network Base sets it when it changes its own time zone. |
| `interval_seconds` | `60` | How often to look for new detections. |
| `media_base_url` | empty | If your clips are publicly reachable, the URL prefix to link them. |
| `license` | CC BY 4.0 | License you grant on the detections you share. |
| `state_file` | `~/.wdx-agent-state.json` | Where the agent remembers what it already sent. |
| `test` | `no` | `yes` marks every event `"test": true`: Wildlife Network keeps them apart and off the public map. For trying a new station. |
| `device_id` | empty | Id from the Wildlife Network device registry. When set, the agent also sends a health report (WDX device status). |
| `status_interval_seconds` | `900` | How often the health report is sent. |
| `status_endpoint` | the `endpoint` with `/events` replaced by `/devices/status` | Where health reports go. |
| `battery_command` | empty | Optional command that prints JSON such as `{"percent": 81, "volts": 13.1, "charging": true}`, for devices with a battery monitor. |

The health report holds free storage, CPU temperature, uptime, detections waiting to be sent, the agent version, and the battery when `battery_command` is set. It contains no detections and no location.

## Privacy

- **Location:** coordinates are rounded on your device, before sending. The server never sees the precise position. Each event also carries the resulting uncertainty in metres.
- **What is sent:** species name, confidence, time, rounded location, classifier name, a file name for the clip or image, and your station id and optional name. No audio, no images, no IP-derived data in the event itself.
- **What is not sent:** recordings and photos stay on your device unless you set `media_base_url` yourself.
- **Your data:** you choose the license (`license` key). The default, CC BY 4.0, lets others use the detections with credit.
- **Sensitive species:** if you record threatened species at a known site, use `round_coords = 1` or do not share.

## How it behaves

- Sends new detections in batches of up to 500.
- The cursor moves forward only after the server accepts a batch. A Pi that was offline for a week sends that week when it reconnects.
- Event ids are stable (`source:station:row`), so sending twice never creates duplicates.
- When the network is down it tries again within a minute, so it catches up soon after the network returns (status report included). When the server answers with an error it retries with a growing delay, up to one hour.
- Once an hour, and right after it reconnects, the log has a summary line: events sent (new and rejected) and status reports sent. The service starts after the network is up (`network-online.target`).
- The database is opened read-only. The agent never writes to BirdNET's files.
- Once a day it asks the server for the current agent version and logs a notice when it is out of date. It never updates itself.
- With `test = yes` every event carries `"test": true`; Wildlife Network keeps those detections apart and off the public map until test mode is switched off.

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `config not found` | Pass `--config /etc/wdx-agent.ini`, or create the file. |
| `no coordinates` | The source rows have no location. Set `latitude` and `longitude`. |
| `server rejected the whole batch` | The key belongs to a different `source`. Register a key for the right one. |
| `401` in the log | `api_key` is wrong or was revoked. |
| `unable to open database file` | Wrong `path`, or the service user cannot read it. Check `User=` in the service file. |
| Nothing is sent | Run with `--dry-run`. If it prints 0 events, everything is below `min_confidence` or already sent. |
| Start over | Stop the service, delete the state file, start again. Duplicates are ignored by the server. |

## Uninstall

```bash
sudo systemctl disable --now wdx-agent
sudo rm -rf /opt/wdx-agent /etc/wdx-agent.ini /etc/systemd/system/wdx-agent.service /var/lib/wdx-agent
sudo systemctl daemon-reload
```

## Part of an open wildlife toolkit

Eight open source projects for listening to, identifying and mapping wildlife. They work together, but you rarely need more than one or two. Start from what you want to do:

| I want to | Use | What it is |
|---|---|---|
| See where birds and wildlife are moving, or download the data | [Wildlife Network](https://github.com/wlnw-org/wildnetwork) | The live map and open data: [wlnw.org](https://wlnw.org) |
| Build a monitoring station from open hardware | [Wildlife Network Base](https://github.com/arunrajiah/wildnetwork-base) | Software and a ready-to-flash SD card image (beta) for the open Wildlife Network station (Raspberry Pi, microphone, solar) |
| Share detections from a BirdNET-Pi, BirdNET-Go, camera trap or bat detector you already have | [wdx-agent](https://github.com/arunrajiah/wdx-agent) (this project) | One small program that sends your station's detections. BirdWeather stations are already included and need nothing |
| Follow your own station on your phone | [BirdEcho](https://github.com/arunrajiah/birdecho) | Android app for BirdNET-Pi, BirdNET-Go and BirdWeather stations |
| Identify a sound you just heard | [WildEcho](https://github.com/arunrajiah/wildecho) | Phone app: record a clip, get ranked species |
| Run your own sound identification server | [wildecho-api](https://github.com/arunrajiah/wildecho-api) | Self-hosted species identification from audio, on CPU, no API keys |
| Check camera trap predictions before you use them | [SpeciesNet Studio](https://github.com/arunrajiah/speciesnet-studio) | Self-hosted review of SpeciesNet results, then send them to Wildlife Network |
| Make your own software or device produce or read detections in a common format | [WDX](https://github.com/arunrajiah/wildlife-detection-exchange) | The open format for one AI wildlife detection; maps to Darwin Core |

**How this one fits.** wdx-agent is the uploader. It runs on the station you already have (and inside every Wildlife Network Base) and sends WDX to Wildlife Network or any other WDX endpoint.

**How they connect:** stations (a Wildlife Network Base, BirdNET-Pi, BirdNET-Go, camera traps) produce detections; wdx-agent sends them in the WDX format, SpeciesNet Studio adds a human check for camera traps, and Wildlife Network maps them. Connected today: wdx-agent, the Wildlife Network Base, SpeciesNet Studio and WildEcho (if you switch sharing on) send to Wildlife Network, BirdEcho shows Wildlife Network arrivals near your station, and WildEcho uses wildecho-api.

## Contributing and governance

New sources are the most useful contribution: Frigate, MegaDetector, Animl, BirdNET-Go v2, and presets for bat software exports. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to add one, [GOVERNANCE.md](GOVERNANCE.md) for how decisions are made, [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md) for reporting vulnerabilities.

## License and credits

Apache License 2.0, see [LICENSE](LICENSE). Made by [Arun Rajiah](https://www.arunrajiah.com).

Built for the work of others: [BirdNET](https://birdnet.cornell.edu) (Cornell Lab of Ornithology and Chemnitz University of Technology), [BirdNET-Pi](https://github.com/Nachtzuster/BirdNET-Pi), [BirdNET-Go](https://github.com/tphakala/birdnet-go), [SpeciesNet](https://github.com/google/cameratrapai) (Google), and [BatDetect2](https://github.com/macaodha/batdetect2) (Mac Aodha et al.).
