"""Skill and city aliases known to the parser.

Wordings that are not listed are kept as written.
"""

# canonical name: other wordings, separated by "|"
_SKILLS = {
    "Python": "Python 3|Python programming",
    "SQL": "Structured Query Language|SQL querying",
    "Machine Learning": "ML|Machine-Learning",
    "Deep Learning": "DL|Neural Networks",
    "LLM": "Large Language Models|LLMs|GenAI",
    "RAG": "Retrieval Augmented Generation|Retrieval-Augmented Generation",
    "PyTorch": "Torch|Py-Torch",
    "NLP": "Natural Language Processing",
    "MLOps": "ML Ops|ML Operations",
    "Vector Databases": "Vector DB|Vector Stores",
    "Spark": "Apache Spark|PySpark",
    "Airflow": "Apache Airflow",
    "Kafka": "Apache Kafka",
    "ETL": "ELT/ETL|Data Pipelines|Extract Transform Load",
    "Data Modelling": "Data Modeling|Dimensional Modelling",
    "dbt": "Data Build Tool|dbt Core",
    "Databricks": "Azure Databricks|DBX",
    "AWS": "Amazon Web Services",
    "Azure": "Microsoft Azure|MS Azure",
    "Docker": "Docker containers",
    "Kubernetes": "K8s",
    "Terraform": "TF (Terraform)|Terraform IaC",
    "CI/CD": "CICD|Continuous Integration and Delivery",
    "Jenkins": "Jenkins pipelines",
    "Linux": "Linux administration|Unix/Linux",
    "Monitoring": "Prometheus and Grafana|Prometheus/Grafana|Observability (Prometheus, Grafana)",
    "Test Automation": "Automation Testing|QA Automation",
    "Selenium": "Selenium WebDriver",
    "API Testing": "REST API testing|Postman API testing",
    "Test Management": "Test Planning and Management|QA Management",
    "Performance Testing": "Load Testing|JMeter",
    "Agile": "Scrum|Agile/Scrum",
    "JIRA": "Atlassian Jira",
    "Backlog Management": "Product Backlog Grooming|Backlog Refinement",
    "Stakeholder Management": "Stakeholder Engagement",
    "User Stories": "User Story Writing",
    "Roadmapping": "Product Roadmap Planning",
    "ITIL": "ITIL v4|ITIL Foundation practices",
    "ServiceNow": "Service Now|SNOW ticketing",
    "Active Directory": "AD administration|MS Active Directory",
    "Office 365": "O365|Microsoft 365|M365",
    "Incident Management": "Incident Handling",
    "Desktop Support": "End User Support|L1/L2 Support",
    "Veeva Vault": "Vault (Veeva)|VeevaVault",
    "Vault Configuration": "Vault Config|Veeva Vault configuration",
    "Vault QualityDocs": "QualityDocs|Veeva QualityDocs",
    "Vault RIM": "Veeva RIM|Regulatory Information Management",
    "Computer System Validation": "CSV validation (GxP)|CSV/CSA",
    "VQL": "Vault Query Language",
    "Snowflake": "Snowflake Data Cloud|SnowflakeDB",
    "Snowpipe": "Snowpipe ingestion",
    "SnowSQL": "Snowflake SQL scripting",
    "Performance Tuning": "Query Optimisation|Query Optimization",
    "Salesforce": "SFDC|Salesforce CRM",
    "Apex": "Apex programming",
    "Lightning Web Components": "LWC",
    "SOQL": "Salesforce Object Query Language",
    "Sales Cloud": "SFDC Sales Cloud",
    "Service Cloud": "SFDC Service Cloud",
}
_CITIES = {
    "Bengaluru": "Bangalore", "Hyderabad": "Hyd", "Mumbai": "Navi Mumbai",
    "Gurugram": "Gurgaon", "Vadodara": "Baroda", "Kochi": "Cochin",
    "Pune": "", "Ahmedabad": "", "Chennai": "", "Noida": "", "Indore": "", "Kolkata": "",
}


def _lookup(table):
    return {alias.casefold(): name
            for name, others in table.items()
            for alias in (name, *others.split("|")) if alias}


SKILL_ALIASES = _lookup(_SKILLS)
CITY_ALIASES = _lookup(_CITIES)


def wordings(skill):
    """The canonical name and the other wordings known for it."""
    return [skill, *filter(None, _SKILLS.get(skill, "").split("|"))]


def canonical_skill(wording):
    return SKILL_ALIASES.get(wording.casefold(), wording)


def canonical_city(wording):
    return CITY_ALIASES.get(wording.casefold(), wording)
