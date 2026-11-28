<div align="center">

<img src=".assets/Logo_SolInPy%20(6).png" alt="SolInPy logo" width="220">

# SolInPy

**A Python SDK for Solana: RPC, wallets, SPL tokens and Anchor, all typed and tested.**

[![CI](https://github.com/carcaras/solinpy/actions/workflows/ci.yml/badge.svg)](https://github.com/carcaras/solinpy/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/solinpy?color=9945FF)](https://pypi.org/project/solinpy/)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-14F195)](LICENSE)
[![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64)](https://github.com/astral-sh/ruff)
[![mypy: strict](https://img.shields.io/badge/mypy-strict-2A6DB2)](https://mypy-lang.org/)

[Installation](#installation) ·
[Quickstart](#quickstart-devnet) ·
[Docs](https://github.com/carcaras/solinpy/tree/main/docs) ·
[Contributing](#contributing) ·
[Roadmap](https://github.com/carcaras/solinpy/blob/main/TODO.md)

</div>

---

SolInPy (`solinpy`) is a Python 3.10+ SDK for Solana, built on
[`solders`](https://github.com/kevinheavey/solders).

## Features

| | Feature | What you get |
|---|---|---|
| 🔌 | **RPC clients** | `SolanaRPCClient` (sync, standard library) and `SolanaAsyncRPCClient` (async, `httpx`), with the same methods, timeouts and retries with exponential backoff. |
| 🚨 | **Errors** | A single `RPCError` carrying `message`, `code`, `method` and `context`. |
| 👛 | **Wallets** | Generate keypairs, load Solana CLI JSON keypair files, derive keys from BIP39 seed phrases (SLIP-0010 Ed25519). |
| 💧 | **Airdrops** | Devnet/testnet airdrops that wait for confirmation. |
| 🪙 | **SPL Token** | One-call transfers that create the receiver's associated token account when missing, plus TransferChecked / MintTo / InitializeMint2 / SetAuthority instruction builders. |
| ⚓ | **Anchor** | Load an Anchor IDL at runtime and call its instructions. |
| 🧪 | **Testing** | `RPCMockTransport`, for offline tests that still exercise the real client code. |

> [!TIP]
> Full documentation lives in [`docs/`](https://github.com/carcaras/solinpy/tree/main/docs)
> (MkDocs; preview with `mkdocs serve`).

## Installation

```bash
pip install "git+https://github.com/carcaras/solinpy.git"
```

> [!NOTE]
> The PyPI release (`pip install solinpy`, version 0.1.7) predates the async client,
> the Anchor module, `solinpy.client.exceptions`, the `request_airdrop` /
> `get_signature_statuses` client methods, and `send_transaction` accepting solders
> transactions. Install from GitHub to get what this README describes.

## Quickstart (devnet)

```python
from solders.hash import Hash
from solders.message import Message
from solders.system_program import TransferParams, transfer
from solders.transaction import Transaction

from solinpy.client import RPCConfig, RPCError, SolanaRPCClient
from solinpy.utils.airdrop import create_airdrop
from solinpy.wallet.manager import WalletManager

client = SolanaRPCClient(RPCConfig(cluster="devnet"))
wallet = WalletManager.generate_keypair()

try:
    airdrop = create_airdrop(wallet, cluster="devnet", lamports=500_000_000)
except RPCError as err:          # the public faucet is rate limited
    raise SystemExit(f"airdrop failed: {err}")
print("balance:", client.get_sol_balance(str(wallet.pubkey())), "SOL")

# Send 0.001 SOL. send_transaction accepts a solders Transaction, bytes or a base64 str.
receiver = WalletManager.generate_keypair().pubkey()
ix = transfer(TransferParams(from_pubkey=wallet.pubkey(), to_pubkey=receiver, lamports=1_000_000))
blockhash = Hash.from_string(str(client.get_latest_blockhash()))
tx = Transaction([wallet], Message([ix], wallet.pubkey()), blockhash)
print("signature:", client.send_transaction(tx))
```

### SPL token transfer

```python
from solinpy.transaction.token import send_token_transfer

signature = send_token_transfer(
    client=client,                  # sync SolanaRPCClient (async: send_token_transfer_async)
    sender_keypair=wallet,
    destination_wallet="<receiver wallet address>",
    token_mint="<mint address>",
    amount=1_500_000,               # base units (1.5 tokens with 6 decimals)
    decimals=6,                     # must match the mint
)
```

### Async

```python
import asyncio

from solinpy.client import SolanaAsyncRPCClient


async def main() -> None:
    client = SolanaAsyncRPCClient()  # devnet
    print(await client.get_latest_blockhash())


asyncio.run(main())
```

### Seed phrase

```python
from solinpy.wallet.mnemonic import import_from_mnemonic

kp = import_from_mnemonic("<12/18/24 words>", derivation_path="m/44'/501'/0'/0'")
```

### Anchor

```python
from solinpy.anchor import Program

program = Program.load("target/idl/my_program.json", client)   # sync or async client
ix = program.instruction.initialize(42, accounts={"user": "<address>"})  # build only
sig = program.rpc.initialize(42, accounts={"user": "<address>"}, signers=[wallet])
```

Both the old (Anchor < 0.30) and new (≥ 0.30) IDL formats load. PDAs are not derived for you,
and generics and type aliases are not supported yet. See the Anchor guide in the docs.

### Errors

```python
from solinpy.client import RPCError

try:
    client.get_balance("not-an-address")
except RPCError as err:
    print(err.message, err.code, err.method, err.context)
```

`solinpy.client.execptions` (old, misspelled module name) still works but emits a
`DeprecationWarning`. Import from `solinpy.client` or `solinpy.client.exceptions`.

## Project structure

```text
solinpy/
├── client/       # SolanaRPCClient, SolanaAsyncRPCClient, RPCConfig, RPCError, RPCMockTransport
├── wallet/       # WalletManager, import_from_mnemonic
├── transaction/  # SPL Token instructions and send_token_transfer
├── utils/        # airdrops, account decoder
└── anchor/       # Program (IDL runtime) and Borsh serializer
```

## Contributing

```bash
pip install -r requirements.txt && pip install -e .
ruff check .
mypy solinpy
pytest solinpy -q     # pass the path; a bare `pytest` also collects the local scripts/ folder
```

Unit tests must not touch the network (an autouse fixture blocks it). Devnet integration tests
run only with `SOLINPY_RUN_DEVNET_INTEGRATION=1`. See
[`docs/contributing.md`](https://github.com/carcaras/solinpy/blob/main/docs/contributing.md).

Roadmap: [`TODO.md`](https://github.com/carcaras/solinpy/blob/main/TODO.md).

## License

[MIT](LICENSE) © 2026 Carcará Team
