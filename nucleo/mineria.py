"""Relé de minería BGP: firma "vales" con la clave del oráculo (secp256k1).

El contrato desplegado NO se fía de las unidades que manda el cliente: solo paga
si la firma ECDSA corresponde a `reportSigner`. El vale usa EIP-712:

    domain = "BingoPiramide777", version "1", chainId y contrato
    struct = MiningClaim(user, reportHash, relay, store, uptime, call, reputation, deadline)

Aquí se construye el mismo digest que el contrato y se firma con la clave privada
del oráculo, que vive solo en el servidor (REPORT_SIGNER_KEY). Nunca se manda la
clave al navegador.
"""

from __future__ import annotations

import secrets

from .firmas import (
    keccak256,
    _SECP_N,
    _SECP_G,
    _secp_mul,
    _direccion_evm,
)

# Pesos idénticos a los del contrato y del frontend.
PESOS = {"relay": 5, "store": 8, "uptime": 1, "call": 10, "reputation": 3}
REWARD_FACTOR = 10 ** 15  # 0.001 BGP por punto

# EIP-712 del contrato desplegado (los hashes están comprobados contra la cadena).
NOMBRE_DOMINIO = "BingoPiramide777"
VERSION_DOMINIO = "1"
TIPO_DOMINIO = keccak256(
    b"EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)")
HASH_NOMBRE = keccak256(NOMBRE_DOMINIO.encode())
HASH_VERSION = keccak256(VERSION_DOMINIO.encode())
TIPO_VALE = keccak256(
    b"MiningClaim(address user,bytes32 reportHash,uint256 relayUnits,"
    b"uint256 storeUnits,uint256 uptimeUnits,uint256 callUnits,"
    b"uint256 reputationUnits,uint256 deadline)")


def score_de(unidades: dict) -> int:
    """Puntos de score a partir de las unidades (mismos pesos que el contrato)."""
    return (int(unidades.get("relay", 0)) * PESOS["relay"]
            + int(unidades.get("store", 0)) * PESOS["store"]
            + int(unidades.get("uptime", 0)) * PESOS["uptime"]
            + int(unidades.get("call", 0)) * PESOS["call"]
            + int(unidades.get("reputation", 0)) * PESOS["reputation"])


def reward_units(unidades: dict, reward_factor: int = REWARD_FACTOR) -> int:
    """Importe base (informative; el contrato aplica halving y tope)."""
    return score_de(unidades) * reward_factor


def report_hash_for(peer_id: str, nonce: int) -> str:
    """bytes32 determinista y único por informe (anti-replay)."""
    cuerpo = f"{peer_id}:{int(nonce)}".encode("utf-8")
    return "0x" + keccak256(cuerpo).hex()


def _palabra_uint(valor: int) -> bytes:
    return int(valor).to_bytes(32, "big")


def _palabra_direccion(direccion: str) -> bytes:
    crudo = bytes.fromhex(direccion[2:] if direccion.startswith("0x") else direccion)
    return crudo.rjust(32, b"\x00")


def _palabra_bytes32(hexstr: str) -> bytes:
    s = hexstr[2:] if hexstr.startswith("0x") else hexstr
    return bytes.fromhex(s).rjust(32, b"\x00")


def domain_separator(chain_id: int, contract: str) -> bytes:
    """Separador EIP-712 del contrato desplegado."""
    return keccak256(b"".join([
        _palabra_bytes32(TIPO_DOMINIO.hex()),
        _palabra_bytes32(HASH_NOMBRE.hex()),
        _palabra_bytes32(HASH_VERSION.hex()),
        _palabra_uint(chain_id),
        _palabra_direccion(contract),
    ]))


def digest_voucher(chain_id: int, contract: str, user: str, report_hash: str,
                   unidades: dict, deadline: int) -> bytes:
    """Digest EIP-712 que espera `claimMiningReward` en el contrato desplegado."""
    estructura = keccak256(b"".join([
        _palabra_bytes32(TIPO_VALE.hex()),
        _palabra_direccion(user),
        _palabra_bytes32(report_hash),
        _palabra_uint(unidades.get("relay", 0)),
        _palabra_uint(unidades.get("store", 0)),
        _palabra_uint(unidades.get("uptime", 0)),
        _palabra_uint(unidades.get("call", 0)),
        _palabra_uint(unidades.get("reputation", 0)),
        _palabra_uint(deadline),
    ]))
    return keccak256(b"\x19\x01" + domain_separator(chain_id, contract) + estructura)


def direccion_de_clave(clave_hex: str) -> str:
    """Dirección EVM (0x…) que deriva la clave privada del oráculo."""
    d = int(clave_hex, 16)
    return _direccion_evm(_secp_mul(d, _SECP_G))


def firmar_voucher(clave_hex: str, chain_id: int, contract: str, user: str,
                   report_hash: str, unidades: dict, deadline: int) -> str:
    """Firma el vale y devuelve r||s||v (65 bytes) en hex."""
    d = int(clave_hex, 16)
    z = int.from_bytes(digest_voucher(chain_id, contract, user, report_hash, unidades, deadline), "big")
    while True:
        k = secrets.randbelow(_SECP_N - 1) + 1
        R = _secp_mul(k, _SECP_G)
        r = R[0] % _SECP_N
        if r == 0:
            continue
        s = (pow(k, -1, _SECP_N) * (z + r * d)) % _SECP_N
        if s == 0:
            continue
        recid = (R[1] & 1) | (2 if R[0] >= _SECP_N else 0)
        if s > _SECP_N // 2:      # low-s (Ethereum)
            s = _SECP_N - s
            recid ^= 1
        v = recid + 27
        return "0x" + r.to_bytes(32, "big").hex() + s.to_bytes(32, "big").hex() + bytes([v]).hex()