"""Invented names, employers, universities, degrees and certifications."""

FIRST_NAMES = (
    "Aarav Aditi Advait Ananya Anirudh Anvi Arjun Avani Bhavesh Charvi Chirag Darsh "
    "Devika Diya Eshan Farhan Gauri Girish Harini Harsh Ishaan Ishita Jatin Jhanvi "
    "Kabir Kavya Keyur Kiara Lakshya Lavanya Madhav Mahima Manan Meera Mihir Naina "
    "Nakul Neha Nikhil Nisha Ojas Pallavi Parth Pooja Pranav Prisha Rachit Radhika "
    "Raghav Riya Rohan Ruchi Sahil Sakshi Sameer Sanya Sarthak Shreya Siddharth Sneha "
    "Suhani Tanmay Tanvi Tarun Trisha Uday Urvi Varun Vedika Vihaan Vidhi Yash Zoya "
    "Imran Sana Joel Maria Gurpreet Simran Debjit Moumita Karthik Divya"
).split()

# Surnames are coined from fragments rather than copied from any list of people.
SURNAME_HEADS = ["Vel", "Mor", "Kan", "Tal", "Rav", "Sor", "Bhan", "Dev", "Lok", "Nad",
                 "Par", "Sam", "Har", "Gir", "Chan", "Mad", "Vish", "Kul", "Ish", "Ud"]

SURNAME_TAILS = ["odia", "wani", "karan", "esh", "apure", "ankar", "ellor", "irka",
                 "avat", "oshi", "ambe", "iyal", "unde", "anesh", "ora"]

# Fictional employers.
EMPLOYERS = [f"{head} {tail}" for head, tail in zip(
    ("Quillora Nexvanta Brimstack Tavrella Zyphora Olmeric Cindrel Vantreo Heliqon Marvexa "
     "Pelloway Drosant Yarrowic Finquora Solvanta Kestrion Ambrivo Lumetric Orvanta Cobryn "
     "Triveska Wrenlo Axiloom Delphora Mistralyn Corvexis Ravelon Ibexora Junovate Plenaris "
     "Skellig Umbrixa Fernquist Galvyre Hollowmere Ixenta Jorvale Kyntra Larkspire Nimbora").split(),
    ["Systems", "Labs", "Technologies", "Softworks", "Digital", "Infotech", "Solutions", "Analytics"] * 5,
)]

UNIVERSITIES = [
    "Sahyadri Valley Institute of Technology", "Narmada Plains University",
    "Eastgate College of Engineering", "Deccan Ridge University",
    "Coastal Crescent Institute of Science", "Aravalli Technical University",
    "Lotus Park College of Computer Applications", "Greenfield National Institute",
]

DEGREES = ["B.Tech Computer Science", "B.E. Information Technology", "B.Sc Computer Science",
           "BCA", "MCA", "M.Tech Data Science", "B.E. Electronics", "MBA (Systems)"]

CERTIFICATIONS = {
    "AWS": "AWS Certified Solutions Architect - Associate",
    "Azure": "Microsoft Certified: Azure Fundamentals",
    "Kubernetes": "Certified Kubernetes Administrator",
    "ITIL": "ITIL v4 Foundation",
    "Snowflake": "SnowPro Core Certification",
    "Salesforce": "Salesforce Certified Administrator",
    "Agile": "Certified ScrumMaster",
    "Veeva Vault": "Veeva Vault White Belt",
}
