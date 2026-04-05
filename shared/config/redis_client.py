import redis
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class RedisClient:
    """Client singleton para Redis - cache de idempotência e cache geral"""
    
    _instance: Optional['RedisClient'] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_initialized"):
            return
        
        try:
            self.connect()
        except Exception as e:
            logger.exception("Erro ao criar client Redis")
            raise

        self._initialized = True

    @classmethod
    def get_instance(cls) -> 'RedisClient':
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def connect(self):
        """Conecta ao Redis"""
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", 6379))
        redis_db = int(os.getenv("REDIS_DB", 0))
        redis_password = os.getenv("REDIS_PASSWORD", None)
        
        self._client = redis.Redis(
            host=redis_host,
            port=redis_port,
            db=redis_db,
            password=redis_password,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_keepalive=True,
            health_check_interval=30
        )
        
        # Testar conexão
        self._client.ping()
        logger.info("✓ Redis conectado em %s:%s", redis_host, redis_port)

    def get_client(self) -> redis.Redis:
        """Retorna o cliente Redis"""
        return self._client

    # ========== IDEMPOTÊNCIA ==========

    def set_processed_message(
        self, 
        message_id: str, 
        worker_type: str,
        ttl: int = 86400  # 24 horas por padrão
    ) -> bool:
        """
        Registra uma mensagem como processada.
        
        Args:
            message_id: ID único da mensagem
            worker_type: Tipo do worker (email, nfe, stock)
            ttl: Tempo de vida em segundos (default: 24h)
            
        Returns:
            True se registrado, False se já existia
        """
        try:
            key = "processed:%s:%s" % (worker_type, message_id)
            # NX: only set if not exists
            result = self._client.set(key, "1", ex=ttl, nx=True)
            return bool(result)
        except Exception as e:
            logger.error("Erro ao registrar mensagem processada em Redis: %s", e)
            return False

    def is_message_processed(self, message_id: str, worker_type: str) -> bool:
        """
        Verifica se a mensagem já foi processada.
        
        Args:
            message_id: ID único da mensagem
            worker_type: Tipo do worker (email, nfe, stock)
            
        Returns:
            True se já foi processada, False caso contrário
        """
        try:
            key = "processed:%s:%s" % (worker_type, message_id)
            return self._client.exists(key) > 0
        except Exception as e:
            logger.error("Erro ao verificar idempotência em Redis: %s", e)
            return False

    def delete_processed_message(self, message_id: str, worker_type: str) -> bool:
        """
        Deleta um registro de mensagem processada (uso raro).
        
        Args:
            message_id: ID único da mensagem
            worker_type: Tipo do worker
            
        Returns:
            True se deletado, False caso contrário
        """
        try:
            key = "processed:%s:%s" % (worker_type, message_id)
            return self._client.delete(key) > 0
        except Exception as e:
            logger.error("Erro ao deletar mensagem em Redis: %s", e)
            return False

    # ========== CACHE GERAL ==========

    def set(self, key: str, value: str, ttl: int = 3600) -> bool:
        """
        Define um valor em cache com TTL.
        
        Args:
            key: Chave do cache
            value: Valor a armazenar
            ttl: Tempo de vida em segundos
        """
        try:
            return self._client.setex(key, ttl, value)
        except Exception as e:
            logger.error("Erro ao definir cache: %s", e)
            return False

    def get(self, key: str) -> Optional[str]:
        """Obtém valor do cache"""
        try:
            return self._client.get(key)
        except Exception as e:
            logger.error("Erro ao obter cache: %s", e)
            return None

    def delete(self, key: str) -> bool:
        """Deleta chave do cache"""
        try:
            return self._client.delete(key) > 0
        except Exception as e:
            logger.error("Erro ao deletar cache: %s", e)
            return False

    def increment(self, key: str, amount: int = 1) -> int:
        """Incrementa valor contador"""
        try:
            return self._client.incrby(key, amount)
        except Exception as e:
            logger.error("Erro ao incrementar contador: %s", e)
            return 0

    # ========== MÉTRICAS ==========

    def get_stats(self) -> dict:
        """Obtém estatísticas do Redis"""
        try:
            info = self._client.info()
            return {
                "connected_clients": info.get("connected_clients", 0),
                "used_memory_human": info.get("used_memory_human", "0B"),
                "total_commands_processed": info.get("total_commands_processed", 0),
            }
        except Exception as e:
            logger.error("Erro ao obter stats do Redis: %s", e)
            return {}
