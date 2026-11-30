import sys
import threading
import webbrowser

import requests
from flask import Flask, render_template, request
from rdkit import Chem

BASE_URL = "https://www.ebi.ac.uk/chembl/api/data"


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
    """Return the first ChEMBL molecule matching the SMILES, or None.

    Several ChEMBL endpoints are tried one after another, because some
    of them may fail (HTTP 500) independently of the others.
    """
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
        # full-text search with the InChIKey as the query
        molecules = _get_json(
            f"{BASE_URL}/molecule/search.json", {"q": key, "limit": 5}
        ).get("molecules", [])
        # keep only the molecule whose InChIKey really matches
        return [
            m for m in molecules
            if (m.get("molecule_structures") or {}).get("standard_inchi_key") == key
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

    if all(e.endswith("no result") for e in errors):
        return None
    raise RuntimeError(" | ".join(errors))


def extract_info(mol):
    """Convert a raw ChEMBL record into a flat dict for the template."""
    structs = mol.get("molecule_structures") or {}
    props = mol.get("molecule_properties") or {}
    synonyms = sorted({
        s["molecule_synonym"]
        for s in (mol.get("molecule_synonyms") or [])
        if s.get("molecule_synonym")
    })
    return {
        "id": mol.get("molecule_chembl_id"),
        "name": mol.get("pref_name"),
        "type": mol.get("molecule_type"),
        "max_phase": mol.get("max_phase"),
        "smiles": structs.get("canonical_smiles"),
        "inchi": structs.get("standard_inchi"),
        "inchikey": structs.get("standard_inchi_key"),
        "formula": props.get("full_molformula"),
        "mwt": props.get("full_mwt"),
        "alogp": props.get("alogp"),
        "hba": props.get("hba"),
        "hbd": props.get("hbd"),
        "psa": props.get("psa"),
        "rtb": props.get("rtb"),
        "aromatic_rings": props.get("aromatic_rings"),
        "heavy_atoms": props.get("heavy_atoms"),
        "ro5": props.get("num_ro5_violations"),
        "synonyms": synonyms,
    }


def create_app():
    app = Flask(__name__)

    @app.route("/", methods=["GET", "POST"])
    def index():
        smiles, compound, error = "", None, None
        if request.method == "POST":
            smiles = request.form.get("smiles", "").strip()
            if smiles:
                try:
                    mol = search_chembl(smiles)
                    if mol is None:
                        error = "No compound found in ChEMBL for this SMILES."
                    else:
                        compound = extract_info(mol)
                except Exception as exc:
                    error = f"ChEMBL query failed: {exc}"
        return render_template("index.html", smiles=smiles, c=compound, error=error)

    return app


def main(argv):
    port = int(argv[1]) if len(argv) > 1 else 5000
    url = f"http://127.0.0.1:{port}/"
    # open the default web browser shortly after the server starts
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    create_app().run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main(sys.argv)