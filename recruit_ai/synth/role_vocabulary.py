"""Role families, their titles, skills and pay, and seniority levels."""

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
