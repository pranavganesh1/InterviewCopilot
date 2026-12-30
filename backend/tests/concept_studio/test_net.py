import pytest

from app.concept_studio.simulations.net import (
    ethernet_frame,
    ipv4_subnet,
    tcp_handshake,
    tcp_window,
)

pytestmark = pytest.mark.pure


def test_network_teaching_numbers():
    assert ethernet_frame(500)["payload"] == 500
    assert ipv4_subnet("192.168.1.42", 24)["network"] == "192.168.1.0"
    assert ipv4_subnet("192.168.1.42", 24)["hosts"] == 254
    assert tcp_handshake(4)["established"] is True
    assert tcp_window(8, 8)["blocked"] is True
