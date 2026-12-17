import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).parents[1]
PACKAGE = "sp_api.asyncio.api.vendor_direct_fulfillment_sandbox_test_data"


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


def _load_sandbox_test_data():
    base = types.ModuleType("sp_api.asyncio.base")
    base.AsyncBaseClient = AsyncBaseClient
    implementation_name = (
        f"{PACKAGE}.vendor_direct_fulfillment_sandbox_test_data_2021_10_28"
    )
    implementation = types.ModuleType(implementation_name)
    implementation.VendorDirectFulfillmentSandboxTestDataV20211028 = type(
        "VendorDirectFulfillmentSandboxTestDataV20211028", (AsyncBaseClient,), {}
    )
    modules = {
        "sp_api": _package("sp_api"),
        "sp_api.asyncio": _package("sp_api.asyncio"),
        "sp_api.asyncio.api": _package("sp_api.asyncio.api"),
        PACKAGE: _package(PACKAGE),
        "sp_api.util": _package("sp_api.util"),
        "sp_api.asyncio.base": base,
        implementation_name: implementation,
    }
    with patch.dict(sys.modules, modules):
        _load_source(
            "sp_api.util.versioned_client", ROOT / "sp_api/util/versioned_client.py"
        )
        return _load_source(
            f"{PACKAGE}.vendor_direct_fulfillment_sandbox_test_data",
            ROOT
            / "sp_api/asyncio/api/vendor_direct_fulfillment_sandbox_test_data/vendor_direct_fulfillment_sandbox_test_data.py",
        )


sandbox_test_data = _load_sandbox_test_data()


class VendorDirectFulfillmentSandboxTestDataTests(unittest.TestCase):
    def test_version_enum_exposes_supported_values(self):
        version = sandbox_test_data.VendorDirectFulfillmentSandboxTestDataVersion

        self.assertEqual(version.V_2021_10_28.value, "2021-10-28")
        self.assertIs(version.LATEST, version.V_2021_10_28)
        self.assertEqual(version("2021-10-28"), version.V_2021_10_28)

    def test_default_dispatches_to_2021_10_28(self):
        with patch.object(
            sandbox_test_data.AsyncBaseClient, "__init__", return_value=None
        ) as init:
            client = sandbox_test_data.VendorDirectFulfillmentSandboxTestData()

        self.assertIsInstance(
            client, sandbox_test_data.VendorDirectFulfillmentSandboxTestDataV20211028
        )
        self.assertEqual(init.call_args.kwargs["version"], "2021-10-28")

    def test_explicit_version_and_latest_dispatch(self):
        version = sandbox_test_data.VendorDirectFulfillmentSandboxTestDataVersion
        with patch.object(
            sandbox_test_data.AsyncBaseClient, "__init__", return_value=None
        ) as init:
            for requested in (version.V_2021_10_28, version.LATEST, "2021-10-28"):
                with self.subTest(requested=requested):
                    client = sandbox_test_data.VendorDirectFulfillmentSandboxTestData(
                        version=requested
                    )
                    self.assertIsInstance(
                        client,
                        sandbox_test_data.VendorDirectFulfillmentSandboxTestDataV20211028,
                    )
                    self.assertEqual(
                        init.call_args.kwargs["version"], "2021-10-28"
                    )

    def test_unsupported_version_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported version"):
            sandbox_test_data.VendorDirectFulfillmentSandboxTestData(
                version="unsupported"
            )


if __name__ == "__main__":
    unittest.main()
