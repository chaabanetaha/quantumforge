from __future__ import annotations

# Atomic numbers are used only for lightweight heuristics. They are not a
# replacement for a chemistry engine or pseudopotential metadata.
_SYMBOLS = [
    "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne",
    "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar", "K", "Ca",
    "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr", "Y", "Zr",
    "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn",
    "Sb", "Te", "I", "Xe", "Cs", "Ba", "La", "Ce", "Pr", "Nd",
    "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb",
    "Lu", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Tl", "Pb", "Bi", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th",
    "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm",
    "Md", "No", "Lr", "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds",
    "Rg", "Cn", "Nh", "Fl", "Mc", "Lv", "Ts", "Og",
]
ATOMIC_NUMBERS = {symbol: index + 1 for index, symbol in enumerate(_SYMBOLS)}

STRONG_MAGNETIC = {
    "V", "Cr", "Mn", "Fe", "Co", "Ni",
    "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm",
    "U", "Np", "Pu", "Am", "Cm",
}
POSSIBLE_MAGNETIC = STRONG_MAGNETIC | {
    "Ti", "Cu", "Mo", "Tc", "Ru", "Rh", "Pd", "W", "Re", "Os", "Ir", "Pt",
    "Yb", "Th", "Pa",
}
CORRELATED = {
    "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu",
    "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd",
    "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt",
    "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb",
    "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf",
}

INITIAL_MAGMOMS = {
    "Ti": 2.0, "V": 3.0, "Cr": 4.0, "Mn": 5.0, "Fe": 4.0,
    "Co": 3.0, "Ni": 2.0, "Cu": 1.0,
    "Mo": 2.0, "Ru": 2.0, "Rh": 1.0,
    "Ce": 1.0, "Pr": 2.0, "Nd": 3.0, "Sm": 5.0, "Eu": 7.0,
    "Gd": 7.0, "Tb": 6.0, "Dy": 5.0, "Ho": 4.0, "Er": 3.0, "Tm": 2.0,
    "U": 3.0, "Np": 4.0, "Pu": 4.0,
}


def normalize_symbol(raw: str) -> str:
    text = "".join(ch for ch in raw.strip() if ch.isalpha())
    if not text:
        return "X"
    if len(text) == 1:
        return text.upper()
    candidate = text[0].upper() + text[1:].lower()
    if candidate in ATOMIC_NUMBERS:
        return candidate
    # Labels such as Fe1 or Oa are handled by taking the first valid prefix.
    for size in (2, 1):
        candidate = text[:size].capitalize()
        if candidate in ATOMIC_NUMBERS:
            return candidate
    return "X"
