"""Static vocabulary for the generator. Every person and organisation is invented.

Tool and platform names (Snowflake, Salesforce, Veeva Vault, ...) are public
products used as skill labels only.
"""

import datetime as dt

# All dates in the dataset are relative to this day, never to the wall clock.
AS_OF = dt.date(2026, 11, 30)

# Canonical skill -> wordings a resume or job order may use. First is canonical.
SKILLS = {
    "Python": ["Python", "Python 3", "Python programming"],
    "SQL": ["SQL", "Structured Query Language", "SQL querying"],
    "Machine Learning": ["Machine Learning", "ML", "Machine-Learning"],
    "Deep Learning": ["Deep Learning", "DL", "Neural Networks"],
    "LLM": ["Large Language Models", "LLM", "LLMs", "GenAI"],
    "RAG": ["Retrieval Augmented Generation", "RAG", "Retrieval-Augmented Generation"],
    "PyTorch": ["PyTorch", "Torch", "Py-Torch"],
    "NLP": ["Natural Language Processing", "NLP"],
    "MLOps": ["MLOps", "ML Ops", "ML Operations"],
    "Vector Databases": ["Vector Databases", "Vector DB", "Vector Stores"],
    "Spark": ["Apache Spark", "Spark", "PySpark"],
    "Airflow": ["Apache Airflow", "Airflow"],
    "Kafka": ["Apache Kafka", "Kafka"],
    "ETL": ["ETL", "ELT/ETL", "Data Pipelines", "Extract Transform Load"],
    "Data Modelling": ["Data Modelling", "Data Modeling", "Dimensional Modelling"],
    "dbt": ["dbt", "Data Build Tool", "dbt Core"],
    "Databricks": ["Databricks", "Azure Databricks", "DBX"],
    "AWS": ["AWS", "Amazon Web Services"],
    "Azure": ["Azure", "Microsoft Azure", "MS Azure"],
    "Docker": ["Docker", "Docker containers"],
    "Kubernetes": ["Kubernetes", "K8s"],
    "Terraform": ["Terraform", "TF (Terraform)", "Terraform IaC"],
    "CI/CD": ["CI/CD", "CICD", "Continuous Integration and Delivery"],
    "Jenkins": ["Jenkins", "Jenkins pipelines"],
    "Linux": ["Linux", "Linux administration", "Unix/Linux"],
    "Monitoring": ["Prometheus and Grafana", "Prometheus/Grafana", "Observability (Prometheus, Grafana)"],
    "Test Automation": ["Test Automation", "Automation Testing", "QA Automation"],
    "Selenium": ["Selenium", "Selenium WebDriver"],
    "API Testing": ["API Testing", "REST API testing", "Postman API testing"],
    "Test Management": ["Test Management", "Test Planning and Management", "QA Management"],
    "Performance Testing": ["Performance Testing", "Load Testing", "JMeter"],
    "Agile": ["Agile", "Scrum", "Agile/Scrum"],
    "JIRA": ["JIRA", "Atlassian Jira"],
    "Backlog Management": ["Backlog Management", "Product Backlog Grooming", "Backlog Refinement"],
    "Stakeholder Management": ["Stakeholder Management", "Stakeholder Engagement"],
    "User Stories": ["User Stories", "User Story Writing"],
    "Roadmapping": ["Roadmapping", "Product Roadmap Planning"],
    "ITIL": ["ITIL", "ITIL v4", "ITIL Foundation practices"],
    "ServiceNow": ["ServiceNow", "Service Now", "SNOW ticketing"],
    "Active Directory": ["Active Directory", "AD administration", "MS Active Directory"],
    "Office 365": ["Office 365", "O365", "Microsoft 365", "M365"],
    "Incident Management": ["Incident Management", "Incident Handling"],
    "Desktop Support": ["Desktop Support", "End User Support", "L1/L2 Support"],
    "Veeva Vault": ["Veeva Vault", "Vault (Veeva)", "VeevaVault"],
    "Vault Configuration": ["Vault Configuration", "Vault Config", "Veeva Vault configuration"],
    "Vault QualityDocs": ["Vault QualityDocs", "QualityDocs", "Veeva QualityDocs"],
    "Vault RIM": ["Vault RIM", "Veeva RIM", "Regulatory Information Management"],
    "Computer System Validation": ["Computer System Validation", "CSV validation (GxP)", "CSV/CSA"],
    "VQL": ["VQL", "Vault Query Language"],
    "Snowflake": ["Snowflake", "Snowflake Data Cloud", "SnowflakeDB"],
    "Snowpipe": ["Snowpipe", "Snowpipe ingestion"],
    "SnowSQL": ["SnowSQL", "Snowflake SQL scripting"],
    "Performance Tuning": ["Performance Tuning", "Query Optimisation", "Query Optimization"],
    "Salesforce": ["Salesforce", "SFDC", "Salesforce CRM"],
    "Apex": ["Apex", "Apex programming"],
    "Lightning Web Components": ["Lightning Web Components", "LWC"],
    "SOQL": ["SOQL", "Salesforce Object Query Language"],
    "Sales Cloud": ["Sales Cloud", "SFDC Sales Cloud"],
    "Service Cloud": ["Service Cloud", "SFDC Service Cloud"],
}

# signature: nearly every practitioner has them. core: common. extra: occasional.
ROLES = {
    "ai_ml": {
        "label": "AI/ML Engineer",
        "titles": ["AI/ML Engineer", "Machine Learning Engineer", "AI Engineer", "GenAI Engineer"],
        "signature": ["Python", "Machine Learning"],
        "core": ["LLM", "RAG", "Deep Learning", "PyTorch", "NLP"],
        "extra": ["MLOps", "Vector Databases", "SQL", "AWS", "Docker", "Azure"],
        "pay": 1.3,
    },
    "data_eng": {
        "label": "Data Engineer",
        "titles": ["Data Engineer", "Big Data Engineer", "Data Platform Engineer"],
        "signature": ["SQL", "ETL"],
        "core": ["Python", "Spark", "Airflow", "AWS", "Data Modelling"],
        "extra": ["Kafka", "dbt", "Databricks", "Azure", "Snowflake", "Docker"],
        "pay": 1.15,
    },
    "devops": {
        "label": "DevOps Engineer",
        "titles": ["DevOps Engineer", "Site Reliability Engineer", "Cloud DevOps Engineer"],
        "signature": ["CI/CD", "Linux"],
        "core": ["Docker", "Kubernetes", "Terraform", "AWS", "Jenkins"],
        "extra": ["Azure", "Monitoring", "Python"],
        "pay": 1.1,
    },
    "qa_lead": {
        "label": "QA Lead",
        "titles": ["QA Lead", "Test Lead", "Quality Assurance Lead"],
        "signature": ["Test Management", "Test Automation"],
        "core": ["Selenium", "API Testing", "Agile", "JIRA"],
        "extra": ["Performance Testing", "CI/CD", "SQL", "Python"],
        "pay": 0.95,
    },
    "product_owner": {
        "label": "Product Owner",
        "titles": ["Product Owner", "Technical Product Owner", "Senior Product Owner"],
        "signature": ["Backlog Management", "Agile"],
        "core": ["Stakeholder Management", "User Stories", "JIRA", "Roadmapping"],
        "extra": ["SQL", "Salesforce"],
        "pay": 1.2,
    },
    "service_desk": {
        "label": "Service Desk Analyst",
        "titles": ["Service Desk Analyst", "IT Support Engineer", "Service Desk Engineer"],
        "signature": ["Desktop Support", "Incident Management"],
        "core": ["ITIL", "ServiceNow", "Active Directory", "Office 365"],
        "extra": ["Linux", "Azure"],
        "pay": 0.55,
    },
    "veeva": {
        "label": "Veeva Vault Consultant",
        "titles": ["Veeva Vault Consultant", "Veeva Vault Administrator", "Veeva Vault Developer"],
        "signature": ["Veeva Vault", "Vault Configuration"],
        "core": ["Vault QualityDocs", "Computer System Validation", "Vault RIM", "VQL"],
        "extra": ["SQL", "Agile", "JIRA"],
        "pay": 1.2,
    },
    "snowflake": {
        "label": "Snowflake Developer",
        "titles": ["Snowflake Developer", "Snowflake Data Engineer", "Snowflake Consultant"],
        "signature": ["Snowflake", "SQL"],
        "core": ["Snowpipe", "SnowSQL", "Performance Tuning", "ETL", "Data Modelling"],
        "extra": ["dbt", "Python", "AWS", "Azure", "Airflow"],
        "pay": 1.15,
    },
    "salesforce": {
        "label": "Salesforce Developer",
        "titles": ["Salesforce Developer", "Salesforce Consultant", "SFDC Developer"],
        "signature": ["Salesforce", "Apex"],
        "core": ["Lightning Web Components", "SOQL", "Sales Cloud", "Service Cloud"],
        "extra": ["CI/CD", "Agile", "JIRA", "SQL"],
        "pay": 1.05,
    },
}

# seniority -> (min years, max years, selection weight)
SENIORITY = {
    "junior": (1.0, 3.0, 0.18),
    "mid": (3.0, 6.0, 0.36),
    "senior": (6.0, 10.0, 0.31),
    "lead": (10.0, 16.0, 0.15),
}
SENIOR_ONLY_ROLES = ("qa_lead", "product_owner")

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

# Fictional client companies of the (equally fictional) staffing firm.
CLIENTS = [
    ("Corvanta Biologics", "corvanta"), ("Meridale Freight", "meridale"),
    ("Osprey Ledger Bank", "ospreyledger"), ("Tindrel Health", "tindrel"),
    ("Voltmere Energy", "voltmere"), ("Brightquay Retail", "brightquay"),
    ("Halcyra Insurance", "halcyra"), ("Pinemarrow Pharma", "pinemarrow"),
    ("Quenby Telecom", "quenby"), ("Rookwood Analytics", "rookwood"),
]
STAFFING_FIRM = "Talentspan Staffing"
STAFFING_DOMAIN = "talentspan.example.org"
FORWARDERS = ["Nikhil Velankar", "Sana Morodia", "Parth Kulambe"]
RECRUITERS = ["Meera Talwani", "Joel Sorellor", "Kavya Devoshi", "Tarun Haranesh"]
