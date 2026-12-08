# A10 – Playwright tests for the ChEMBL compound search

## Description

A10 contains the A09 chemistry web application and Playwright browser tests.
The tests enter a SMILES string, submit the search, check the ChEMBL data, and
verify that the generated molecule image is returned and displayed. They also
check how the application handles invalid SMILES.

This setup runs the Flask application and chemistry tools in Fedora WSL, and
runs the browser tests from Windows Command Prompt (`cmd.exe`) using Microsoft
Edge installed with Windows 11. It does not require PowerShell or a separate
browser download.

## Clone the repository

Open **Command Prompt** and clone the repository to the Desktop:

```cmd
cd /d "%USERPROFILE%\Desktop"
git clone https://github.com/radek-jisa/ci2.git
cd ci2\A10
```

The same repository is accessible from Fedora WSL at
`/mnt/c/Users/<Windows-username>/Desktop/ci2`.

## Install and configure Fedora WSL

Open the Fedora WSL terminal and install the required system applications:

```bash
sudo dnf install -y git python3 openbabel povray
```

Change to A10 in the repository cloned to the Windows Desktop. This command
gets the Windows account name automatically, so no personal path needs to be
entered:

```bash
WINUSER="$(cmd.exe /c 'echo %USERNAME%' | tr -d '\r')"
cd "/mnt/c/Users/$WINUSER/Desktop/ci2/A10"
```

Create a Python virtual environment and install the application requirements:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The application reuses `babel_povray3.inc` from A07, so keep the assignment
folders together in the cloned repository.

## Run the application

In Fedora WSL, from `ci2/A10`, start the Flask server:

```bash
source .venv/bin/activate
python app.py
```

Leave the server running. The application is available at
[http://127.0.0.1:5000/](http://127.0.0.1:5000/).

## Run the Playwright tests

Open **Command Prompt** (`cmd.exe`), leaving the Flask server running in
Fedora WSL. Create a Windows virtual environment and install the requirements:

```cmd
cd /d "%USERPROFILE%\Desktop\ci2\A10"
python -m venv .venv-win
call .venv-win\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
set "BASE_URL=http://127.0.0.1:5000"
set "PLAYWRIGHT_CHANNEL=msedge"
python -m pytest
```

The tests connect to the Fedora WSL server through `127.0.0.1` and query the
live ChEMBL service. They verify the submitted SMILES, returned compound
properties, and generated PNG. Stop the Flask server with Ctrl+C when finished.

## Optional: record browser actions with Codegen

Codegen is only needed to record or change browser interactions; it is not
needed for normal test runs. With the Flask server running, open **Command
Prompt** and run:

```cmd
cd /d "%USERPROFILE%\Desktop\ci2\A10"
call .venv-win\Scripts\activate.bat
set "BASE_URL=http://127.0.0.1:5000"
set "PLAYWRIGHT_CHANNEL=msedge"
python -m playwright codegen --channel=msedge --target python http://127.0.0.1:5000/
```

Codegen opens the application in Edge and displays Python code for the actions
you perform. The navigation, SMILES entry, and Search click are represented in
`tests/test_web.py`, along with assertions for the API response, displayed
properties, and rendered image.
