import os
import sys
import json
import requests
from typing import Any, Dict, List, Optional, Tuple

from eth_utils import keccak


TARGET_TO = "0x3819c7071f2bc39c83187bf5b5aea79fa3e37c42".lower()
SIG = "registerData(bytes32,bytes32,address,address)"
SELECTOR = "0x" + keccak(text=SIG)[:4].hex()

DEFAULT_API_URL = "https://eth-sepolia.g.alchemy.com/v2/oKxs-03sij-U_N0iOlrSsZFr29-IqbuF"


def rpc(api_url: str, method: str, params: list) -> Any:
    payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    r = requests.post(api_url, json=payload, timeout=60)
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"RPC error calling {method}: {data['error']}")
    return data["result"]


def get_tx(api_url: str, tx_hash: str) -> Dict[str, Any]:
    tx = rpc(api_url, "eth_getTransactionByHash", [tx_hash])
    if tx is None:
        raise ValueError("Transaction not found (check hash / network).")
    return tx


def try_debug_trace_calltracer(api_url: str, tx_hash: str) -> Optional[Dict[str, Any]]:
    # Geth-style debug trace with callTracer, commonly supported by Alchemy on Ethereum networks.
    try:
        return rpc(
            api_url,
            "debug_traceTransaction",
            [tx_hash, {"tracer": "callTracer", "timeout": "60s"}],
        )
    except Exception:
        return None


def try_trace_transaction(api_url: str, tx_hash: str) -> Optional[List[Dict[str, Any]]]:
    # Parity/OpenEthereum trace API (flat list). Some providers enable this as "trace_transaction".
    try:
        return rpc(api_url, "trace_transaction", [tx_hash])
    except Exception:
        return None


def find_in_calltree(
    node: Dict[str, Any],
    depth: int,
    path: List[int],
) -> Optional[Tuple[List[int], Dict[str, Any]]]:
    """
    callTracer node shape (typical):
      { "type": "...", "from": "...", "to": "...", "input": "0x...", "calls": [ ... ] }
    """
    to = (node.get("to") or "").lower()
    inp = (node.get("input") or "").lower()

    if depth >= 1 and to == TARGET_TO and inp.startswith(SELECTOR):
        return (path, node)

    calls = node.get("calls") or []
    for i, child in enumerate(calls):
        found = find_in_calltree(child, depth + 1, path + [i])
        if found:
            return found
    return None


def find_in_flat_traces(traces: List[Dict[str, Any]]) -> Optional[Tuple[List[int], Dict[str, Any]]]:
    """
    trace_transaction entries typically have:
      { "action": {"to": "...", "input": "0x..."}, "traceAddress": [..] }
    Internal calls have non-empty traceAddress.
    """
    for t in traces:
        trace_addr = t.get("traceAddress") or []
        action = t.get("action") or {}
        to = (action.get("to") or "").lower()
        inp = (action.get("input") or "").lower()

        if len(trace_addr) >= 1 and to == TARGET_TO and inp.startswith(SELECTOR):
            return (trace_addr, t)
    return None


def main() -> int:

    if len(sys.argv) != 2:
        print("Usage: python tx_analyzer.py <TX_HASH>", file=sys.stderr)
        return 2

    tx_hash = sys.argv[1].strip()
    api_url = os.getenv("API_URL", DEFAULT_API_URL).strip()

    # Fetch tx just to validate it exists and to help debugging output.
    tx = get_tx(api_url, tx_hash)
    print(f"tx: {tx_hash}")
    print(f"from: {tx.get('from')}")
    print(f"to (top-level): {tx.get('to')}")
    print(f"expected internal callee: {TARGET_TO}")
    print(f"expected signature: {SIG}")
    print(f"expected selector: {SELECTOR}")

    trace = try_debug_trace_calltracer(api_url, tx_hash)
    if trace is not None:
        print(trace)
        found = find_in_calltree(trace, depth=0, path=[])
        if not found:
            print("FAIL: no matching INTERNAL call found in debug_traceTransaction callTracer output.")
            return 1
        path, node = found
        print("PASS: found matching INTERNAL call (callTracer).")
        print(f"call path (child indexes): {path}")
        print(f"matched to: {node.get('to')}")
        print(f"matched input prefix: {(node.get('input') or '')[:10]}")
        return 0

    print(
        "ERROR: Could not retrieve internal traces. "
        "Your RPC may not support debug_traceTransaction or trace_transaction.",
        file=sys.stderr,
    )
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
