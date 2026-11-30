# A08 – ChEMBL compound search (Flask)

## Description
A small Flask web application. The user enters a chemical structure as a SMILES
string into a form in the web browser. The server converts the SMILES to a standard
InChIKey using RDKit and looks the compound up in the ChEMBL REST API
(https://www.ebi.ac.uk/chembl/api/data) using the `requests` package. Several
ChEMBL endpoints are tried one after another (filter by InChIKey, direct lookup by
InChIKey, full-text search, filter by SMILES), because some of them can fail
independently of the others. The **first** matching compound is taken, the relevant
data are extracted from the JSON response and shown in a table: ChEMBL ID (with a
link to the ChEMBL compound report card), name, molecule type, max phase, canonical
SMILES, InChI, InChIKey, molecular formula, molecular weight, AlogP, H-bond
acceptors/donors, polar surface area, rotatable bonds, aromatic rings, heavy atoms,
rule-of-five violations and synonyms. The page contains the form again, so a new
search can be started immediately. If the SMILES is invalid, nothing is found or the
ChEMBL query fails, an error message is displayed.


## Files
- `app.py` – the Flask application
- `templates/index.html` – HTML template of the web page
- `requirements.txt` – Python packages (`flask`, `requests`, `rdkit`)
- `README.md` – this file

## Cloning the repository
```
git clone git@github.com:radek-jisa/ci2.git
cd ci2/A08
```

## Creating a virtual environment
Windows (PowerShell):
```
python -m venv venv
venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Running the application
```
python app.py
```
Optionally, a port can be given as the first argument (default 5000):
`python app.py 8080`. After the start, the web page opens automatically in the
default web browser; if it does not, open http://127.0.0.1:5000/ manually.
An internet connection is required. The server is stopped with Ctrl+C.

## Using the web page
1. Type a SMILES string into the field, e.g. `OC(=O)c1ccc(cc1)C(O)=O`
   (terephthalic acid), and press **Search**.
2. The information about the first compound found in ChEMBL appears below the form.
3. To search for another compound, enter a new SMILES into the form and submit it again.

## Example output – terephthalic acid (compound no. 5)
Input SMILES: `OC(=O)c1ccc(cc1)C(O)=O`

```
<PASTE THE TEXT CONTENT OF THE WEB PAGE HERE>
```