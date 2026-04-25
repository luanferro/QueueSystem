import os
import sys
import logging
from concurrent.futures import ThreadPoolExecutor
from shared.config.sqs_client import SqsClient
from shared.config.redis_client import RedisClient
from db.session import init_db
from workers.email_worker import EmailWorker
from workers.nfe_worker import NfeWorker
from workers.stock_worker import StockWorker

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def initialize_service():
    """Inicializa o serviço de worker"""
    logger.info("Inicializando worker service...")
    
    # Inicializa banco de dados
    init_db()
    logger.info("Banco de dados inicializado")
    
    # Inicializa cliente SQS
    sqs_client = SqsClient.get_instance()
    logger.info("Client SQS conectado")
    
    # Inicializa cliente Redis
    redis_client = RedisClient.get_instance()
    logger.info("Client Redis conectado")
    
    return sqs_client, redis_client


def run_email_worker(queue_url: str, sqs_client: SqsClient, redis_client: RedisClient):
    """
    Executa o worker de email em um loop contínuo.
    
    Args:
        queue_url: URL da fila SQS para email
        sqs_client: Instância do cliente SQS
        redis_client: Instância do cliente Redis
    """
    try:
        worker = EmailWorker(sqs_client, redis_client)
        logger.info("Worker de email iniciado para fila: %s", queue_url)
        worker.run(queue_url, max_messages_per_poll=10, wait_time_seconds=20)
    except KeyboardInterrupt:
        logger.info("Worker de email interrompido pelo usuário")
    except Exception as e:
        logger.critical("Erro crítico no worker de email: %s", e, exc_info=True)


def run_nfe_worker(queue_url: str, sqs_client: SqsClient, redis_client: RedisClient):
    """
    Executa o worker de NFe em um loop contínuo.
    
    Args:
        queue_url: URL da fila SQS para NFe
        sqs_client: Instância do cliente SQS
        redis_client: Instância do cliente Redis
    """
    try:
        worker = NfeWorker(sqs_client, redis_client)
        logger.info("Worker de NFe iniciado para fila: %s", queue_url)
        worker.run(queue_url, max_messages_per_poll=10, wait_time_seconds=20)
    except KeyboardInterrupt:
        logger.info("Worker de NFe interrompido pelo usuário")
    except Exception as e:
        logger.critical("Erro crítico no worker de NFe: %s", e, exc_info=True)


def run_stock_worker(queue_url: str, sqs_client: SqsClient, redis_client: RedisClient):
    """
    Executa o worker de estoque em um loop contínuo.
    
    Args:
        queue_url: URL da fila SQS para estoque
        sqs_client: Instância do cliente SQS
        redis_client: Instância do cliente Redis
    """
    try:
        worker = StockWorker(sqs_client, redis_client)
        logger.info("Worker de estoque iniciado para fila: %s", queue_url)
        worker.run(queue_url, max_messages_per_poll=10, wait_time_seconds=20)
    except KeyboardInterrupt:
        logger.info("Worker de estoque interrompido pelo usuário")
    except Exception as e:
        logger.critical("Erro crítico no worker de estoque: %s", e, exc_info=True)


if __name__ == "__main__":
    # Obtém as variáveis de environment para construir a URL da fila
    BASE_URL = os.getenv("BASE_URL", "http://localhost:4566")
    ACCOUNT_ID = os.getenv("ACCOUNT_ID")
    PROFILE = os.getenv("PROFILE")
    QUEUE_NAME = os.getenv("QUEUE_NAME")
    
    # Valida as variáveis ANTES de montar a string (evita f-string com None)
    required_vars = {
        "ACCOUNT_ID": ACCOUNT_ID,
        "PROFILE": PROFILE,
        "QUEUE_NAME": QUEUE_NAME
    }
    
    missing_vars = [name for name, value in required_vars.items() if not value]
    if missing_vars:
        logger.error("Variáveis de environment não configuradas: %s", ", ".join(missing_vars))
        sys.exit(1)
    
    # Monta a URL após validar todos os componentes
    SQS_QUEUE_URL = f"{BASE_URL}/{ACCOUNT_ID}/{PROFILE}-{QUEUE_NAME}"
    logger.info("Fila construída: %s", SQS_QUEUE_URL)
    
    # Inicializa o serviço
    sqs_client, redis_client = initialize_service()
    
    # Executa os 3 workers em paralelo usando ThreadPoolExecutor
    logger.info("Iniciando 3 workers em paralelo (email, nfe, stock) na mesma fila: %s", SQS_QUEUE_URL)
    
    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="worker-") as executor:
        try:
            # Submete as tarefas dos workers (todos consomem da mesma fila)
            email_future = executor.submit(run_email_worker, SQS_QUEUE_URL, sqs_client, redis_client)
            nfe_future = executor.submit(run_nfe_worker, SQS_QUEUE_URL, sqs_client, redis_client)
            stock_future = executor.submit(run_stock_worker, SQS_QUEUE_URL, sqs_client, redis_client)
            
            # Aguarda qualquer uma das tarefas terminar (ou erro)
            for future in [email_future, nfe_future, stock_future]:
                future.result()  # Bloqueia até conclusão da tarefa
                
        except KeyboardInterrupt:
            logger.info("Encerrando todos os workers...")
        except Exception as e:
            logger.critical("Erro fatal ao executar workers: %s", e, exc_info=True)
        finally:
            logger.info("Worker service finalizado")
