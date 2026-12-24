
import csv
import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "Application is running"


def test_invoice_list_endpoint(client):
    response = client.get("/api/invoices?client_id=1")

    assert response.status_code == 200

    data = response.json()

    assert "invoices" in data
    assert "total" in data
    assert data["client_id"] == 1
    assert isinstance(data["invoices"], list)


def test_invoice_list_respects_limit(client):
    response = client.get("/api/invoices?client_id=1&limit=2")

    assert response.status_code == 200
    assert len(response.json()["invoices"]) <= 2


def test_invoice_details_endpoint(client):
    listing = client.get("/api/invoices?client_id=1")
    assert listing.status_code == 200

    invoices = listing.json()["invoices"]

    if not invoices:
        pytest.skip("No invoices available for client 1.")

    invoice_id = invoices[0]["id"]

    response = client.get(
        f"/api/invoices/{invoice_id}?client_id=1"
    )

    assert response.status_code == 200

    data = response.json()

    assert "invoice" in data
    assert "document" in data
    assert "line_items" in data
    assert "validation_issues" in data
    assert data["invoice"]["id"] == invoice_id


def test_invoice_not_found(client):
    response = client.get(
        "/api/invoices/999999999?client_id=1"
    )

    assert response.status_code == 404


def test_csv_export(client):
    response = client.get(
        "/api/invoices/export/csv?client_id=1"
    )

    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "gst_invoices.csv" in response.headers.get(
        "content-disposition", ""
    )

    content = response.content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(content)))

    assert len(rows) >= 1
    assert rows[0][0] == "Invoice ID"
    assert len(rows[0]) == 15


def test_excel_export(client):
    response = client.get(
        "/api/invoices/export/excel?client_id=1"
    )

    assert response.status_code == 200

    assert (
        "spreadsheetml.sheet"
        in response.headers["content-type"]
    )

    assert "gst_invoices.xlsx" in response.headers.get(
        "content-disposition", ""
    )

    workbook = load_workbook(
        io.BytesIO(response.content),
        read_only=False
    )

    worksheet = workbook.active

    assert worksheet.title == "GST Invoices"
    assert worksheet.max_column == 15
    assert worksheet["A1"].value == "Invoice ID"
    assert worksheet.freeze_panes == "A2"
    assert worksheet.auto_filter.ref is not None

    workbook.close()
