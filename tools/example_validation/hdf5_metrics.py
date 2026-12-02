"""Read selected, known VeloxChem result datasets without using checkpoints."""

from __future__ import annotations

import math
from pathlib import Path

import h5py
import numpy as np


# Comparison families; the console applies one tolerance per family.
FAMILIES = (
    "system", "settings", "energy", "orbital", "excitation", "response",
    "spectroscopy", "vibration", "geometry", "property", "convergence",
)

SCALARS = {
    "scf/scf_energy": ("total_energy", "a.u.", "energy"),
    "nuclear_repulsion": ("nuclear_repulsion_energy", "a.u.", "energy"),
    "molecular_charge": ("molecular_charge", "e", "system"),
    "spin_multiplicity": ("spin_multiplicity", "dimensionless", "system"),
    "number_of_atoms": ("number_of_atoms", "dimensionless", "system"),
    "number_of_alpha_electrons": ("number_of_alpha_electrons", "dimensionless", "system"),
    "number_of_beta_electrons": ("number_of_beta_electrons", "dimensionless", "system"),
    "rsp/c6": ("c6_coefficient", "a.u.", "response"),
    "scf/E_emb": ("embedding_energy", "a.u.", "energy"),
    "vib/gibbs_free_energy": ("gibbs_free_energy", "a.u.", "energy"),
    "opt/ts_index": ("irc_ts_index", "dimensionless", "geometry"),
}
LABELS = {
    "basis_set": ("basis_set", "system"),
    "dft_func_label": ("method", "system"),
    "scf/scf_type": ("scf_type", "system"),
}
# name, units, state prefix, family, phase_arbitrary
VECTORS = {
    "rsp/eigenvalues": ("excitation_energy", "a.u.", "S", "excitation", False),
    "rsp/oscillator_strengths": ("oscillator_strength", "dimensionless", "S", "excitation", False),
    "rsp/rotatory_strengths": ("rotatory_strength", "a.u.", "S", "excitation", False),
    "vib/vib_frequencies": ("vibrational_frequency", "cm^-1", "mode", "vibration", False),
    "vib/ir_intensities": ("ir_intensity", "km/mol", "mode", "vibration", False),
    "vib/reduced_masses": ("reduced_mass", "amu", "mode", "vibration", False),
    "vib/force_constants": ("force_constant", "mdyne/angstrom", "mode", "vibration", False),
    "esp/esp_charges": ("esp_charge", "e", "atom", "property", False),
    "resp/resp_charges": ("resp_charge", "e", "atom", "property", False),
    "rsp/frequencies": ("response_frequency", "a.u.", "point", "response", False),
    "rsp/delta-epsilon": ("ecd_delta_epsilon", "L/(mol cm)", "point", "spectroscopy", False),
    "rsp/optical-rotation": ("optical_rotation", "deg/(dm g/cm^3)", "point", "spectroscopy", False),
    "rsp/sigma": ("absorption_cross_section", "a.u.", "point", "spectroscopy", False),
    "rsp/core_eigenvalues": ("core_excitation_energy", "a.u.", "S", "spectroscopy", False),
    "rsp/core_osc_strengths": ("core_oscillator_strength", "dimensionless", "S", "spectroscopy", False),
    "rsp/photon_energies": ("rixs_photon_energy", "a.u.", "photon", "spectroscopy", False),
    "rsp/elastic_cross_sections": ("rixs_elastic_cross_section", "a.u.", "photon", "spectroscopy", False),
    "rsp/tpa_strengths/linear": ("tpa_strength_linear", "a.u.", "S", "spectroscopy", False),
    "rsp/tpa_strengths/circular": ("tpa_strength_circular", "a.u.", "S", "spectroscopy", False),
    "opt/opt_energies": ("optimization_path_energy", "a.u.", "step", "geometry", False),
    "opt/scan_energies": ("scan_energy", "a.u.", "point", "geometry", False),
    "opt/irc_energies": ("irc_energy", "a.u.", "point", "geometry", False),
}
# State x 3 Cartesian components; transition moments carry an arbitrary per-state sign.
STATE_VECTORS = {
    "rsp/electric_transition_dipoles": ("electric_transition_dipole", "a.u.", "excitation", True),
    "rsp/magnetic_transition_dipoles": ("magnetic_transition_dipole", "a.u.", "excitation", True),
    "rsp/velocity_transition_dipoles": ("velocity_transition_dipole", "a.u.", "excitation", True),
    "rsp/elec_trans_dipoles": ("electric_transition_dipole", "a.u.", "excitation", True),
    "rsp/excited_state_dipole_moments": ("excited_state_dipole", "a.u.", "property", False),
}
# Final state x photon matrices from RIXS.
RIXS_MATRICES = {
    "rsp/emission_energies": ("rixs_emission_energy", "a.u."),
    "rsp/energy_losses": ("rixs_energy_loss", "a.u."),
    "rsp/cross_sections": ("rixs_cross_section", "a.u."),
}
# Scalars and labels of these groups not listed above are compared as input settings.
SETTINGS_GROUPS = ("scf", "rsp", "vib", "opt")
SETTINGS_EXCLUDED = {
    "scf/restart", "scf/filename", "scf/scf_energy", "scf/scf_type", "scf/E_emb",
    "rsp/c6", "vib/gibbs_free_energy", "vib/free_energy_summary",
    "vib/molecule_xyz_string", "opt/final_geometry", "opt/ts_index",
}
ORBITAL_WINDOW = 3


def _text(value: object) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8")
    if isinstance(value, np.generic):
        return str(value.item())
    return str(value)


def decode(obj: h5py.Group | h5py.Dataset) -> object:
    """Decode VeloxChem's generic HDF5 storage of dicts, lists and tuples."""
    if isinstance(obj, h5py.Dataset):
        value = obj[()]
        if isinstance(value, bytes):
            return value.decode("utf-8")
        if isinstance(value, np.ndarray) and value.dtype.kind == "O":
            return [_text(item) for item in value.ravel()]
        return value
    kind = _text(obj.attrs.get("value_type", ""))
    if kind in ("list", "tuple"):
        items = [decode(obj[str(index)]) for index in range(int(obj.attrs["length"]))]
        return tuple(items) if kind == "tuple" else items
    if kind == "dict_entry":
        return decode(obj["__key__"]), decode(obj["__value__"])
    if kind == "dict" and _text(obj.attrs.get("dict_storage", "")) == "entries":
        return [decode(obj[str(index)]) for index in range(int(obj.attrs["length"]))]
    return {name: decode(obj[name]) for name in obj}


def _key_label(key: object) -> str:
    if isinstance(key, (tuple, list)):
        return ",".join(_key_label(part) for part in key)
    if isinstance(key, (float, np.floating)):
        return format(float(key), ".6f")
    return _text(key)


def extract_hdf5_metrics(path: Path) -> list[dict[str, str]]:
    metrics: list[dict[str, str]] = []

    def add(name: str, value: object, units: str, dataset: str, state: str = "",
            family: str = "", phase_arbitrary: bool = False) -> None:
        if units != "label":
            number = float(value)
            if not math.isfinite(number):
                raise ValueError(f"{path.name}:{dataset}: non-finite value")
            value = format(number, ".17g")
        metrics.append({
            "metric_name": name, "value": str(value), "units": units,
            "state": state, "occurrence": "1", "source_dataset": dataset,
            "source_kind": "hdf5", "result_scope": "saved_result",
            "metric_family": family, "phase_arbitrary": "true" if phase_arbitrary else "",
        })

    def add_number(name: str, value: object, units: str, dataset: str, state: str,
                   family: str, phase_arbitrary: bool = False) -> None:
        number = complex(value)
        if isinstance(value, (complex, np.complexfloating)):
            add(f"{name}_real", number.real, units, dataset, state, family, phase_arbitrary)
            add(f"{name}_imag", number.imag, units, dataset, state, family, phase_arbitrary)
        else:
            add(name, number.real, units, dataset, state, family, phase_arbitrary)

    def warn(dataset: str, message: str) -> None:
        metrics.append({
            "metric_name": "extraction_warning", "value": f"{dataset}: {message}",
            "metric_status": "unsupported_hdf5_layout", "source_dataset": dataset,
            "source_kind": "hdf5", "state": "", "units": "", "occurrence": "1",
            "result_scope": "saved_result", "metric_family": "", "phase_arbitrary": "",
        })

    with h5py.File(path, "r") as handle:
        def data(dataset: str) -> np.ndarray:
            obj = handle[dataset]
            if not isinstance(obj, h5py.Dataset):
                raise ValueError(f"{path.name}:{dataset}: expected a dataset")
            return np.asarray(obj[()])

        def optional(dataset: str) -> np.ndarray | None:
            if dataset not in handle:
                return None
            if not isinstance(handle[dataset], h5py.Dataset):
                warn(dataset, "expected a dataset")
                return None
            return np.asarray(handle[dataset][()])

        for dataset, (name, units, family) in SCALARS.items():
            if dataset not in handle:
                continue
            values = data(dataset)
            if values.size != 1:
                raise ValueError(f"{path.name}:{dataset}: expected one scalar")
            add(name, values.reshape(-1)[0], units, dataset, family=family)
        for dataset, (name, family) in LABELS.items():
            if dataset not in handle:
                continue
            values = data(dataset)
            if values.size != 1:
                raise ValueError(f"{path.name}:{dataset}: expected one label")
            add(name, _text(values.reshape(-1)[0]), "label", dataset, family=family)
        for dataset, (name, units, prefix, family, phase) in VECTORS.items():
            if dataset not in handle:
                continue
            values = data(dataset)
            if values.ndim != 1:
                raise ValueError(f"{path.name}:{dataset}: expected a vector")
            for index, value in enumerate(values):
                add(name, value, units, dataset, f"{prefix}{index + 1}", family, phase)
            if dataset == "opt/opt_energies" and values.size:
                add("last_optimization_path_energy", values[-1], units, dataset, family=family)
        for dataset, (name, units, family, phase) in STATE_VECTORS.items():
            values = optional(dataset)
            if values is None:
                continue
            if values.ndim != 2 or values.shape[1] != 3:
                warn(dataset, f"expected states x 3, got {values.shape}")
                continue
            for index, row in enumerate(values):
                for component, value in zip("xyz", row):
                    add(f"{name}_{component}", value, units, dataset, f"S{index + 1}", family, phase)
        values = optional("rsp/transition_moments")
        if values is not None:
            if values.ndim == 3 and values.shape[1:] == (3, 3):
                for index, matrix in enumerate(values):
                    for row, first in zip(matrix, "xyz"):
                        for value, second in zip(row, "xyz"):
                            add(f"tpa_transition_moment_{first}{second}", value, "a.u.",
                                "rsp/transition_moments", f"S{index + 1}", "excitation", True)
            else:
                warn("rsp/transition_moments", f"expected states x 3 x 3, got {values.shape}")
        values = optional("rsp/ground_state_dipole_moments")
        if values is not None:
            if values.shape == (3,):
                for component, value in zip("xyz", values):
                    add(f"response_ground_state_dipole_{component}", value, "a.u.",
                        "rsp/ground_state_dipole_moments", family="property")
            else:
                warn("rsp/ground_state_dipole_moments", f"expected 3 components, got {values.shape}")
        for dataset, (name, units) in RIXS_MATRICES.items():
            values = optional(dataset)
            if values is None:
                continue
            if values.ndim == 1:
                for index, value in enumerate(values):
                    add(name.replace("rixs_", "", 1), value, units, dataset, f"point{index + 1}",
                        "spectroscopy")
                continue
            if values.ndim != 2:
                warn(dataset, f"expected final states x photons, got {values.shape}")
                continue
            for (final, photon), value in np.ndenumerate(values):
                add(name, value, units, dataset, f"final{final + 1}/photon{photon + 1}", "spectroscopy")
        values = optional("vib/raman_activities")
        if values is not None:
            if values.ndim == 2:
                for (frequency, mode), value in np.ndenumerate(values):
                    add("raman_activity", value, "A^4/amu", "vib/raman_activities",
                        f"ext{frequency + 1}/mode{mode + 1}", "vibration")
            else:
                warn("vib/raman_activities", f"expected frequencies x modes, got {values.shape}")
        values = optional("vib/normal_modes")
        if values is not None:
            if values.ndim == 3 and values.shape[2] == 3:
                for (mode, atom, axis), value in np.ndenumerate(values):
                    add(f"normal_mode_{'xyz'[axis]}", value, "dimensionless", "vib/normal_modes",
                        f"mode{mode + 1}/atom{atom + 1}", "vibration", True)
            else:
                warn("vib/normal_modes", f"expected modes x atoms x 3, got {values.shape}")
        if "rsp/nto_lambdas" in handle:
            weights = decode(handle["rsp/nto_lambdas"])
            if isinstance(weights, (list, np.ndarray)):
                for index, state_weights in enumerate(weights):
                    for order, value in enumerate(np.sort(np.ravel(state_weights))[::-1][:3]):
                        add("nto_weight", value, "dimensionless", "rsp/nto_lambdas",
                            f"S{index + 1}/nto{order + 1}", "excitation")
        for dataset, name, family in (
            ("rsp/response_functions", "response_function", "response"),
            ("rsp/gamma", "gamma", "response"),
        ):
            if dataset not in handle:
                continue
            entries = decode(handle[dataset])
            if not isinstance(entries, list) or not all(
                    isinstance(entry, tuple) and len(entry) == 2 for entry in entries):
                warn(dataset, "expected a dict of response values")
                continue
            for key, value in entries:
                if np.ndim(value) != 0:
                    warn(dataset, f"non-scalar value for {_key_label(key)}")
                    continue
                add_number(name, value, "a.u.", dataset, _key_label(key), family)
        for spin in ("alpha", "beta"):
            energies = optional(f"scf/E_{spin}")
            occupations = optional(f"scf/occ_{spin}")
            if energies is None or occupations is None:
                continue
            if energies.ndim != 1 or energies.shape != occupations.shape:
                warn(f"scf/E_{spin}", "orbital energies and occupations do not match")
                continue
            occupied = np.flatnonzero(occupations > 0.5)
            homo = int(occupied[-1]) if occupied.size else -1
            for offset in range(ORBITAL_WINDOW):
                if homo - offset >= 0:
                    add(f"orbital_energy_{spin}", energies[homo - offset], "a.u.", f"scf/E_{spin}",
                        "HOMO" if offset == 0 else f"HOMO-{offset}", "orbital")
                if homo + 1 + offset < energies.size:
                    add(f"orbital_energy_{spin}", energies[homo + 1 + offset], "a.u.", f"scf/E_{spin}",
                        "LUMO" if offset == 0 else f"LUMO+{offset}", "orbital")
        values = optional("scf/scf_history_energy")
        if values is not None and values.ndim == 1:
            add("scf_iterations", values.size, "dimensionless", "scf/scf_history_energy",
                family="convergence")
        dataset = "scf/dipole_moment"
        if dataset in handle:
            values = data(dataset)
            if values.shape != (3,):
                raise ValueError(f"{path.name}:{dataset}: expected three dipole components")
            for component, value in zip("xyz", values):
                add(f"ground_state_dipole_{component}", value, "a.u.", dataset, family="property")
            add("ground_state_dipole_total", np.linalg.norm(values), "a.u.", dataset, family="property")
        for component, index in zip("xyz", range(3)):
            dataset = f"scf/electric_field/{index}"
            if dataset in handle:
                values = data(dataset)
                if values.size != 1:
                    raise ValueError(f"{path.name}:{dataset}: expected one electric-field component")
                add(f"electric_field_{component}", values.reshape(-1)[0], "a.u.", dataset,
                    family="settings")
        for dataset, name, family in [
            ("atom_coordinates", "stored_atom_coordinate", "system"),
            ("opt/opt_coordinates_au", "last_optimization_path_coordinate", "geometry"),
        ]:
            if dataset not in handle:
                continue
            values = data(dataset)
            if dataset == "opt/opt_coordinates_au" and values.ndim == 3 and values.shape[0]:
                values = values[-1]
            if values.ndim != 2 or values.shape[1] != 3:
                raise ValueError(f"{path.name}:{dataset}: expected an atom-coordinate matrix")
            for index, coordinates in enumerate(values):
                for component, value in zip("xyz", coordinates):
                    add(f"{name}_{component}", value, "bohr", dataset, f"atom{index + 1}", family)
        dataset = "opt/final_geometry"
        if dataset in handle:
            raw = data(dataset)
            if raw.size != 1:
                raise ValueError(f"{path.name}:{dataset}: expected one XYZ string")
            lines = _text(raw.reshape(-1)[0]).strip().splitlines()
            count = int(lines[0])
            if len(lines[2:]) != count:
                raise ValueError(f"{path.name}:{dataset}: XYZ atom count mismatch")
            for index, line in enumerate(lines[2:]):
                parts = line.split()
                if len(parts) != 4:
                    raise ValueError(f"{path.name}:{dataset}: invalid XYZ row")
                for component, coordinate in zip("xyz", parts[1:]):
                    add(f"final_geometry_coordinate_{component}", float(coordinate),
                        "angstrom", dataset, f"atom{index + 1}", "geometry")
        if "nuclear_charges" in handle:
            values = data("nuclear_charges")
            if values.ndim != 1:
                raise ValueError(f"{path.name}:nuclear_charges: expected a vector")
            for index, value in enumerate(values):
                add("nuclear_charge", value, "e", "nuclear_charges", f"atom{index + 1}", "system")

        handled = (set(SCALARS) | set(LABELS) | set(VECTORS) | set(STATE_VECTORS)
                   | set(RIXS_MATRICES) | SETTINGS_EXCLUDED)
        for group in SETTINGS_GROUPS:
            if group not in handle or not isinstance(handle[group], h5py.Group):
                continue
            for name in sorted(handle[group]):
                dataset = f"{group}/{name}"
                if dataset in handled:
                    continue
                obj = handle[group][name]
                value = decode(obj)
                if isinstance(value, (list, tuple)) and all(
                        isinstance(item, str) for item in value) and len(value) <= 64:
                    value = " ".join(value)
                if isinstance(value, np.ndarray):
                    if value.size != 1:
                        continue
                    value = value.reshape(-1)[0]
                if isinstance(value, (bytes, np.bytes_)):
                    value = _text(value)
                if isinstance(value, str):
                    if "\n" in value.strip():
                        continue
                    if name in ("potfile",):
                        value = Path(value).name
                    add(f"setting_{group}_{name}", value, "label", dataset, family="settings")
                elif isinstance(value, (bool, np.bool_)):
                    add(f"setting_{group}_{name}", str(bool(value)).lower(), "label", dataset,
                        family="settings")
                elif isinstance(value, (int, float, np.integer, np.floating)):
                    add(f"setting_{group}_{name}", value, "dimensionless", dataset, family="settings")

        for dataset in [
            "scf/scf_energy", "basis_set", "dft_func_label", "molecular_charge",
            "spin_multiplicity", "number_of_atoms", "atom_coordinates", "nuclear_charges",
        ]:
            if dataset not in handle:
                metrics.append({
                    "metric_name": "extraction_status", "value": f"HDF5 has no {dataset}",
                    "metric_status": "missing_hdf5_dataset",
                    "source_dataset": dataset, "source_kind": "hdf5",
                    "state": "", "units": "", "occurrence": "1",
                    "result_scope": "saved_result", "metric_family": "", "phase_arbitrary": "",
                })
    return metrics
