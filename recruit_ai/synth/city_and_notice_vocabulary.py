"""Cities and notice periods, with how often each is drawn."""

CITIES = {
    "Bengaluru": ["Bengaluru", "Bangalore"],
    "Hyderabad": ["Hyderabad", "Hyd"],
    "Pune": ["Pune"],
    "Ahmedabad": ["Ahmedabad"],
    "Chennai": ["Chennai"],
    "Mumbai": ["Mumbai", "Navi Mumbai"],
    "Gurugram": ["Gurugram", "Gurgaon"],
    "Noida": ["Noida"],
    "Indore": ["Indore"],
    "Vadodara": ["Vadodara", "Baroda"],
    "Kochi": ["Kochi", "Cochin"],
    "Kolkata": ["Kolkata"],
}
CITY_WEIGHTS = [22, 16, 15, 11, 9, 9, 6, 5, 2, 2, 2, 1]
NOTICE_DAYS = [0, 15, 30, 45, 60, 90]
NOTICE_WEIGHTS = [16, 18, 28, 8, 17, 13]
