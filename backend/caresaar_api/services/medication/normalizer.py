"""Medication name, strength, formulation, and synonym normalizer per RESEARCH.md."""

from __future__ import annotations

import re

_STRENGTH_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg|ug|g|ml|iu|%w/v|%)\b", re.IGNORECASE)

_INGREDIENT_SYNONYMS: dict[str, str] = {
    "acetaminophen": "paracetamol",
    "paracetamol": "paracetamol",
    "amoxycillin": "amoxicillin",
    "amoxicillin": "amoxicillin",
    "frusemide": "furosemide",
    "furosemide": "furosemide",
    "salbutamol": "salbutamol",
    "albuterol": "salbutamol",
}

_FORMULATION_ALIASES: dict[str, str] = {
    "tab": "tablet",
    "tabs": "tablet",
    "tablet": "tablet",
    "tablets": "tablet",
    "cap": "capsule",
    "caps": "capsule",
    "capsule": "capsule",
    "capsules": "capsule",
    "syr": "syrup",
    "syrup": "syrup",
    "susp": "suspension",
    "suspension": "suspension",
    "inj": "injection",
    "injection": "injection",
    "drop": "drops",
    "drops": "drops",
}


def canonicalize_ingredient(name: str) -> str:
    """Normalize ingredient casing, whitespace, FDC separators, and common synonyms."""
    cleaned = re.sub(r"\s+", " ", name.strip().lower())
    parts = [p.strip() for p in re.split(r"\s*[+&/]\s*", cleaned) if p.strip()]
    mapped = [_INGREDIENT_SYNONYMS.get(p, p) for p in parts]
    return " + ".join(mapped)


def canonicalize_strength(strength: str | None) -> str | None:
    """Canonicalize unit formatting such as '500mg' -> '500 mg'."""
    if not strength or not strength.strip():
        return None
    raw = strength.strip()
    matches = _STRENGTH_RE.findall(raw)
    if not matches:
        return re.sub(r"\s+", " ", raw.lower())
    normalized_parts = []
    for num, unit in matches:
        u = unit.lower()
        if u == "ug":
            u = "mcg"
        elif u == "iu":
            u = "IU"
        normalized_parts.append(f"{num} {u}")
    return " + ".join(normalized_parts)


def canonicalize_formulation(formulation: str | None) -> str | None:
    if not formulation or not formulation.strip():
        return None
    key = formulation.strip().lower()
    return _FORMULATION_ALIASES.get(key, key)


def is_fdc_combination(name: str) -> bool:
    """Detect multi-ingredient fixed-dose combinations (FDCs) using + or &."""
    return "+" in name or "&" in name
