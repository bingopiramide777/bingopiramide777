import unittest

from nucleo import mineria
from nucleo.firmas import verificar_digest_evm


class MineriaTest(unittest.TestCase):
    """El vale debe ser el mismo EIP-712 que valida el contrato desplegado."""

    CLAVE = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
    DIRECCION = "0x70997970c51812dc3a010c7d01b50e0d17dc79c8"
    CONTRATO = "0x9d83f357034ffc2e1a2fc5632b9214811bf7e8f0"
    REPORT_HASH = "0x" + "11" * 32
    UNIDADES = {"relay": 3, "store": 2, "uptime": 100, "call": 4, "reputation": 5}
    DEADLINE = 1_800_000_000

    def test_constantes_eip712(self):
        self.assertEqual(
            mineria.TIPO_DOMINIO.hex(),
            "8b73c3c69bb8fe3d512ecc4cf759cc79239f7b179b0ffacaa9a75d522b39400f")
        self.assertEqual(
            mineria.HASH_NOMBRE.hex(),
            "2521da9e9ca2ab0dd47e3bfd94e3c417b5bcf0972c08ecab56909ffe34acecca")
        self.assertEqual(
            mineria.HASH_VERSION.hex(),
            "c89efdaa54c0f20c7adf612882df0950f5a951637e0307cdcb4c672f298b8bc6")
        self.assertEqual(
            mineria.TIPO_VALE.hex(),
            "ce0e0610f5c408b61390054f5545b194a117387548b01346e048d614906ffc66")

    def test_domain_separator(self):
        self.assertEqual(
            mineria.domain_separator(137, self.CONTRATO).hex(),
            "b8727fdae9ff7a7355fdb6d050045b1010a76cf5399a86c52de52ab51e332e62")

    def test_digest_eip712(self):
        digest = mineria.digest_voucher(
            137, self.CONTRATO, self.DIRECCION, self.REPORT_HASH,
            self.UNIDADES, self.DEADLINE)
        self.assertEqual(
            digest.hex(),
            "693408fc1aad7d8046faef7f135c1d9449fa7bc0632d0f5dda43d69a8ebed9e1")

    def test_firmar_voucher_recupera_el_oraculo(self):
        firma = bytes.fromhex(mineria.firmar_voucher(
            self.CLAVE, 137, self.CONTRATO, self.DIRECCION, self.REPORT_HASH,
            self.UNIDADES, self.DEADLINE)[2:])
        digest = mineria.digest_voucher(
            137, self.CONTRATO, self.DIRECCION, self.REPORT_HASH,
            self.UNIDADES, self.DEADLINE)
        self.assertEqual(len(firma), 65)
        self.assertIn(firma[64], (27, 28))
        self.assertTrue(verificar_digest_evm(self.DIRECCION, digest, firma))

    def test_firma_de_otra_clave_no_sirve(self):
        firma = bytes.fromhex(mineria.firmar_voucher(
            "0x" + "22" * 32, 137, self.CONTRATO, self.DIRECCION,
            self.REPORT_HASH, self.UNIDADES, self.DEADLINE)[2:])
        digest = mineria.digest_voucher(
            137, self.CONTRATO, self.DIRECCION, self.REPORT_HASH,
            self.UNIDADES, self.DEADLINE)
        self.assertFalse(verificar_digest_evm(self.DIRECCION, digest, firma))

    def test_score_y_recompensa(self):
        self.assertEqual(mineria.score_de(self.UNIDADES), 186)
        self.assertEqual(mineria.reward_units(self.UNIDADES), 186 * 10 ** 15)

    def test_direccion_de_clave(self):
        self.assertEqual(mineria.direccion_de_clave(self.CLAVE), self.DIRECCION)

    def test_report_hash_es_determinista(self):
        self.assertEqual(
            mineria.report_hash_for("peer-1", 123),
            mineria.report_hash_for("peer-1", 123))
        self.assertNotEqual(
            mineria.report_hash_for("peer-1", 123),
            mineria.report_hash_for("peer-1", 124))


if __name__ == "__main__":
    unittest.main()
