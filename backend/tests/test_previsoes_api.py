"""Testes de integração HTTP para as rotas de previsão."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.auth.dependencies import get_current_user
from app.auth.repository import create_user
from app.auth.security import create_access_token
from app.db.init_db import initialize
from app.previsoes import router as previsoes_router
from app.previsoes import service as previsoes_service
from ml.inference.service import ForecastError, ModelNotAvailableError


@pytest.fixture
def ambiente_previsoes(tmp_path, monkeypatch):
    db_path = tmp_path / "previsoes_api_test.db"

    monkeypatch.setenv("AUTOSTOCK_DB_PATH", str(db_path))
    monkeypatch.setenv(
        "AUTOSTOCK_JWT_SECRET",
        "chave-temporaria-de-teste-com-mais-de-32-bytes",
    )

    initialize(db_path)

    admin = create_user(
        nome="Administrador Teste",
        email="admin-previsoes@teste.local",
        password="SenhaAdmin123!",
        papel="ADMIN",
    )

    operador = create_user(
        nome="Operador Teste",
        email="operador-previsoes@teste.local",
        password="SenhaOperador123!",
        papel="OPERADOR",
    )

    app = FastAPI()
    app.include_router(previsoes_router.router)

    return {
        "client": TestClient(app),
        "app": app,
        "admin": admin,
        "operador": operador,
    }


def headers(usuario):
    token = create_access_token(usuario["id"])

    return {
        "Authorization": f"Bearer {token}"
    }


def test_listar_previsoes_exige_autenticacao(
    ambiente_previsoes,
):
    response = ambiente_previsoes["client"].get(
        "/previsoes"
    )

    assert response.status_code == 401


def test_listar_previsoes_rejeita_usuario_sem_permissao(
    ambiente_previsoes,
):
    ambiente_previsoes["app"].dependency_overrides[
        get_current_user
    ] = lambda: {
        "id": 99,
        "papel": "VISITANTE",
    }

    response = ambiente_previsoes["client"].get(
        "/previsoes"
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Permissão insuficiente."


@pytest.mark.parametrize(
    "papel",
    ["admin", "operador"],
)
def test_usuario_autorizado_pode_listar_previsoes(
    ambiente_previsoes,
    monkeypatch,
    papel,
):
    usuario = ambiente_previsoes[papel]

    esperado = {
        "total_produtos": 0,
        "horizonte_dias": 7,
        "dados_sinteticos": True,
        "avisos": [],
        "resultados": [],
    }

    monkeypatch.setattr(
        previsoes_router,
        "listar_previsoes",
        lambda dias: {
            **esperado,
            "horizonte_dias": dias,
        },
    )

    response = ambiente_previsoes["client"].get(
        "/previsoes?dias=14",
        headers=headers(usuario),
    )

    assert response.status_code == 200
    assert response.json()["horizonte_dias"] == 14


@pytest.mark.parametrize(
    "dias",
    [0, 15, -1],
)
def test_listar_previsoes_rejeita_horizonte_invalido(
    ambiente_previsoes,
    dias,
):
    response = ambiente_previsoes["client"].get(
        f"/previsoes?dias={dias}",
        headers=headers(ambiente_previsoes["admin"]),
    )

    assert response.status_code == 422


def test_listar_previsoes_converte_dataset_indisponivel_em_503(
    ambiente_previsoes,
    monkeypatch,
):
    def falhar(*_args, **_kwargs):
        raise previsoes_service.DatasetNotAvailableError(
            "Dataset indisponível"
        )

    monkeypatch.setattr(
        previsoes_router,
        "listar_previsoes",
        falhar,
    )

    response = ambiente_previsoes["client"].get(
        "/previsoes",
        headers=headers(ambiente_previsoes["admin"]),
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Dataset indisponível"


def test_listar_previsoes_converte_modelo_indisponivel_em_503(
    ambiente_previsoes,
    monkeypatch,
):
    def falhar(*_args, **_kwargs):
        raise ModelNotAvailableError("Modelo indisponível")

    monkeypatch.setattr(
        previsoes_router,
        "listar_previsoes",
        falhar,
    )

    response = ambiente_previsoes["client"].get(
        "/previsoes",
        headers=headers(ambiente_previsoes["admin"]),
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Modelo indisponível"


def test_listar_previsoes_converte_erro_de_inferencia_em_422(
    ambiente_previsoes,
    monkeypatch,
):
    def falhar(*_args, **_kwargs):
        raise ForecastError(
            "Falha de previsão",
            causa="ValueError",
        )

    monkeypatch.setattr(
        previsoes_router,
        "listar_previsoes",
        falhar,
    )

    response = ambiente_previsoes["client"].get(
        "/previsoes",
        headers=headers(ambiente_previsoes["admin"]),
    )

    assert response.status_code == 422
    assert response.json()["detail"]["mensagem"] == (
        "Falha de previsão"
    )


def test_consultar_previsao_individual_retorna_resultado(
    ambiente_previsoes,
    monkeypatch,
):
    esperado = {
        "produto": {
            "id": 1,
            "sku": "PROD-001",
        },
        "dados_sinteticos": True,
    }

    monkeypatch.setattr(
        previsoes_router,
        "obter_previsao",
        lambda produto_id, dias: esperado,
    )

    response = ambiente_previsoes["client"].get(
        "/previsoes/1?dias=7",
        headers=headers(ambiente_previsoes["operador"]),
    )

    assert response.status_code == 200
    assert response.json() == esperado


def test_consultar_previsao_produto_inexistente_retorna_404(
    ambiente_previsoes,
    monkeypatch,
):
    def falhar(*_args, **_kwargs):
        raise previsoes_service.ProdutoNaoEncontradoError(
            "Produto não encontrado ou inativo."
        )

    monkeypatch.setattr(
        previsoes_router,
        "obter_previsao",
        falhar,
    )

    response = ambiente_previsoes["client"].get(
        "/previsoes/999",
        headers=headers(ambiente_previsoes["admin"]),
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Produto não encontrado ou inativo."
    )


def test_consultar_previsao_rejeita_id_nao_positivo(
    ambiente_previsoes,
):
    response = ambiente_previsoes["client"].get(
        "/previsoes/0",
        headers=headers(ambiente_previsoes["admin"]),
    )

    assert response.status_code == 422


def test_consultar_previsao_rejeita_horizonte_invalido(
    ambiente_previsoes,
):
    response = ambiente_previsoes["client"].get(
        "/previsoes/1?dias=15",
        headers=headers(ambiente_previsoes["admin"]),
    )

    assert response.status_code == 422
