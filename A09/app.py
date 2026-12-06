import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template, request, url_for
from rdkit import Chem
from werkzeug.exceptions import BadRequest

BASE_URL = "https://www.ebi.ac.uk/chembl/api/data"
APP_DIR = Path(__file__).resolve().parent
POV_INCLUDE = APP_DIR.parent / "A07" / "babel_povray3.inc"
STATIC_DIR = APP_DIR / "static"


def _get_json(url, params=None):
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def smiles_to_inchikey(smiles):
    """Convert SMILES to a standard InChIKey using RDKit (None if invalid)."""
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    return Chem.MolToInchiKey(mol)


def search_chembl(smiles):
    """Return the first ChEMBL molecule matching the SMILES, or None."""
    key = smiles_to_inchikey(smiles)
    if key is None:
        raise ValueError("Invalid SMILES.")

    def by_inchikey_filter():
        return _get_json(
            f"{BASE_URL}/molecule.json",
            {"molecule_structures__standard_inchi_key": key, "limit": 1},
        ).get("molecules", [])

    def by_inchikey_lookup():
        return [_get_json(f"{BASE_URL}/molecule/{key}.json")]

    def by_text_search():
        molecules = _get_json(
            f"{BASE_URL}/molecule/search.json", {"q": key, "limit": 5}
        ).get("molecules", [])
        return [
            molecule for molecule in molecules
            if (molecule.get("molecule_structures") or {}).get(
                "standard_inchi_key"
            ) == key
        ]

    def by_smiles_flexmatch():
        return _get_json(
            f"{BASE_URL}/molecule.json",
            {"molecule_structures__canonical_smiles__flexmatch": smiles, "limit": 1},
        ).get("molecules", [])

    attempts = [
        ("InChIKey filter", by_inchikey_filter),
        ("InChIKey lookup", by_inchikey_lookup),
        ("text search", by_text_search),
        ("SMILES flexmatch", by_smiles_flexmatch),
    ]
    errors = []
    for name, attempt in attempts:
        try:
            molecules = attempt()
            if molecules:
                return molecules[0]
            errors.append(f"{name}: no result")
        except requests.RequestException as exc:
            errors.append(f"{name}: {exc}")

    if all(error.endswith("no result") for error in errors):
        return None
    raise RuntimeError(" | ".join(errors))


def extract_info(molecule):
    """Convert a raw ChEMBL record into a flat dict for the browser."""
    structures = molecule.get("molecule_structures") or {}
    properties = molecule.get("molecule_properties") or {}
    synonyms = sorted({
        synonym["molecule_synonym"]
        for synonym in (molecule.get("molecule_synonyms") or [])
        if synonym.get("molecule_synonym")
    })
    return {
        "id": molecule.get("molecule_chembl_id"),
        "name": molecule.get("pref_name"),
        "type": molecule.get("molecule_type"),
        "max_phase": molecule.get("max_phase"),
        "smiles": structures.get("canonical_smiles"),
        "inchi": structures.get("standard_inchi"),
        "inchikey": structures.get("standard_inchi_key"),
        "formula": properties.get("full_molformula"),
        "mwt": properties.get("full_mwt"),
        "alogp": properties.get("alogp"),
        "hba": properties.get("hba"),
        "hbd": properties.get("hbd"),
        "psa": properties.get("psa"),
        "rtb": properties.get("rtb"),
        "aromatic_rings": properties.get("aromatic_rings"),
        "heavy_atoms": properties.get("heavy_atoms"),
        "ro5": properties.get("num_ro5_violations"),
        "synonyms": synonyms,
    }


def _run_command(command, cwd, input_text=None):
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            input=input_text,
            capture_output=True,
            check=True,
            text=True,
            timeout=120,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(f"Required command not found: {command[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{command[0]} timed out while creating the image.") from exc
    except subprocess.CalledProcessError as exc:
        details = exc.stderr.strip() or exc.stdout.strip() or str(exc)
        raise RuntimeError(f"{command[0]} failed: {details}") from exc
    return result


def create_molecule_image(smiles):
    """Render a SMILES molecule with Open Babel and POV-Ray."""
    if shutil.which("obabel") is None:
        raise RuntimeError(
            "Open Babel command 'obabel' was not found in PATH."
        )

    povray = shutil.which("povray")
    povray_command = []
    if os.name == "nt":
        povray = (
            shutil.which("pvengine64.exe")
            or shutil.which("pvengine.exe")
            or povray
        )
        if povray and Path(povray).name.casefold().startswith("pvengine"):
            povray_command.append("/EXIT")
    if povray is None:
        raise RuntimeError(
            "POV-Ray was not found in PATH. On Windows, add the folder containing "
            "pvengine64.exe to PATH, or run this application in WSL with povray installed."
        )
    povray_command.insert(0, povray)

    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    image_name = f"molecule_{hashlib.sha256(smiles.encode('utf-8')).hexdigest()}.png"
    image_path = STATIC_DIR / image_name

    with tempfile.TemporaryDirectory(prefix="render-", dir=STATIC_DIR) as work_dir:
        work_path = Path(work_dir)
        shutil.copy2(POV_INCLUDE, work_path)
        pov_file = work_path / "molecule.pov"
        rendered_file = work_path / "molecule.png"

        _run_command(
            ["obabel", "-ismi", "-O", str(pov_file), "--gen3D"],
            cwd=work_path,
            input_text=f"{smiles}\n",
        )
        _run_command(
            povray_command + [
                f"+I{pov_file}",
                f"+O{rendered_file}",
                "+W1000",
                "+H800",
                "+A0.3",
                "-D",
            ],
            cwd=work_path,
        )
        if not rendered_file.is_file():
            raise RuntimeError("POV-Ray completed without creating the molecule image.")
        os.replace(rendered_file, image_path)

    return image_name


def create_app():
    app = Flask(__name__)

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/search", methods=["POST"])
    def api_search():
        if not request.is_json:
            return jsonify(error="Content-Type must be application/json."), 415
        try:
            data = request.get_json()
        except BadRequest:
            return jsonify(error="Request body must contain valid JSON."), 400

        if not isinstance(data, dict):
            return jsonify(error="Expected a JSON object containing a SMILES string."), 400

        smiles = data.get("smiles")
        if not isinstance(smiles, str) or not smiles.strip():
            return jsonify(error="Enter a SMILES string."), 400
        smiles = smiles.strip()

        try:
            molecule = search_chembl(smiles)
            if molecule is None:
                return jsonify(error="No compound found in ChEMBL for this SMILES."), 404
            compound = extract_info(molecule)
            image_name = create_molecule_image(smiles)
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        except (RuntimeError, requests.RequestException) as exc:
            return jsonify(error=f"Compound search or image generation failed: {exc}"), 502

        return jsonify(
            compound=compound,
            image_url=url_for("static", filename=image_name),
        )

    return app


def main(argv):
    port = int(argv[1]) if len(argv) > 1 else 5000
    url = f"http://127.0.0.1:{port}/"
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    create_app().run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main(sys.argv)
