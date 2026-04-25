import logging
from typing import Optional
from shared.config.broker_client import BrokerClient
from shared.config.redis_client import RedisClient
from workers.base_worker import BaseWorker

logger = logging.getLogger(__name__)


class StockWorker(BaseWorker):
    """
    Worker para processar mensagens de gerenciamento de estoque.
    Estende BaseWorker reutilizando padrão de idempotência com Redis.
    
    Responsabilidades:
    - Validar dados de movimento de estoque (product_id, action, quantity)
    - Atualizar estoque
    - Validar disponibilidade
    - Processar devoluções
    - Registrar logs de auditoria
    """

    def __init__(self, broker_client: BrokerClient, redis_client: Optional[RedisClient] = None):
        super().__init__(broker_client, redis_client)
        self.worker_type = "stock"
        self.expected_job_name = "AtualizarEstoque"

    def process_message(self, message: dict):
        """
        Implementa a lógica de processamento de movimentação de estoque.
        
        Validações:
        - jobName deve ser "stock"
        - Campos requeridos: product_id, action (decrease/increase), quantity
        
        Args:
            message: Contém os dados da movimentação de estoque
                {
                    "id": "stock-001",
                    "jobName": "stock",
                    "product_id": "prod-123",
                    "action": "decrease" | "increase",
                    "quantity": 5,
                    "order_id": "order-456"
                }
        """
        # Validar jobName
        job_name = message.get("jobName")
        if job_name != "AtualizarEstoque":
            raise ValueError("jobName inválido: esperado 'AtualizarEstoque', recebido '%s'" % job_name)
        
        metadata = message.get("metadata", {})

        # Validar campos obrigatórios para operação de estoque
        product_id = metadata.get("product_id")
        action = metadata.get("action")
        quantity = metadata.get("quantity")
        
        if not all([product_id, action, quantity]):
            raise ValueError("Campos obrigatórios ausentes: product_id, action ou quantity")
        
        # Validar ação
        if action not in ["decrease", "increase"]:
            raise ValueError("Action inválida: esperado 'decrease' ou 'increase', recebido '%s'" % action)
        
        # Validar quantidade
        try:
            qty = int(quantity)
            if qty <= 0:
                raise ValueError("Quantidade deve ser maior que zero")
        except (ValueError, TypeError):
            raise ValueError("Quantidade inválida: deve ser um inteiro positivo")
        
        logger.info("Processando movimento de estoque: product_id=%s, action=%s, quantity=%d", product_id, action, qty)
        
        # TODO: Implementar lógica real de atualização de estoque
        # - Consultar estoque atual do produto
        # - Validar se há quantidade suficiente (para decrease)
        # - Atualizar no banco de dados
        # - Registrar no histórico
        
        logger.debug("Estoque processado com sucesso: id=%s, product_id=%s, action=%s", message.get("id"), product_id, action)
