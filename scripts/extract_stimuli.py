"""Pull the neuron ID lists out of the authors' figures.ipynb (literals only, nothing is executed)."""
import ast, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WANT = {"neu_sugar", "neu_bitter", "neu_ir94e", "neu_water", "neu_JON_CE", "neu_JON_F", "neu_JON_D_m",
        "neu_sugar_left", "id_mn9", "id_aBN1", "id_DN1_1", "id_DN2_l", "three_inhibitory"}
out = {}
nb = json.loads((ROOT / "vendor/Drosophila_brain_model/figures.ipynb").read_text())
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    for node in ast.parse("".join(cell["source"])).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) in WANT:
            name, val = node.targets[0].id, ast.literal_eval(node.value)
            assert out.get(name, val) == val, f"{name} is defined twice with different values"
            out[name] = val
assert set(out) == WANT, WANT - set(out)
# FlyWire IDs are larger than 2**53, so store them as strings to survive JavaScript and spreadsheets.
txt = {k: [str(i) for i in v] if isinstance(v, list) else str(v) for k, v in out.items()}
(ROOT / "config/stimuli.json").write_text(json.dumps(txt, indent=1) + "\n")
print({k: len(v) if isinstance(v, list) else v for k, v in out.items()})
