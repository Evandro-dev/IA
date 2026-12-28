class Fault(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message
        super().__init__(code)


def missing():
    return Fault(404, "not_found", "Recurso não encontrado.")


def unavailable():
    return Fault(503, "unavailable", "Serviço indisponível. Verifique a configuração do servidor.")
