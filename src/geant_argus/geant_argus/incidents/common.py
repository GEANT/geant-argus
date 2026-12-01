import logging
import requests

from django import forms
from django.core import validators
from django.conf import settings
from django.utils.regex_helper import _lazy_re_compile

# Business object names:
INCIDENT_BO = "OCIncident"
MAINTENANCE_BO = "Maintenance"
NEURONS_TIMEOUT_SECONDS = 5

logger = logging.getLogger(__name__)


class TicketLookupError(Exception):
    """A ticket reference could not be resolved to a ticket link."""


class EmptyStringAllowedCharField(forms.CharField):
    empty_values = (None,)  # empty string '' should not be considered an empty value


class TicketRefField(forms.CharField):
    default_validators = (
        validators.RegexValidator(
            _lazy_re_compile(r"^\d{0,16}\Z"),
            message="Enter a valid ticket number.",
            code="invalid",
        ),
    )
    empty_values = (None,)  # empty string '' should not be considered an empty value


def _neurons_lookup_failed_error(ticket_number: str) -> TicketLookupError:
    return TicketLookupError(
        f"Ivanti Neurons lookup for ticket {ticket_number} failed; "
        "the ticket reference was not updated"
    )


def _get_neurons_rec_id(
    ticket_number: str, url: str, ticket_type: str, headers: dict
) -> str | None:
    try:
        response = requests.get(url, headers=headers, timeout=NEURONS_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        logger.exception("Neurons %s query API request failed", ticket_type)
        raise _neurons_lookup_failed_error(ticket_number) from exc

    if response.status_code == 204:  # API returns 204 if no ticket is found
        return None
    if response.status_code != 200:
        logger.error("Neurons %s query API error: %s", ticket_type, response.status_code)
        raise _neurons_lookup_failed_error(ticket_number)

    try:
        business_objects = response.json().get("value") or []
    except ValueError as exc:
        logger.exception("Neurons %s query API returned invalid JSON", ticket_type)
        raise _neurons_lookup_failed_error(ticket_number) from exc

    if not business_objects:
        return None
    return business_objects[0].get("RecId")


def create_ticket_url_and_ticket_link(ticket_number: str) -> tuple[str, str]:
    """
    Given a ticket number return the ticket URL and the link to store in AlarmsDB.

    An empty ticket number returns empty strings, which clears the ticket reference.
    The ticket must exist in Ivanti Neurons, otherwise TicketLookupError is raised.

    :param ticket_number: ticket number
    :type ticket_number: str
    :return: A tuple of the ticket URL to be displayed in Argus and the ticket link to be
        stored in AlarmsDB.
    :rtype: tuple[str, str]
    :raises TicketLookupError: If the ticket cannot be resolved.
    """
    if not ticket_number:
        return "", ""

    neurons_url_base = getattr(settings, "NEURONS_URL_BASE", None)
    neurons_api_key = getattr(settings, "NEURONS_API_KEY", None)
    if not neurons_url_base or not neurons_api_key:
        raise TicketLookupError("Ticket lookup is not configured")

    neurons_ticket_url = neurons_url_base + (
        "/login.aspx?Scope=ObjectWorkspace&CommandId=Search&ObjectType="
    )
    search_url_incident = (
        neurons_url_base + f"/api/odata/businessobject/{INCIDENT_BO}s"
        f"?$filter=OCIncidentNumber eq {ticket_number}"
    )
    search_url_maintenance = (
        neurons_url_base
        + f"/api/odata/businessobject/{MAINTENANCE_BO}s"
        + f"?$filter=MaintenanceNumber eq {ticket_number}"
    )
    headers = {"Authorization": f"rest_api_key={neurons_api_key}"}

    # Check maintenance tickets
    rec_id = _get_neurons_rec_id(ticket_number, search_url_maintenance, "maintenance", headers)
    if rec_id:
        ticket_url = (
            f"{neurons_ticket_url}{MAINTENANCE_BO}%23&CommandData="
            f"RecId%2C%3D%2C0%2C{rec_id}%2Cstring%2CAND%2C%7C"
        )
        return ticket_url, ticket_url

    # Check incident tickets
    rec_id = _get_neurons_rec_id(ticket_number, search_url_incident, "incident", headers)
    if rec_id:
        command = f"RecId%2C%3D%2C0%2C{rec_id}"
        ticket_url = f"{neurons_ticket_url}{INCIDENT_BO}%23&CommandData={command}"
        return ticket_url, ticket_url

    raise TicketLookupError(f"Ticket {ticket_number} was not found in Ivanti Neurons")
