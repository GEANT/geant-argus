from django.utils import timezone
import pytest

from geant_argus.geant_argus.incidents.bulk_actions import (
    bulk_clear_incidents,
    bulk_update_ticket_ref,
    clear_incident_in_metadata,
)
from geant_argus.geant_argus.incidents.common import TicketLookupError
from unittest.mock import patch, MagicMock


@pytest.fixture
def metadata():
    return {
        "phase": "FINALIZED",
        "status": "CLEAR",
        "comment": None,
        "version": "v0a5",
        "location": ["LISBON", "PDS"],
        "severity": "CRITICAL",
        "blacklist": {"applied": False},
        "endpoints": {
            "bgp": [
                {
                    "events": [
                        {
                            "is_up": False,
                            "init_time": "2024-11-05T17:09:50",
                            "clear_time": None,
                            "properties": {
                                "id": 15865744,
                                "peer": "159.226.10.14",
                                "status": "connected",
                                "idle_time": "2024-11-05T17:09:50",
                                "source_ip": "62.40.96.5",
                                "connect_time": "2024-11-05T17:09:57",
                                "snmp_trap_oid": "BGP4-MIB::bgpBackwardTransition",
                                "equipment_name": "rt1.mar.fr.geant.net",
                                "establish_time": None,
                            },
                        }
                    ],
                    "hostname": "rt1.mar.fr.geant.net",
                    "event_count": 1,
                    "remote_peer": "159.226.10.14",
                }
            ],
            "link": [
                {
                    "events": [
                        {
                            "is_up": False,
                            "init_time": "2024-11-06T15:21:35",
                            "clear_time": None,
                            "properties": {
                                "id": 15867174,
                                "oper_status": "down",
                                "admin_status": "up",
                                "oper_up_time": None,
                                "admin_up_time": "2024-11-06T15:21:35",
                                "snmp_trap_oid": "IF-MIB::linkDown",
                                "equipment_name": "mx2.lis.pt.geant.net",
                                "interface_name": "et-5/0/5",
                                "oper_down_time": "2024-11-06T15:21:35",
                                "admin_down_time": None,
                            },
                        },
                        {
                            "is_up": True,
                            "init_time": "2024-11-06T15:21:24",
                            "clear_time": "2024-11-06T15:21:25",
                            "properties": {
                                "id": 15867139,
                                "oper_status": "up",
                                "admin_status": "up",
                                "oper_up_time": "2024-11-06T15:21:25",
                                "admin_up_time": "2024-11-06T15:21:24",
                                "snmp_trap_oid": "IF-MIB::linkDown",
                                "equipment_name": "mx2.lis.pt.geant.net",
                                "interface_name": "et-5/0/5",
                                "oper_down_time": "2024-11-06T15:21:24",
                                "admin_down_time": None,
                            },
                        },
                    ],
                    "hostname": "mx2.lis.pt.geant.net",
                    "interface": "et-5/0/5",
                    "event_count": 2,
                },
            ],
            "coriant": [
                {
                    "port": "1-1.1-Optical-TTP",
                    "events": [
                        {
                            "is_up": False,
                            "init_time": "2024-11-06T15:21:37",
                            "clear_time": None,
                            "properties": {
                                "id": 124744,
                                "status": "Raised",
                                "severity": "critical",
                                "entity_string": "1-1.1-Optical-TTP",
                                "equipment_name": "MAD01-GRV1",
                                "probable_cause": "los",
                            },
                        }
                    ],
                    "ne_name": "MAD01-GRV1",
                    "event_count": 1,
                },
                {
                    "port": "1-1.4-Optical-100GbE-TTP",
                    "events": [
                        {
                            "is_up": True,
                            "init_time": "2024-11-06T15:21:37",
                            "clear_time": "2024-11-06T19:59:37",
                            "properties": {
                                "id": 124749,
                                "status": "Clear",
                                "severity": "major",
                                "entity_string": "1-1.4-Optical-100GbE-TTP",
                                "equipment_name": "MAD01-GRV1",
                                "probable_cause": "remoteFault",
                            },
                        }
                    ],
                    "ne_name": "MAD01-GRV1",
                    "event_count": 1,
                },
            ],
            "infinera": [
                {
                    "port": "2-A-1-S1-1",
                    "events": [
                        {
                            "is_up": False,
                            "init_time": "2024-11-06T20:13:16",
                            "clear_time": None,
                            "properties": {
                                "id": 221939,
                                "status": "Clear",
                                "severity": "Critical",
                                "object_name": "2-A-1-S1-1",
                                "object_type": "LOCAL_OPTICAL_SNC",
                                "equipment_name": "BOD01-MTC6-1",
                                "probable_cause": "Signaled SNC failure (COM0038)",
                            },
                        }
                    ],
                    "ne_name": "BOD01-MTC6-1",
                    "event_count": 1,
                },
                {
                    "port": "2-A-1-S1-2",
                    "events": [
                        {
                            "is_up": True,
                            "init_time": "2024-11-06T20:13:16",
                            "clear_time": "2024-11-06T20:14:55",
                            "properties": {
                                "id": 221944,
                                "status": "Clear",
                                "severity": "Critical",
                                "object_name": "2-A-1-S1-2",
                                "object_type": "LOCAL_OPTICAL_SNC",
                                "equipment_name": "BOD01-MTC6-1",
                                "probable_cause": "Signaled SNC failure (COM0038)",
                            },
                        }
                    ],
                    "ne_name": "BOD01-MTC6-1",
                    "event_count": 1,
                },
            ],
            "fiberlink": [
                {
                    "ne_a": "PDS01-MTC9-1",
                    "ne_b": "LIS01-MTC6-1",
                    "events": [
                        {
                            "is_up": False,
                            "init_time": "2024-11-06T15:21:50",
                            "clear_time": None,
                            "properties": {
                                "id": 221929,
                                "status": "Raised",
                                "severity": "Critical",
                                "object_name": "",
                                "object_type": "dstAlarmSeverity",
                                "equipment_name": "PDS01-MTC9-1/LIS01-MTC6-1",
                                "probable_cause": "unknown",
                            },
                        }
                    ],
                    "event_count": 1,
                }
            ],
        },
        "equipment": ["LIS01-MTC6-1", "PDS01-MTC9-1"],
        "init_time": "2024-11-06T15:21:51",
        "clear_time": "2024-11-06T19:59:37",
        "ticket_ref": "",
        "description": "LIS-MAD-DFROUTE Incident (BOD-GEN1-ESNET-23093-400G, LIS-MAD-IPTRUNK)",
        "short_lived": False,
        "endpoint_count": 22,
    }


def test_clear_incident_in_metadata(metadata):
    clear_time = timezone.now().isoformat()
    clear_incident_in_metadata(metadata, clear_time=clear_time)
    assert metadata["status"] == "CLEAR"
    assert metadata["clear_time"] == clear_time

    endpoints = metadata["endpoints"]
    assert endpoints["bgp"][0]["events"][0]["is_up"] is True
    assert endpoints["bgp"][0]["events"][0]["clear_time"] == clear_time
    assert endpoints["bgp"][0]["events"][0]["properties"]["establish_time"] == clear_time
    assert endpoints["bgp"][0]["events"][0]["properties"]["status"] == "established"

    assert endpoints["link"][0]["events"][0]["is_up"] is True
    assert endpoints["link"][0]["events"][0]["clear_time"] == clear_time
    assert endpoints["link"][0]["events"][0]["properties"]["oper_up_time"] == clear_time
    assert endpoints["link"][0]["events"][0]["properties"]["oper_up_time"] == clear_time

    assert endpoints["link"][0]["events"][1]["clear_time"] != clear_time
    assert endpoints["link"][0]["events"][1]["properties"]["oper_up_time"] != clear_time

    assert endpoints["coriant"][0]["events"][0]["is_up"] is True
    assert endpoints["coriant"][0]["events"][0]["clear_time"] == clear_time
    assert endpoints["coriant"][0]["events"][0]["properties"]["status"] == "Clear"

    assert endpoints["coriant"][1]["events"][0]["clear_time"] != clear_time

    assert endpoints["infinera"][0]["events"][0]["is_up"] is True
    assert endpoints["infinera"][0]["events"][0]["clear_time"] == clear_time
    assert endpoints["infinera"][0]["events"][0]["properties"]["status"] == "Clear"
    assert endpoints["infinera"][1]["events"][0]["clear_time"] != clear_time

    assert endpoints["fiberlink"][0]["events"][0]["is_up"] is True
    assert endpoints["fiberlink"][0]["events"][0]["clear_time"] == clear_time
    assert endpoints["fiberlink"][0]["events"][0]["properties"]["status"] == "Clear"


@pytest.mark.django_db
@patch("geant_argus.geant_argus.incidents.bulk_actions.clear_alarm")
def test_bulk_clear_incidents(mock_clear_alarm, default_user):
    actor = default_user
    qs = [MagicMock(metadata={"status": "ACTIVE", "endpoints": {}})]
    data = {"timestamp": timezone.now()}
    clear_time = data["timestamp"].replace(tzinfo=None).isoformat()
    mock_clear_alarm.return_value = True

    incidents = bulk_clear_incidents(actor, qs, data)

    assert len(incidents) == 1
    assert incidents[0].metadata["status"] == "CLEAR"
    assert incidents[0].metadata["clear_time"] == clear_time
    assert mock_clear_alarm.call_args == (
        (qs[0].source_incident_id, {"clear_time": clear_time, "username": actor.username}),
    )
    assert mock_clear_alarm.call_count == 1
    assert qs[0].save.call_count == 1


@pytest.mark.django_db
@patch("geant_argus.geant_argus.incidents.bulk_actions.update_alarm")
@patch("geant_argus.geant_argus.incidents.bulk_actions.create_ticket_url_and_ticket_link")
def test_bulk_update_ticket_ref(mock_create_ticket_url, mock_update_alarm, default_user):
    ticket_url = "https://neurons.example/incident/1"
    mock_create_ticket_url.return_value = (ticket_url, ticket_url)
    mock_update_alarm.return_value = True
    incident = MagicMock(metadata={})

    incidents = bulk_update_ticket_ref(default_user, [incident], {"ticket_ref": "11111"})

    assert incidents == [incident]
    mock_create_ticket_url.assert_called_once_with("11111")
    mock_update_alarm.assert_called_once_with(
        incident.source_incident_id,
        {"ticket_ref": "11111", "ticket_link": ticket_url},
    )
    assert incident.metadata == {"ticket_ref": "11111", "ticket_link": ticket_url}
    assert incident.ticket_url == ticket_url
    incident.save.assert_called_once()


@pytest.mark.django_db
@patch("geant_argus.geant_argus.incidents.bulk_actions.update_alarm")
@patch("geant_argus.geant_argus.incidents.bulk_actions.create_ticket_url_and_ticket_link")
def test_bulk_update_ticket_ref_lookup_failure(
    mock_create_ticket_url, mock_update_alarm, default_user
):
    mock_create_ticket_url.side_effect = TicketLookupError(
        "Ticket 11111 was not found in Ivanti Neurons"
    )
    incident = MagicMock(metadata={})

    with pytest.raises(TicketLookupError, match="11111"):
        bulk_update_ticket_ref(default_user, [incident], {"ticket_ref": "11111"})

    mock_update_alarm.assert_not_called()
    incident.save.assert_not_called()
    assert incident.metadata == {}


@pytest.mark.django_db
@patch("geant_argus.geant_argus.incidents.bulk_actions.update_alarm")
def test_bulk_update_ticket_ref_empty(mock_update_alarm, default_user):
    mock_update_alarm.return_value = True
    incident = MagicMock(metadata={"ticket_ref": "11111", "ticket_link": "https://old"})

    bulk_update_ticket_ref(default_user, [incident], {"ticket_ref": ""})

    assert incident.metadata == {"ticket_ref": "", "ticket_link": ""}
    assert incident.ticket_url == ""
    incident.save.assert_called_once()
