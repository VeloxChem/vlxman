"""Explicit RI settings for a validation run.

The curated example inputs carry no RI settings, so the examples stay as the manual shows them.
A run that compares RI choices adds the setting to the frozen copy it executes, for both input
forms, and records it. RI is the unified ``ri`` keyword of recent VeloxChem builds: ``ri = no``
turns every RI approximation off, and ``ri = yes`` lets the build use RI-JK for HF and hybrid
functionals and RI-J for pure functionals.
"""

from __future__ import annotations

import re

VARIANTS = {"no-ri": False, "ri-jk": True}
FORMS = ("python", "inp")
PYTHON_DRIVER = re.compile(r"^(?P<indent>[ \t]*)(?P<name>\w+)[ \t]*=[ \t]*(?:vlx|veloxchem)\.Scf\w*Driver\(.*\)[ \t]*$")
PYTHON_RI = re.compile(r"\.(?:ri|ri_coulomb|ri_jk|force_ri|ri_auxiliary_basis)\b|['\"](?:ri|ri_coulomb|ri_jk)['\"]")
INP_RI = re.compile(r"^[ \t]*(?:ri|ri[ _]coulomb|ri[ _]jk|force[ _]ri|ri[ _]auxiliary[ _]basis)[ \t]*:", re.IGNORECASE | re.MULTILINE)
INP_METHOD = re.compile(r"^@method settings[ \t]*$", re.IGNORECASE | re.MULTILINE)


def check_variant(variant: str) -> None:
    if variant not in VARIANTS:
        raise ValueError(f"Unknown RI variant {variant!r}; use one of {', '.join(VARIANTS)}")


def applicable(python_text: str | None) -> bool:
    """RI can be set explicitly only where the example creates its own SCF driver."""
    return bool(python_text) and any(PYTHON_DRIVER.match(line) for line in python_text.splitlines())


def apply_ri(text: str, form: str, variant: str) -> str:
    """Return the input with an explicit RI setting; refuse inputs that already set RI themselves."""
    check_variant(variant)
    value = VARIANTS[variant]
    if form == "python":
        if PYTHON_RI.search(text):
            raise ValueError("The example already sets RI itself; RI belongs to the run, not to the example")
        lines = text.splitlines(keepends=True)
        out, count = [], 0
        for line in lines:
            out.append(line)
            match = PYTHON_DRIVER.match(line.rstrip("\r\n"))
            if match:
                if not line.endswith("\n"):
                    out[-1] = line + "\n"
                out.append(f"{match['indent']}{match['name']}.ri = {value}\n")
                count += 1
        if not count:
            raise ValueError("No SCF driver is created in this example, so RI cannot be set explicitly")
        return "".join(out)
    if form == "inp":
        if INP_RI.search(text):
            raise ValueError("The example already sets RI itself; RI belongs to the run, not to the example")
        setting = f"ri: {'yes' if value else 'no'}\n"
        blocks = list(INP_METHOD.finditer(text))
        if len(blocks) > 1:
            raise ValueError("The input has more than one @method settings block")
        if not blocks:
            return f"@method settings\n{setting}@end\n\n{text}"
        end = re.compile(r"^@end[ \t]*$", re.MULTILINE).search(text, blocks[0].end())
        if end is None:
            raise ValueError("The @method settings block is not closed")
        return text[:end.start()] + setting + text[end.start():]
    raise ValueError(f"Unknown input form {form!r}")
