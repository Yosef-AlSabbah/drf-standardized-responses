"""Tests of the example. They also check the built package before a release."""

from django.test import Client, TestCase

from drf_standardized_responses.testing import (
    assert_error,
    assert_paginated,
    assert_success,
)


class ShopTests(TestCase):
    """Go through the example as a client would."""

    def test_products(self):
        """List, create, buy and delete."""
        items = assert_paginated(self.client.get("/api/products/?page_size=3"), count=4)
        self.assertEqual(items[0], {"id": 1, "name": "Olive oil", "stock": 0})

        assert_error(
            self.client.post("/api/products/", {}),
            status=400,
            code="validation_error",
            fields=["name"],
        )
        product = assert_success(
            self.client.post("/api/products/", {"name": "Tea", "stock": 1}), status=201
        )

        url = f"/api/products/{product['id']}/"
        self.assertEqual(
            self.client.post(url + "buy/").json()["message"], "Enjoy your Tea"
        )
        assert_error(self.client.post(url + "buy/"), status=409, code="out_of_stock")
        self.assertEqual(self.client.delete(url).content, b"")
        assert_error(self.client.get(url), status=404, code="not_found")

    def test_crash(self):
        """The client learns nothing, but gets the id that is in the log."""
        client = Client(raise_request_exception=False)
        with self.assertLogs("drf_standardized_responses", "ERROR") as logs:
            response = client.get("/api/crash/")
        body = assert_error(response, status=500, code="server_error")
        self.assertNotIn("Only the log", response.content.decode())
        self.assertIn("Only the log", logs.output[0])
        self.assertEqual(body["meta"]["request_id"], response["X-Request-ID"])

    def test_other_urls(self):
        """The opted-out view, an unknown URL and the documentation."""
        self.assertEqual(self.client.get("/health/").json(), {"status": "ok"})
        assert_error(self.client.get("/nowhere/"), status=404, code="not_found")
        self.assertContains(self.client.get("/schema/"), "StandardPaginatedProductList")
