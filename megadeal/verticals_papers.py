"""Lawful open-access discovery via documented tools and public indexes only.

PaperHarbor, paper-search-cli and paperdl are input patterns, not dependencies.
Import paper metadata manually; check the license of each individual paper.
"""

from .licenses import asset_result, license_gate


DOCUMENTED_INPUTS = ("PaperHarbor", "paper-search-cli", "paperdl")


def import_paper(entry):
    if not license_gate(entry)["listable"]:
        raise ValueError("per-paper license and attribution required")
    return asset_result(entry)
