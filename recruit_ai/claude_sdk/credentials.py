"""The Claude credential, read only from the environment: CLAUDE_CODE_OAUTH_TOKEN (made with
`claude setup-token`) or ANTHROPIC_API_KEY. Nothing here asks anyone to log in, and no
credential is stored or logged."""

import os

CREDENTIAL_ENV = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")
SECRET_ENV = (*CREDENTIAL_ENV, "ANTHROPIC_AUTH_TOKEN")


class CredentialError(RuntimeError):
    pass


def require_credential(user):
    if not any(os.environ.get(n) for n in CREDENTIAL_ENV):
        raise CredentialError(
            f"{user} needs CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) "
            "or ANTHROPIC_API_KEY in the environment")


def scrub(text):
    """Remove credential values from a message before it is shown or stored."""
    for name in SECRET_ENV:
        value = os.environ.get(name)
        if value:
            text = text.replace(value, "[credential]")
    return text
