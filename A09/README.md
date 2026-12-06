# A09 – AJAX ChEMBL compound search with a 3D image

## Description

This Flask application has one browser page. Entering a SMILES string submits a
JavaScript `fetch` request to the server's `/api/search` endpoint without
navigation. The server validates the structure, looks it up in the ChEMBL REST
API, generates a 3D POV-Ray scene with Open Babel, renders a PNG with POV-Ray,
and returns the compound properties and image URL as JSON. JavaScript updates
the current page with the returned data and image.

The application requires an internet connection and the command-line programs
`obabel` and POV-Ray. It reuses the `babel_povray3.inc` rendering include from
the repository's A07 folder. Generated images are stored in `static/` while
the server is running.

## Prerequisites

### Windows

The recommended option is to run the application inside **WSL 2**.
Install WSL if needed from an administrator PowerShell window:

```powershell
wsl --install -d Ubuntu
```

Restart if requested, open the Linux terminal, and run the Linux commands
below. Install the system packages inside WSL, not as Windows executables.

## Clone and configure

Run these commands in Linux or the WSL Ubuntu terminal:

```bash
sudo apt update
sudo apt install -y git python3 python3-venv openbabel povray
git clone https://github.com/radek-jisa/ci2.git
cd ci2/A09
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If POV-Ray reports that `~/.povray/3.7/povray.conf` is missing but continues
rendering, this is a configuration warning. The generated POV-Ray scene is
rendered directly; no separate scene file or camera is added.

## Run

```bash
python app.py
```

Open [http://127.0.0.1:5000/](http://127.0.0.1:5000/) in a browser if it does
not open automatically. To use another port, pass it as the first argument,
for example `python app.py 8080`. Stop the server with Ctrl+C.

## Verify

Enter this SMILES for terephthalic acid:

```text
OC(=O)c1ccc(cc1)C(O)=O
```

Press **Search**. The ChEMBL properties and a rendered 3D molecule image appear
on the same page. The browser request can also be checked from a terminal while
the server is running:

```bash
curl -X POST http://127.0.0.1:5000/api/search \
  -H 'Content-Type: application/json' \
  -d '{"smiles":"OC(=O)c1ccc(cc1)C(O)=O"}'
```
