from geant_argus.geant_argus.incidents.common import (
    TicketLookupError,
    create_ticket_url_and_ticket_link,
)
from test import settings
import pytest
import responses
from argus.incident.models import Incident, SourceSystem, SourceSystemType
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from unittest.mock import patch
from urllib.parse import urlparse


@responses.activate
def test_create_ticket_url_and_ticket_link_incident():
    responses.get(
        settings.NEURONS_URL_BASE + "/api/odata/businessobject/OCIncidents",
        json={"value": [{"RecId": "9999999"}]},
    )
    responses.get(settings.NEURONS_URL_BASE + "/api/odata/businessobject/Maintenances", status=204)
    result, ticket_link = create_ticket_url_and_ticket_link("11111")
    parsed = urlparse(result)
    assert parsed.scheme != ""
    assert parsed.netloc != ""
    assert result == (
        "https://geant-ism-amc-uat.ivanticloud.com/login.aspx"
        "?Scope=ObjectWorkspace&CommandId=Search&ObjectType=OCIncident%23"
        "&CommandData=RecId%2C%3D%2C0%2C9999999"
    )
    assert ticket_link == result


@responses.activate
def test_create_ticket_url_and_ticket_link_maintenance():
    responses.get(settings.NEURONS_URL_BASE + "/api/odata/businessobject/OCIncidents", status=204)
    responses.get(
        settings.NEURONS_URL_BASE + "/api/odata/businessobject/Maintenances",
        json={"value": [{"RecId": "9999999"}]},
    )
    result, _ = create_ticket_url_and_ticket_link("11111")
    parsed = urlparse(result)
    assert parsed.scheme is not None
    assert parsed.netloc is not None
    assert result == (
        "https://geant-ism-amc-uat.ivanticloud.com/login.aspx"
        "?Scope=ObjectWorkspace&CommandId=Search&ObjectType=Maintenance%23"
        "&CommandData=RecId%2C%3D%2C0%2C9999999%2Cstring%2CAND%2C%7C"
    )


@pytest.mark.parametrize("response_kwargs", [{"status": 204}, {"json": {"value": []}}])
@responses.activate
def test_create_ticket_url_and_ticket_link_not_found(response_kwargs):
    responses.get(
        settings.NEURONS_URL_BASE + "/api/odata/businessobject/OCIncidents",
        **response_kwargs,
    )
    responses.get(
        settings.NEURONS_URL_BASE + "/api/odata/businessobject/Maintenances",
        **response_kwargs,
    )
    with pytest.raises(TicketLookupError, match="Ticket 11111 was not found in Ivanti Neurons"):
        create_ticket_url_and_ticket_link("11111")


@responses.activate
def test_create_ticket_url_and_ticket_link_api_error():
    responses.get(settings.NEURONS_URL_BASE + "/api/odata/businessobject/Maintenances", status=500)
    with pytest.raises(TicketLookupError, match="11111"):
        create_ticket_url_and_ticket_link("11111")


@pytest.fixture
def incident(default_user):
    source_type = SourceSystemType.objects.create(name="test")
    source = SourceSystem.objects.create(name="test", type=source_type, user=default_user)
    return Incident.objects.create(
        start_time=timezone.now(),
        source=source,
        source_incident_id="1",
        description="test incident",
        level=1,
        metadata={},
    )


@pytest.mark.django_db
@patch("geant_argus.geant_argus.incidents.views.update_alarm")
@patch("geant_argus.geant_argus.incidents.views.create_ticket_url_and_ticket_link")
def test_update_incident_ticket_lookup_failure(
    mock_create_ticket_url, mock_update_alarm, client, default_user, incident
):
    mock_create_ticket_url.side_effect = TicketLookupError(
        "Ticket 11111 was not found in Ivanti Neurons"
    )
    client.force_login(default_user)

    response = client.post(
        reverse("geant-incidents:update-incident", args=[incident.pk]),
        {"ticket_ref": "11111"},
        HTTP_HX_REQUEST="true",
    )

    assert response.status_code == 200
    assert response.headers["HX-Reswap"] == "none"
    assert "Ticket 11111 was not found in Ivanti Neurons" in response.content.decode()
    mock_update_alarm.assert_not_called()

    incident.refresh_from_db()
    assert incident.ticket_url == ""
    assert incident.metadata == {}
