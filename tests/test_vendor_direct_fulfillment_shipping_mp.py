import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).parents[1]
PACKAGE = "sp_api.asyncio.api.vendor_direct_fulfillment_shipping"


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


class AsyncBaseClient:
    pass


def _implementation(name, class_name):
    module = types.ModuleType(name)
    module.__dict__[class_name] = type(class_name, (AsyncBaseClient,), {})
    return module


def _load_shipping():
    base = types.ModuleType("sp_api.asyncio.base")
    base.AsyncBaseClient = AsyncBaseClient
    modules = {
        "sp_api": _package("sp_api"),
        "sp_api.asyncio": _package("sp_api.asyncio"),
        "sp_api.asyncio.api": _package("sp_api.asyncio.api"),
        PACKAGE: _package(PACKAGE),
        "sp_api.util": _package("sp_api.util"),
        "sp_api.asyncio.base": base,
        f"{PACKAGE}.vendor_direct_fulfillment_shipping_v1": _implementation(
            f"{PACKAGE}.vendor_direct_fulfillment_shipping_v1",
            "VendorDirectFulfillmentShippingV1",
        ),
        f"{PACKAGE}.vendor_direct_fulfillment_shipping_2021_12_28": _implementation(
            f"{PACKAGE}.vendor_direct_fulfillment_shipping_2021_12_28",
            "VendorDirectFulfillmentShippingV20211228",
        ),
    }
    with patch.dict(sys.modules, modules):
        _load_source(
            "sp_api.util.versioned_client", ROOT / "sp_api/util/versioned_client.py"
        )
        return _load_source(
            f"{PACKAGE}.vendor_direct_fulfillment_shipping",
            ROOT
            / "sp_api/asyncio/api/vendor_direct_fulfillment_shipping/vendor_direct_fulfillment_shipping.py",
        )


shipping = _load_shipping()


class VendorDirectFulfillmentShippingTests(unittest.TestCase):
    def test_version_enum_exposes_supported_values(self):
        version = shipping.VendorDirectFulfillmentShippingVersion

        self.assertEqual(version.V1.value, "v1")
        self.assertEqual(version.V_2021_12_28.value, "2021-12-28")
        self.assertIs(version.LATEST, version.V_2021_12_28)

    def test_default_dispatches_to_v1(self):
        with patch.object(shipping.AsyncBaseClient, "__init__", return_value=None) as init:
            client = shipping.VendorDirectFulfillmentShipping()

        self.assertIsInstance(client, shipping.VendorDirectFulfillmentShippingV1)
        self.assertEqual(init.call_count, 1)
        self.assertEqual(init.call_args.kwargs["version"], "v1")

    def test_explicit_versions_dispatch_to_matching_implementations(self):
        version = shipping.VendorDirectFulfillmentShippingVersion
        cases = (
            (version.V1, shipping.VendorDirectFulfillmentShippingV1, "v1"),
            (
                version.V_2021_12_28,
                shipping.VendorDirectFulfillmentShippingV20211228,
                "2021-12-28",
            ),
            (
                version.LATEST,
                shipping.VendorDirectFulfillmentShippingV20211228,
                "2021-12-28",
            ),
        )

        with patch.object(shipping.AsyncBaseClient, "__init__", return_value=None) as init:
            for requested, implementation, normalized in cases:
                with self.subTest(requested=requested):
                    client = shipping.VendorDirectFulfillmentShipping(version=requested)
                    self.assertIsInstance(client, implementation)
                    self.assertEqual(init.call_args.kwargs["version"], normalized)

    def test_unsupported_version_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported version"):
            shipping.VendorDirectFulfillmentShipping(version="unsupported")


if __name__ == "__main__":
    unittest.main()
