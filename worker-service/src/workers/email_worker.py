import logging
from typing import Optional
from shared.config.broker_client import BrokerClient
from shared.config.redis_client import RedisClient
from workers.base_worker import BaseWorker

logger = logging.getLogger(__name__)


class EmailWorker(BaseWorker):
    """
    Worker para processar mensagens de envio de email.
    Estende BaseWorker reutilizando padrão de idempotência com Redis.
    
    Responsabilidades:
    - Validar dados de email (to, subject, body)
    - Processar envio de email
    - Registrar logs de auditoria
    """

    def __init__(self, broker_client: BrokerClient, redis_client: Optional[RedisClient] = None):
        super().__init__(broker_client, redis_client)
        self.worker_type = "email"
        self.expected_job_name = "enviarEmail"

    def process_message(self, message: dict):
        """
        Implementa a lógica de processamento de email.
        
        Validações:
        - jobName deve ser "enviarEmail"
        - Campos requeridos: to, subject, body
        
        Args:
            message: Contém os dados do email
                {
                    "id": "email-001",
                    "jobName": "enviarEmail",
                    "to": "user@example.com",
                    "subject": "Bem-vindo",
                    "body": "Conteúdo do email..."
                }
        """
        # Validar jobName
        job_name = message.get("jobName")
        if job_name != "enviarEmail":
            raise ValueError("jobName inválido: esperado 'enviarEmail', recebido '%s'" % job_name)
        
        metadata = message.get("metadata", {})

        # Validar campos obrigatórios
        to = metadata.get("to")
        subject = metadata.get("subject")
        body = metadata.get("body")

        if not all([to, subject, body]):
            raise ValueError("Campos obrigatórios ausentes: to, subject ou body")
        
        logger.info("Processando email para: %s", to)
        
        # TODO: Implementar lógica real de envio de email
        # - Integrar com serviço de email (SendGrid, AWS SES, etc.)
        # - Validar templates
        # - Enviar email
        
        logger.debug("Email processado com sucesso: id=%s, to=%s", message.get("id"), to)
