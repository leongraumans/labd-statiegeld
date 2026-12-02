from fastapi.testclient import TestClient

COCA_COLA_CAN = "5449000000996"
COCA_COLA_BOTTLE = "5449000000439"


def scan(client: TestClient, barcode: str) -> dict:
    response = client.post("/api/scan", json={"barcode": barcode})
    assert response.status_code == 200, response.text
    return response.json()


def test_scan_requires_valid_api_key(client: TestClient) -> None:
    response = client.post(
        "/api/scan", json={"barcode": COCA_COLA_CAN}, headers={"X-Api-Key": "wrong"}
    )
    assert response.status_code == 401


def test_scan_rejects_malformed_barcode(client: TestClient) -> None:
    response = client.post("/api/scan", json={"barcode": "../../etc/passwd"})
    assert response.status_code == 422


def test_scan_known_product(client: TestClient) -> None:
    assert scan(client, COCA_COLA_CAN) == {
        "status": "ok",
        "product": "Coca-Cola 33cl can",
        "type": "can",
        "deposit": 0.15,
    }


def test_unknown_barcode_is_stored_as_unknown(client: TestClient) -> None:
    assert scan(client, "12345678")["type"] == "unknown"
    page = client.get("/products").text
    assert "1 product met" in page


def test_session_totals_and_history(client: TestClient) -> None:
    for barcode in (COCA_COLA_CAN, COCA_COLA_CAN, COCA_COLA_BOTTLE):
        scan(client, barcode)
    assert "€0,55" in client.get("/session").text

    client.post("/session/close")

    assert "€0,00" in client.get("/session").text
    history = client.get("/history").text
    assert "€0,55" in history


def test_add_product_via_form(client: TestClient) -> None:
    client.post("/products", data={"barcode": "87654321", "name": "Spa Blauw", "type": "bottle"})
    assert scan(client, "87654321")["deposit"] == 0.25
