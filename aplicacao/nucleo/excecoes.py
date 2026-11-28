"""Exceções de domínio mapeadas para códigos HTTP adequados."""


class ErroDominio(Exception):
    """Exceção base para erros de validação e regras de negócio."""

    def __init__(self, mensagem: str, codigo_status: int = 400) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.codigo_status = codigo_status


class ErroValidacao(ErroDominio):
    """Erro de validação de dados de entrada ou transição de estado."""

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem, codigo_status=400)


class ErroNaoAutorizado(ErroDominio):
    """Erro de autenticação ausente, expirada ou inválida."""

    def __init__(
        self, mensagem: str = "Credenciais inválidas ou ausentes."
    ) -> None:
        super().__init__(mensagem, codigo_status=401)


class ErroProibido(ErroDominio):
    """Erro de autorização para perfil ou recurso sem permissão."""

    def __init__(
        self, mensagem: str = "Você não tem permissão para realizar esta ação."
    ) -> None:
        super().__init__(mensagem, codigo_status=403)


class ErroNaoEncontrado(ErroDominio):
    """Erro quando o recurso solicitado não existe."""

    def __init__(self, mensagem: str = "Recurso não encontrado.") -> None:
        super().__init__(mensagem, codigo_status=404)


class ErroConflito(ErroDominio):
    """Erro de conflito de unicidade ou indisponibilidade de horário."""

    def __init__(
        self, mensagem: str = "Conflito ao processar a operação."
    ) -> None:
        super().__init__(mensagem, codigo_status=409)
