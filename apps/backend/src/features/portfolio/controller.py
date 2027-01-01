from backend.src.features.portfolio import schemas
from backend.src.features.portfolio.service import PortfolioService
from backend.src.shared.http.writes import Replays, json_body
from backend.src.shared.web import Flask, Response, g, jsonify

OPERATIONS = {
    "getBondDetail": ("GET", "/bonds/{bondId}/detail"),
    "getPayments": ("GET", "/bonds/{bondId}/payments"),
    "createPayment": ("POST", "/bonds/{bondId}/payments"),
    "getCashflowMatrix": ("GET", "/portfolio/cashflow"),
}


def add_portfolio(app: Flask, service: PortfolioService, replays: Replays) -> None:
    @app.get("/bonds/<bondId>/detail", endpoint="getBondDetail")
    def get_bond_detail(bondId: str) -> Response:
        return jsonify(schemas.detail_body(service.get_bond_detail(bondId)))

    @app.get("/bonds/<bondId>/payments", endpoint="getPayments")
    def get_payments(bondId: str) -> Response:
        return jsonify(schemas.payments_body(bondId, service.get_payments(bondId, **g.query)))

    @app.post("/bonds/<bondId>/payments", endpoint="createPayment")
    @replays.once
    def create_payment(bondId: str) -> Response:
        payment, planned = service.create_payment(bondId, json_body("createPayment"))
        answer = jsonify(schemas.payment_body(bondId, payment, planned))
        answer.status_code = 201
        answer.headers["ETag"] = f'"{payment.version}"'
        answer.headers["Location"] = f"/payments/{payment.row}"
        return answer

    @app.get("/portfolio/cashflow", endpoint="getCashflowMatrix")
    def get_cashflow_matrix() -> Response:
        return jsonify(schemas.matrix_body(service.get_cashflow_matrix(g.query.get("cy"))))
