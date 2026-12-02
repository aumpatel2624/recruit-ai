"""City aliases. Wordings that are not listed are kept as written."""

from .alias_lookup import _lookup

_CITIES = {
    "Bengaluru": "Bangalore", "Hyderabad": "Hyd", "Mumbai": "Navi Mumbai",
    "Gurugram": "Gurgaon", "Vadodara": "Baroda", "Kochi": "Cochin",
    "Pune": "", "Ahmedabad": "", "Chennai": "", "Noida": "", "Indore": "", "Kolkata": "",
}
CITY_ALIASES = _lookup(_CITIES)


def canonical_city(wording):
    return CITY_ALIASES.get(wording.casefold(), wording)
