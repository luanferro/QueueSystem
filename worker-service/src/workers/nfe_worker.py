import logging
from typing import Optional
from shared.config.broker_client import BrokerClient
from shared.config.redis_client import RedisClient
from workers.base_worker import BaseWorker

logger = logging.getLogger(__name__)


class NfeWorker(BaseWorker):
    """
    Worker para processar mensagens de Nota Fiscal Eletrônica (NFe).
    Estende BaseWorker reutilizando padrão de idempotência com Redis.
    
    Responsabilidades:
    - Validar dados de NFe (order_id, items, total)
    - Gerar/processar NFe
    - Integrar com SEFAZ
    - Registrar logs de auditoria
    """

    def __init__(self, broker_client: BrokerClient, redis_client: Optional[RedisClient] = None):
        super().__init__(broker_client, redis_client)
        self.worker_type = "nfe"
        self.expected_job_name = "EmitirNfe"

    def process_message(self, message: dict):
        """
        Implementa a lógica de processamento de Nota Fiscal Eletrônica (NFe).
        
        Validações:
        - jobName deve ser "nfe"
        - Campos requeridos: order_id, items, total
        
        Args:
            message: Contém os dados da nota fiscal
                {
                    "id": "nfe-001",
                    "jobName": "nfe",
                    "order_id": "order-123",
                    "items": [{"sku": "ITEM-01", "qty": 2}],
                    "total": 1000.00
                }
        """
        # Validar jobName
        job_name = message.get("jobName")
        if job_name != "EmitirNfe":
            raise ValueError("jobName inválido: esperado 'EmitirNfe', recebido '%s'" % job_name)
        
        metadata = message.get("metadata", {})

        # Validar campos obrigatórios para operação de NFe
        order_id = metadata.get("order_id")
        items = metadata.get("items")
        total = metadata.get("total")
        
        if not all([order_id, items, total]):
            raise ValueError("Campos obrigatórios ausentes: order_id, items ou total")
        
        # Validar itens
        if not isinstance(items, list) or len(items) == 0:
            raise ValueError("Items deve ser uma lista não vazia")
        
        # Validar total
        try:
            total_value = float(total)
            if total_value <= 0:
                raise ValueError("Total deve ser maior que zero")
        except (ValueError, TypeError):
            raise ValueError("Total inválido: deve ser um número positivo")
        
        logger.info("Processando NFe para pedido: %s, total: %f", order_id, total_value)
        
        # TODO: Implementar lógica real de NFe
        # - Gerar XML da NFe
        # - Validar schema
        # - Integrar com SEFAZ
        # - Armazenar status
        # - Enviar confirmação
        
        logger.debug("NFe processado com sucesso: id=%s, order_id=%s, items=%d", message.get("id"), order_id, len(items))
