from typing import Iterator
from unittest.mock import patch

import pytest
from solders.keypair import Keypair

from solinpy.client.client import SolanaRPCClient
from solinpy.client.entities import RPCConfig
from solinpy.client.rpc_mock import RPCMockTransport
from solinpy.utils.airdrop import create_airdrop, request_airdrop


def _status(confirmation: str) -> dict:
    return {"value": [{"confirmationStatus": confirmation, "err": None}]}


@pytest.fixture
def transport() -> Iterator[RPCMockTransport]:
    """Faz create_airdrop usar o cliente real com respostas RPC simuladas."""
    mock_transport = RPCMockTransport()

    def build_client(config: RPCConfig) -> SolanaRPCClient:
        return SolanaRPCClient(config, transport=mock_transport)

    with patch("solinpy.utils.airdrop.SolanaRPCClient", side_effect=build_client):
        yield mock_transport


def _methods(transport: RPCMockTransport) -> list:
    return [req["method"] for req in transport.requests]


class TestRequestAirdrop:
    """Testes para create_airdrop / request_airdrop."""

    def test_create_airdrop_devnet_success(self, transport: RPCMockTransport) -> None:
        keypair = Keypair()
        transport.queue_result("requestAirdrop", "fake_signature_create")
        transport.queue_result("getSignatureStatuses", _status("confirmed"))
        transport.queue_result("getBalance", {"value": 1_000_000_000})

        result = create_airdrop(keypair, cluster="devnet")

        assert result == {
            "signature": "fake_signature_create",
            "confirmed": True,
            "balance": 1_000_000_000,
        }
        assert _methods(transport) == ["requestAirdrop", "getSignatureStatuses", "getBalance"]

    def test_airdrop_devnet_sends_expected_params(self, transport: RPCMockTransport) -> None:
        keypair = Keypair()
        transport.queue_result("requestAirdrop", "fake_signature_123")
        transport.queue_result("getSignatureStatuses", _status("confirmed"))
        transport.queue_result("getBalance", {"value": 1_000_000_000})

        result = request_airdrop(keypair, cluster="devnet")

        assert result["signature"] == "fake_signature_123"
        assert transport.requests[0]["params"] == [str(keypair.pubkey()), 1_000_000_000]
        assert transport.requests[1]["params"] == [["fake_signature_123"]]
        assert transport.requests[2]["params"] == [str(keypair.pubkey())]

    def test_airdrop_testnet_finalized(self, transport: RPCMockTransport) -> None:
        transport.queue_result("requestAirdrop", "fake_signature_456")
        transport.queue_result("getSignatureStatuses", _status("finalized"))
        transport.queue_result("getBalance", {"value": 2_000_000_000})

        result = request_airdrop(Keypair(), cluster="testnet")

        assert result["confirmed"] is True
        assert result["balance"] == 2_000_000_000

    def test_airdrop_invalid_cluster(self) -> None:
        with pytest.raises(ValueError) as exc_info:
            request_airdrop(Keypair(), cluster="mainnet")

        assert "devnet" in str(exc_info.value)
        assert "testnet" in str(exc_info.value)

    def test_airdrop_custom_lamports(self, transport: RPCMockTransport) -> None:
        keypair = Keypair()
        custom_lamports = 500_000_000
        transport.queue_result("requestAirdrop", "fake_signature_789")
        transport.queue_result("getSignatureStatuses", _status("confirmed"))
        transport.queue_result("getBalance", {"value": custom_lamports})

        result = request_airdrop(keypair, cluster="devnet", lamports=custom_lamports)

        assert result["balance"] == custom_lamports
        assert transport.requests[0]["params"] == [str(keypair.pubkey()), custom_lamports]

    def test_airdrop_timeout_error(self, transport: RPCMockTransport) -> None:
        transport.queue_result("requestAirdrop", "fake_signature_timeout")
        for _ in range(20):
            transport.queue_result("getSignatureStatuses", {"value": [None]})

        with pytest.raises(TimeoutError) as exc_info:
            request_airdrop(Keypair(), cluster="devnet", timeout=0.1, poll_interval=0.02)

        assert "não foi confirmado" in str(exc_info.value)
        assert "getBalance" not in _methods(transport)

    def test_airdrop_polling_until_confirmed(self, transport: RPCMockTransport) -> None:
        transport.queue_result("requestAirdrop", "fake_signature_polling")
        transport.queue_result("getSignatureStatuses", {"value": [None]})
        transport.queue_result("getSignatureStatuses", _status("processed"))
        transport.queue_result("getSignatureStatuses", _status("confirmed"))
        transport.queue_result("getBalance", {"value": 1_000_000_000})

        result = request_airdrop(Keypair(), cluster="devnet", timeout=5.0, poll_interval=0.01)

        assert result["confirmed"] is True
        assert _methods(transport).count("getSignatureStatuses") == 3
