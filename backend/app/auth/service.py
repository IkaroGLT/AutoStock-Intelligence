"""Serviços de autenticação e gerenciamento de usuários."""

from app.auth.repository import (
    get_user_by_email,
    update_user_profile as repository_update_user_profile,
    update_user_status,
)
from app.auth.security import (
    create_access_token,
    verify_password,
)


class SelfDeactivationError(Exception):
    """Indica uma tentativa de desativar a própria conta."""


def authenticate_user(email: str, password: str):
    """Valida as credenciais e retorna os dados do usuário autenticado."""

    if not email or not password:
        return None

    usuario = get_user_by_email(email)

    if usuario is None:
        return None

    if not usuario["ativo"]:
        return None

    if not verify_password(password, usuario["senha_hash"]):
        return None

    token = create_access_token(usuario["id"])

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": usuario["id"],
            "nome": usuario["nome"],
            "email": usuario["email"],
            "papel": usuario["papel"],
        },
    }


def update_user_profile(user_id: int, nome: str, email: str):
    """Atualiza os dados de identificação de um usuário."""

    return repository_update_user_profile(
        user_id=user_id,
        nome=nome,
        email=email,
    )


def update_user_status_for_actor(
    user_id: int,
    ativo: bool,
    actor_user_id: int,
):
    """Altera o status de um usuário, impedindo autodesativação."""

    if not ativo and user_id == actor_user_id:
        raise SelfDeactivationError(
            "Não é permitido desativar a própria conta."
        )

    return update_user_status(
        user_id=user_id,
        ativo=ativo,
    )