"""Which repos belong to which project, so charts count work per project.

Several repos can be one project (AviLight is three repos plus a collaborator's
fork). Keys are full names; public repos not listed fall back to their bare name, but
unlisted private repos are never named (they show as "Private project").
"""

SKIP = {"Environment-Files", "Gianskie123"}    # secrets store, profile repo

PROJECTS = {
    "Gianskie123/FINAL-VERSION_Avilight": "AviLight",
    "Gianskie123/avilight_local_version": "AviLight",
    "Gianskie123/WIREFRAME_AVILIGHT": "AviLight",
    "kishiagaytano/avilight": "AviLight",
    "Gianskie123/AI-Campus-Launch_SynThesis": "SynThesis",
    "ntsqvl/SynThesis": "SynThesis",
    "Gianskie123/NASA-Space-Apps-Challenge": "NASA Space Apps",
    "Gianskie123/ONLINE-BOOKSTORE-SYSTEM": "Bookstore",
    "Gianskie123/drape": "Drape",
    "ntsqvl/drape": "Drape",
    "Gianskie123/SellerWise": "SellerWise",
    "Gianskie123/Recall": "Recall",
    "lanzmanalac/bustrack": "BusTrack",
    "lanzmanalac/boses": "Boses",
    "ntsqvl/prism": "Prism",
}

PRIVATE_LABEL = "Private project"


def project_of(full_name: str, private: bool = False) -> str | None:
    """Display label for "owner/name", or None for repos that are skipped."""
    name = full_name.split("/")[-1]
    if name in SKIP:
        return None
    if full_name in PROJECTS:
        return PROJECTS[full_name]
    return PRIVATE_LABEL if private else name
