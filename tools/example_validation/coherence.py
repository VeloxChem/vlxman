"""Static, fail-closed coherence checks for the curated example inputs."""

from __future__ import annotations

import ast
import math
import re
from pathlib import Path
from typing import Any


HARTREE_IN_EV = 27.211386245988
MOLECULE_READERS = {"read_xyz_string", "from_xyz_string"}
METHOD_KEYS = {
    "xcfun", "dispersion", "electric_field", "solvation_model", "cpcm_epsilon",
    "smd_solvent", "potfile", "pressure", "pressure_units", "ri_coulomb",
}
# print_level only changes printed output; vlx main.py sets it to 2 for .inp runs.
IGNORED_ATTRIBUTES = {"filename", "print_level"}
DEFAULTS: dict[str, Any] = {
    "xcfun": "hf", "dispersion": False, "ri_coulomb": False,
    "electric_field": [0.0, 0.0, 0.0], "damping": 0.0045563,
    "do_ir": True, "do_raman": False, "do_resonance_raman": False,
    "number_layers": 4, "density": 1.0, "transition": False, "irc": False,
}
TASKS = {
    "ScfRestrictedDriver": "scf", "ScfUnrestrictedDriver": "uscf",
    "ScfRestrictedOpenDriver": "roscf", "OptimizationDriver": "optimize",
    "VibrationalAnalysis": "vibrational", "EspChargesDriver": "esp_charges",
    "RespChargesDriver": "resp_charges", "PEForceFieldGenerator": "loprop",
    "XPSDriver": "xps",
}


def key(value: str) -> str:
    return "_".join(value.strip().lower().split())


def normalize(value: Any) -> Any:
    if isinstance(value, str):
        value = value.strip().lower()
        if value in {"yes", "true"}:
            return True
        if value in {"no", "false"}:
            return False
        return value
    if isinstance(value, (list, tuple)):
        return [normalize(item) for item in value]
    return value


def equivalent(left: Any, right: Any) -> bool:
    left, right = normalize(left), normalize(right)
    if isinstance(left, (list, tuple)) and isinstance(right, (list, tuple)):
        return len(left) == len(right) and all(equivalent(a, b) for a, b in zip(left, right))
    if isinstance(left, (float, int)) and isinstance(right, (float, int)):
        return math.isclose(left, right, rel_tol=0, abs_tol=1e-8)
    return left == right


def sequence(start: float, stop: float, step: float, inclusive: bool) -> list[float]:
    if step <= 0 or stop < start:
        raise ValueError("Unsupported frequency range")
    limit = stop + (0.01 * step if inclusive else 0)
    count = math.ceil((limit - start) / step)
    return [start + index * step for index in range(count)]


def literal(node: ast.AST, constants: dict[str, Any]) -> Any:
    if isinstance(node, ast.Name) and node.id in constants:
        return constants[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr == "arange" and isinstance(node.func.value, ast.Name) and node.func.value.id == "np":
            args = [literal(arg, constants) for arg in node.args]
            if len(args) != 3 or node.keywords:
                raise ValueError("Only explicit three-argument np.arange is supported")
            return sequence(*args, inclusive=False)
        if node.func.attr == "hartree_in_ev" and not node.args:
            return HARTREE_IN_EV
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return literal(node.left, constants) / literal(node.right, constants)
    return ast.literal_eval(node)


def xyz_rows(text: str, header: bool) -> list[list[Any]]:
    lines = text.strip().splitlines()
    if header:
        count = int(lines[0])
        lines = lines[2:]
        if len(lines) != count:
            raise ValueError("XYZ atom count does not match geometry")
    rows = []
    for line in lines:
        fields = line.split()
        if len(fields) != 4:
            raise ValueError(f"Invalid XYZ coordinate: {line}")
        rows.append([fields[0].lower(), *map(float, fields[1:])])
    return rows


def python_profile(path: Path) -> dict[str, Any]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    constants: dict[str, Any] = {}
    drivers: dict[str, str] = {}
    settings: dict[str, Any] = {}
    profile: dict[str, Any] = {"charge": 0, "multiplicity": 1, "xcfun": "hf"}
    task = "scf"
    response_type = ""
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name):
                try:
                    constants[target.id] = literal(node.value, constants)
                except (ValueError, TypeError, KeyError):
                    pass
                if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute):
                    call = node.value
                    name = call.func.attr
                    if name in MOLECULE_READERS:
                        profile["geometry"] = xyz_rows(literal(call.args[0], constants), True)
                    elif name == "read" and isinstance(call.func.value, ast.Attribute) and call.func.value.attr == "MolecularBasis":
                        profile["basis"] = literal(call.args[1], constants)
                    elif name in TASKS or name.endswith(("Driver", "Solver", "Response")) or name == "ComplexResponse":
                        drivers[target.id] = name
                        task = TASKS.get(name, "response")
                        if name in {"LinearResponseEigenSolver", "ExcitedStateMomentDriver"}:
                            response_type = "eigen"
            elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
                if target.value.id not in drivers or target.attr in IGNORED_ATTRIBUTES:
                    continue
                settings[key(target.attr)] = literal(node.value, constants)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            if isinstance(call.func, ast.Attribute):
                name = call.func.attr
                if name in {"set_charge", "set_multiplicity"}:
                    profile[name.removeprefix("set_")] = literal(call.args[0], constants)
                if name == "update_settings" and isinstance(call.func.value, ast.Name) and call.func.value.id in drivers:
                    settings.update({key(k): v for k, v in literal(call.args[0], constants).items()})
    profile.update(settings)
    profile["task"] = task
    if response_type:
        profile.setdefault("property", "absorption")
    classes = set(drivers.values())
    if "TpaTransitionDriver" in classes:
        profile["property"] = "tpa_transition"
    if "TpaDriver" in classes:
        profile["property"] = "tpa"
    if "C6Driver" in classes:
        profile["property"] = "c6"
    if "RixsDriver" in classes:
        profile["property"] = "rixs"
    if "FirstOrderPropertyDriver" in classes:
        if profile.get("property") != "electric dipole moment":
            raise ValueError("Unverified first-order observable")
        profile.pop("property")
        profile["task"] = "scf"
    if path.stem == "alanine-ecd" and "LinearResponseEigenSolver" in classes:
        profile["property"] = "ecd"
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "compute":
            for keyword in node.keywords:
                if keyword.arg == "element":
                    profile["element"] = literal(keyword.value, constants)
    if path.stem == "pro-resp-bw":
        paths = [
            call.args[0].value for call in ast.walk(tree)
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
            and call.func.attr == "with_name" and call.args
            and isinstance(call.args[0], ast.Constant)
        ]
        if paths != ["all_conformers.xyz"]:
            raise ValueError("Boltzmann RESP must use the frozen all_conformers.xyz")
        profile["xyz_file"] = "all_conformers.xyz"
        profile["basis"] = "6-31g*"
    if "ScfUnrestrictedDriver" in classes and task == "scf":
        profile["task"] = "uscf"
    return profile


def inp_profile(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"charge": 0, "multiplicity": 1, "xcfun": "hf"}
    block = ""
    multiline = ""
    coordinates: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = re.split(r"[#!]", raw, maxsplit=1)[0].strip()
        if not line:
            continue
        if line.startswith("@"):
            block = key(line[1:])
            multiline = ""
            continue
        if ":" not in line:
            if multiline == "xyz":
                coordinates.append(line)
            elif multiline == "constraints":
                result.setdefault("constraints", []).append(line)
            else:
                raise ValueError(f"Unrecognized input line in {path.name}: {line}")
            continue
        name, value = line.split(":", 1)
        name, value = key(name), value.strip()
        if not value:
            multiline = name
            continue
        multiline = ""
        if name in {"frequencies", "photon_energy", "electric_field"}:
            match = re.fullmatch(r"([\d.]+)\s*-\s*([\d.]+)\s*\(([\d.]+)\)", value)
            result[name] = sequence(*map(float, match.groups()), inclusive=True) if match else [float(v) for v in value.split(",")]
        elif name == "element":
            result[name] = [v.strip() for v in value.split(",")]
        else:
            try:
                result[name] = float(value)
            except ValueError:
                result[name] = key(value) if name in {"task", "property"} else value
    if coordinates:
        result["geometry"] = xyz_rows("\n".join(coordinates), False)
    if "property" in result:
        result["property"] = result["property"].replace("_(cpp)", "")
    return result


def audit_pair(python_path: Path, inp_path: Path) -> list[str]:
    left, right = python_profile(python_path), inp_profile(inp_path)
    issues = []
    ignored = {"filename", "xyz", "initial_state", "final_state"}
    for name in sorted(set(left) | set(right)):
        if name in ignored:
            continue
        a, b = left.get(name, DEFAULTS.get(name)), right.get(name, DEFAULTS.get(name))
        if name == "photon_energy" and isinstance(a, (int, float)):
            a = [a]
        if name == "constraints":
            a = [" ".join(v.split()) for v in (a or [])]
            b = [" ".join(v.split()) for v in (b or [])]
        if not equivalent(a, b):
            issues.append(f"{name}: Python={a!r}; inp={b!r}")
    return issues


def validate_cases(cases: list[Any], input_dir: Path) -> None:
    issues = []
    for case in cases:
        if not case.python_file or not case.inp_file:
            continue
        try:
            differences = audit_pair(input_dir / case.python_file, input_dir / case.inp_file)
        except (ValueError, TypeError, KeyError, SyntaxError, OSError) as error:
            differences = [f"Cannot verify inputs statically: {error}"]
        issues.extend(f"{case.case_id}: {difference}" for difference in differences)
    if issues:
        raise ValueError("Input coherence preflight failed:\n" + "\n".join(issues))
