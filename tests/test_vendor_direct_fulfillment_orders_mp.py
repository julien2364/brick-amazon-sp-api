import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).parents[1]
PACKAGE = "sp_api.asyncio.api.vendor_direct_fulfillment_orders"


def _load_source(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _package(name):
    module = types.ModuleType(name)
    module.__path__ = []
    return module


def _implementation(name, class_name):
    module = types.ModuleType(name)
    module.__dict__[class_name] = type(class_name, (AsyncBaseClient,), {})
    return module


class AsyncBaseClient:
    pass


def _load_orders():
    base = types.ModuleType("sp_api.asyncio.base")
    base.AsyncBaseClient = AsyncBaseClient
    modules = {
        "sp_api": _package("sp_api"),
        "sp_api.asyncio": _package("sp_api.asyncio"),
        "sp_api.asyncio.api": _package("sp_api.asyncio.api"),
        PACKAGE: _package(PACKAGE),
        "sp_api.util": _package("sp_api.util"),
        "sp_api.asyncio.base": base,
        f"{PACKAGE}.vendor_direct_fulfillment_orders_v1": _implementation(
            f"{PACKAGE}.vendor_direct_fulfillment_orders_v1",
            "VendorDirectFulfillmentOrdersV1",
        ),
        f"{PACKAGE}.vendor_direct_fulfillment_orders_2021_12_28": _implementation(
            f"{PACKAGE}.vendor_direct_fulfillment_orders_2021_12_28",
            "VendorDirectFulfillmentOrdersV20211228",
        ),
    }
    with patch.dict(sys.modules, modules):
        _load_source(
            "sp_api.util.versioned_client", ROOT / "sp_api/util/versioned_client.py"
        )
        return _load_source(
            f"{PACKAGE}.vendor_direct_fulfillment_orders",
            ROOT
            / "sp_api/asyncio/api/vendor_direct_fulfillment_orders/vendor_direct_fulfillment_orders.py",
        )


orders = _load_orders()


class VendorDirectFulfillmentOrdersTests(unittest.TestCase):
    def test_version_enum_exposes_supported_values(self):
        version = orders.VendorDirectFulfillmentOrdersVersion

        self.assertEqual(version.V1.value, "v1")
        self.assertEqual(version.V_2021_12_28.value, "2021-12-28")
        self.assertIs(version.LATEST, version.V_2021_12_28)

    def test_default_dispatches_to_v1(self):
        with patch.object(orders.AsyncBaseClient, "__init__", return_value=None) as init:
            client = orders.VendorDirectFulfillmentOrders()

        self.assertIsInstance(client, orders.VendorDirectFulfillmentOrdersV1)
        self.assertEqual(init.call_count, 1)
        self.assertEqual(init.call_args.kwargs["version"], "v1")

    def test_explicit_versions_dispatch_to_matching_implementations(self):
        version = orders.VendorDirectFulfillmentOrdersVersion
        cases = (
            (version.V1, orders.VendorDirectFulfillmentOrdersV1, "v1"),
            (
                version.V_2021_12_28,
                orders.VendorDirectFulfillmentOrdersV20211228,
                "2021-12-28",
            ),
            (
                version.LATEST,
                orders.VendorDirectFulfillmentOrdersV20211228,
                "2021-12-28",
            ),
        )

        with patch.object(orders.AsyncBaseClient, "__init__", return_value=None) as init:
            for requested, implementation, normalized in cases:
                with self.subTest(requested=requested):
                    client = orders.VendorDirectFulfillmentOrders(version=requested)
                    self.assertIsInstance(client, implementation)
                    self.assertEqual(init.call_args.kwargs["version"], normalized)

    def test_unsupported_version_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported version"):
            orders.VendorDirectFulfillmentOrders(version="unsupported")


if __name__ == "__main__":
    unittest.main()
