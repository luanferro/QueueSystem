"""
Manager para executar múltiplos workers em paralelo.
Cada worker roda em uma thread/processo separado.
"""

import os
import sys
import logging
import threading
import time
from pathlib import Path

# Adiciona o diretório raiz ao path
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.config.sqs_client import SqsClient
from shared.config.redis_client import RedisClient
from src.db.session import init_db
from src.workers.email_worker import EmailWorker
from src.workers.nfe_worker import NfeWorker
from src.workers.stock_worker import StockWorker

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(threadName)-12s] - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class WorkerManager:
    """Gerenciador para executar múltiplos workers em paralelo"""

    def __init__(self):
        self.sqs_client = None
        self.redis_client = None
        self.workers = {}
        self.threads = {}
        self.running = False

    def initialize(self):
        """Inicializa o serviço"""
        logger.info("=== Inicializando WorkerManager ===")
        
        # Inicializa banco de dados
        try:
            init_db()
            logger.info("✓ Banco de dados inicializado")
        except Exception as e:
            logger.error(f"✗ Erro ao inicializar banco de dados: {e}")
            raise

        # Inicializa cliente SQS
        try:
            self.sqs_client = SqsClient.get_instance()
            logger.info("✓ Client SQS conectado")
        except Exception as e:
            logger.error(f"✗ Erro ao conectar SQS: {e}")
            raise

        # Inicializa cliente Redis
        try:
            self.redis_client = RedisClient.get_instance()
            logger.info("✓ Client Redis conectado")
        except Exception as e:
            logger.error(f"✗ Erro ao conectar Redis: {e}")
            raise

    def register_worker(self, worker_name: str, worker_class, queue_url: str):
        """
        Registra um novo worker.
        
        Args:
            worker_name: Nome único do worker
            worker_class: Classe do worker (EmailWorker, NfeWorker, etc.)
            queue_url: URL da fila SQS
        """
        try:
            worker = worker_class(self.sqs_client, self.redis_client)
            self.workers[worker_name] = {
                "instance": worker,
                "queue_url": queue_url,
                "class": worker_class.__name__
            }
            logger.info(f"✓ Worker registrado: {worker_name} ({worker_class.__name__})")
        except Exception as e:
            logger.error(f"✗ Erro ao registrar worker {worker_name}: {e}")

    def run_worker(self, worker_name: str):
        """
        Executa um worker em um loop contínuo (em uma thread).
        
        Args:
            worker_name: Nome do worker registrado
        """
        if worker_name not in self.workers:
            logger.error(f"✗ Worker '{worker_name}' não registrado")
            return

        config = self.workers[worker_name]
        worker = config["instance"]
        queue_url = config["queue_url"]

        logger.info(f"Iniciando {worker_name} para fila: {queue_url}")

        try:
            while self.running:
                try:
                    worker.run(queue_url, max_messages=10, wait_time=20)
                except Exception as e:
                    logger.error(f"Erro no {worker_name}: {e}", exc_info=True)
                    time.sleep(5)  # Aguarda antes de tentar novamente
        except KeyboardInterrupt:
            logger.info(f"{worker_name} interrompido")
        except Exception as e:
            logger.critical(f"Erro crítico no {worker_name}: {e}", exc_info=True)

    def start_all_workers(self):
        """Inicia todos os workers registrados em threads separadas"""
        if not self.workers:
            logger.warning("Nenhum worker registrado")
            return

        self.running = True
        logger.info(f"=== Iniciando {len(self.workers)} workers ===\n")

        for worker_name in self.workers.keys():
            thread = threading.Thread(
                target=self.run_worker,
                args=(worker_name,),
                name=worker_name,
                daemon=True
            )
            thread.start()
            self.threads[worker_name] = thread

        # Aguarda threads com KeyboardInterrupt
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("\n=== Parando todos os workers ===")
            self.stop_all_workers()

    def stop_all_workers(self):
        """Para todos os workers"""
        self.running = False
        for worker_name, thread in self.threads.items():
            thread.join(timeout=5)
            logger.info(f"✓ {worker_name} parado")

    def print_status(self):
        """Imprime status dos workers"""
        print("\n" + "=" * 60)
        print("Workers Registrados:")
        print("=" * 60)
        for name, config in self.workers.items():
            status = "🟢 Rodando" if self.threads.get(name, {}).isAlive() else "🔴 Parado"
            print(f"  • {name:20} | {config['class']:15} | {status}")
            print(f"    Queue: {config['queue_url']}")
        print("=" * 60 + "\n")


def main():
    """Função principal"""
    manager = WorkerManager()

    # Inicializar
    try:
        manager.initialize()
    except Exception as e:
        logger.critical(f"Falha ao inicializar: {e}")
        sys.exit(1)

    # Registrar workers
    queue_base = "http://localstack:4566/000000000000"

    # EmailWorker
    email_queue = os.getenv("EMAIL_QUEUE_URL", f"{queue_base}/email-queue")
    manager.register_worker("email-worker", EmailWorker, email_queue)

    # NfeWorker
    nfe_queue = os.getenv("NFE_QUEUE_URL", f"{queue_base}/nfe-queue")
    manager.register_worker("nfe-worker", NfeWorker, nfe_queue)

    # StockWorker
    stock_queue = os.getenv("STOCK_QUEUE_URL", f"{queue_base}/stock-queue")
    manager.register_worker("stock-worker", StockWorker, stock_queue)

    # Imprimir status
    manager.print_status()

    # Iniciar todos
    manager.start_all_workers()


if __name__ == "__main__":
    main()
