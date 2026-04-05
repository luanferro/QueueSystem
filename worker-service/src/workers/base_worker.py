import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Optional
from shared.config.broker_client import BrokerClient
from shared.config.redis_client import RedisClient
from db.session import get_session
from db.models import ProcessedMessage

logger = logging.getLogger(__name__)


class BaseWorker(ABC):
    """
    Classe base abstrata para todos os workers.
    
    Implementa:
    - Idempotência (Redis cache + PostgreSQL fallback)
    - Gerenciamento de mensagens SQS
    - Loop de polling contínuo
    
    Subclasses devem implementar:
    - process_message(message: dict)
    """

    def __init__(self, broker_client: BrokerClient, redis_client: Optional[RedisClient] = None):
        """
        Inicializa o worker.
        
        Args:
            broker_client: Cliente SQS (implementa BrokerClient)
            redis_client: Cliente Redis (opcional, usa singleton se não fornecido)
        """
        self.broker = broker_client
        self.redis = redis_client or RedisClient.get_instance()
        # Subclasses devem definir este valor para filtrar por jobName
        self.expected_job_name: Optional[str] = None

    @abstractmethod
    def process_message(self, message: dict):
        """
        Processa a mensagem específica do tipo de worker.
        
        Deve ser implementado pelas subclasses com lógica específica.
        Deve lançar ValueError ou Exception se houver erro de validação.
        
        Args:
            message: Conteúdo da mensagem a processar
        """
        pass

    def validate_idempotency(self, message_id: str) -> bool:
        """
        Verifica se a mensagem já foi processada usando Redis (cache rápido).
        
        Args:
            message_id: ID único da mensagem
            
        Returns:
            True se a mensagem já foi processada, False caso contrário
        """
        try:
            return self.redis.is_message_processed(message_id, self.worker_type)
        except Exception as e:
            logger.error("Erro ao validar idempotência em Redis para %s: %s", message_id, e)
            # Se Redis falhar, tenta PostgreSQL como fallback
            try:
                with get_session() as session:
                    processed = session.query(ProcessedMessage).filter(
                        ProcessedMessage.message_id == message_id
                    ).first()
                    return processed is not None
            except Exception as e2:
                logger.error("Erro ao validar idempotência em PostgreSQL: %s", e2)
                return False

    def delete_message(self, queue_url: str, receipt_handle: str):
        """
        Deleta a mensagem da fila após processamento bem-sucedido.
        
        Args:
            queue_url: URL da fila SQS
            receipt_handle: Handle de recibo da mensagem
        """
        try:
            self.broker.delete_message(queue_url, receipt_handle)
            logger.debug("Mensagem deletada da fila com sucesso")
        except Exception as e:
            logger.error("Erro ao deletar mensagem da fila: %s", e)
            raise

    def reject_message(self, queue_url: str, receipt_handle: str):
        """
        Retorna a mensagem para a fila tornando-a visível imediatamente.
        Usada quando a mensagem não pertence a este worker (jobName incorreto).
        
        Args:
            queue_url: URL da fila SQS
            receipt_handle: Handle de recibo da mensagem
        """
        try:
            # VisibilityTimeout=0 torna a mensagem visível imediatamente
            self.broker.change_message_visibility(queue_url, receipt_handle, visibility_timeout=0)
            logger.debug("Mensagem rejeitada e retornada à fila com sucesso")
        except Exception as e:
            logger.error("Erro ao retornar mensagem à fila: %s", e)
            raise

    def register_idempotency(
        self, 
        message_id: str, 
        success: bool = True, 
        error_message: Optional[str] = None,
        ttl: int = 86400
    ):
        """
        Registra o processamento da mensagem em Redis (cache) e PostgreSQL (auditoria).
        
        Args:
            message_id: ID único da mensagem
            success: Se o processamento foi bem-sucedido
            error_message: Mensagem de erro (se houver)
            ttl: Tempo de vida no Redis (padrão: 24h)
        """
        # 1. Registrar em Redis (cache de idempotência - rápido)
        try:
            if success:
                self.redis.set_processed_message(
                    message_id, 
                    self.worker_type,
                    ttl=ttl
                )
                logger.debug("Idempotência registrada em Redis para %s", message_id)
        except Exception as e:
            logger.error("Erro ao registrar em Redis: %s", e)
        
        # 2. Registrar em PostgreSQL (auditoria/histórico - persistente)
        try:
            with get_session() as session:
                processed_message = ProcessedMessage(
                    message_id=message_id,
                    worker_type=self.worker_type,
                    success=success,
                    error_message=error_message
                )
                
                session.add(processed_message)
                session.commit()
                logger.info("Auditoria registrada em PostgreSQL para %s", message_id)
        except Exception as e:
            logger.error("Erro ao registrar em PostgreSQL: %s", e)

    def handle_message(self, message: dict, queue_url: str, receipt_handle: str) -> bool:
        """
        Executa o fluxo completo de processamento de uma mensagem.
        
        Fluxo:
        1. Valida presença de ID
        2. Valida que o jobName corresponde ao worker (se expected_job_name está definido)
        3. Verifica idempotência em Redis
        4. Se já processada → deleta da fila e retorna True
        5. Se não processada:
           a. Processa a mensagem (chama process_message)
           b. Registra em Redis + PostgreSQL
           c. Deleta da fila
           d. Retorna True
        6. Se erro ocorrer → registra em PostgreSQL, não deleta (volta à fila)
        
        Args:
            message: Conteúdo da mensagem
            queue_url: URL da fila SQS
            receipt_handle: Handle de recibo da mensagem
            
        Returns:
            True se a mensagem foi processada/ignorada com sucesso
            False se ocorreu erro (mensagem será retornada à fila)
        """
        message_id = message.get("id")

        # Validar presença de ID
        if not message_id:
            logger.warning("Mensagem sem ID recebida, ignorando")
            self.delete_message(queue_url, receipt_handle)
            return True

        # Validar jobName se expected_job_name está definido
        if self.expected_job_name:
            job_name = message.get("jobName")
            if job_name != self.expected_job_name:
                logger.debug(
                    "Mensagem %s rejeitada: jobName='%s' não corresponde ao esperado '%s'",
                    message_id, job_name, self.expected_job_name
                )
                # Retorna a mensagem para a fila para outro worker processar
                self.reject_message(queue_url, receipt_handle)
                return True

        # Verifica se já foi processada (Redis - rápido)
        if self.validate_idempotency(message_id):
            logger.info("Mensagem %s já processada. Ignorando e deletando da fila.", message_id)
            self.delete_message(queue_url, receipt_handle)
            return True

        try:
            # Processa a mensagem (implementido pelas subclasses)
            self.process_message(message)
            
            # Registra como processada com sucesso (Redis + PostgreSQL)
            self.register_idempotency(message_id, success=True)
            
            # Deleta da fila
            self.delete_message(queue_url, receipt_handle)
            
            logger.info("Mensagem %s processada com sucesso", message_id)
            return True
            
        except Exception as e:
            logger.error("Erro ao processar mensagem %s: %s", message_id, e, exc_info=True)
            # Registra o erro no PostgreSQL sem deletar da fila (SQS vai recolocar após timeout)
            self.register_idempotency(message_id, success=False, error_message=str(e))
            return False

    def run(self, queue_url: str, max_messages_per_poll: int = 10, wait_time_seconds: int = 20):
        """
        Loop principal do worker.
        
        Polling contínuo da fila SQS:
        - Recebe até max_messages_per_poll mensagens a cada wait_time_seconds segundos
        - Processa cada uma com handle_message()
        - Continua indefinidamente até KeyboardInterrupt ou erro fatal
        
        Args:
            queue_url: URL da fila SQS
            max_messages_per_poll: Máximo de mensagens por poll (padrão: 10)
            wait_time_seconds: Tempo de espera por mensagens (padrão: 20s)
        """
        worker_name = self.__class__.__name__
        logger.info("Iniciando %s - URL da fila: %s", worker_name, queue_url)
        logger.info("Configuração: max_messages=%d, wait_time=%ds", max_messages_per_poll, wait_time_seconds)
        
        try:
            while True:
                try:
                    # Recebe mensagens da fila
                    response = self.broker.receive_message(
                        queue_url=queue_url,
                        max_number_of_messages=max_messages_per_poll,
                        wait_time_seconds=wait_time_seconds
                    )

                    messages = response.get("Messages", [])
                    
                    if not messages:
                        logger.debug("Nenhuma mensagem recebida neste poll")
                        continue

                    logger.info("Recebidas %d mensagens da fila", len(messages))

                    for message in messages:
                        try:
                            # Extrai o corpo da mensagem
                            body = message.get("Body")
                            if isinstance(body, str):
                                body = json.loads(body)
                            
                            receipt_handle = message.get("ReceiptHandle")
                            message_id = body.get("id", message.get("MessageId"))
                            
                            logger.debug("Processando mensagem: %s", message_id)
                            
                            # Executa o fluxo de processamento
                            self.handle_message(body, queue_url, receipt_handle)
                            
                        except json.JSONDecodeError as e:
                            logger.error("Erro ao decodificar mensagem JSON: %s", e)
                            # Deleta mensagens com JSON inválido (não são recuperáveis)
                            try:
                                self.delete_message(queue_url, message.get("ReceiptHandle"))
                            except Exception as delete_error:
                                logger.error("Erro ao deletar mensagem com JSON inválido: %s", delete_error)
                        except Exception as e:
                            logger.error("Erro inesperado ao processar mensagem: %s", e, exc_info=True)

                except Exception as e:
                    logger.error("Erro ao receber mensagens: %s", e, exc_info=True)
                    # Aguarda antes de tentar novamente (backoff simples)
                    time.sleep(5)
                    
        except KeyboardInterrupt:
            logger.info("%s interrompido pelo usuário", worker_name)
        except Exception as e:
            logger.error("Erro fatal em %s: %s", worker_name, e, exc_info=True)
            raise
