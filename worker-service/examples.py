"""
Exemplos de uso dos workers e testes de fluxo
"""

import json
from src.workers.email_worker import EmailWorker
from src.workers.nfe_worker import NfeWorker
from src.workers.stock_worker import StockWorker
from shared.config.sqs_client import SqsClient
from shared.config.redis_client import RedisClient


# ============================================================================
# EXEMPLO 1: Testar EmailWorker isoladamente
# ============================================================================

def test_email_worker():
    """Testa o worker de email"""
    sqs = SqsClient.get_instance()
    redis = RedisClient.get_instance()
    worker = EmailWorker(sqs, redis)
    
    # Simular uma mensagem
    message = {
        "id": "email-001",
        "to": "user@example.com",
        "subject": "Bem-vindo!",
        "body": "Sua conta foi criada com sucesso"
    }
    
    queue_url = "http://localstack:4566/000000000000/email-queue"
    receipt_handle = "dummy-handle"
    
    result = worker.handle_message(message, queue_url, receipt_handle)
    print(f"Email processado: {result}")


# ============================================================================
# EXEMPLO 2: Testar NfeWorker isoladamente
# ============================================================================

def test_nfe_worker():
    """Testa o worker de NFe"""
    sqs = SqsClient.get_instance()
    redis = RedisClient.get_instance()
    worker = NfeWorker(sqs, redis)
    
    # Simular uma mensagem de NFe
    message = {
        "id": "nfe-2024-001",
        "order_id": "order-123",
        "items": [
            {"product_id": "prod-1", "quantity": 2, "price": 100.00},
            {"product_id": "prod-2", "quantity": 1, "price": 50.00}
        ],
        "total": 250.00
    }
    
    queue_url = "http://localstack:4566/000000000000/nfe-queue"
    receipt_handle = "dummy-handle"
    
    result = worker.handle_message(message, queue_url, receipt_handle)
    print(f"NFe processada: {result}")


# ============================================================================
# EXEMPLO 3: Testar StockWorker isoladamente
# ============================================================================

def test_stock_worker():
    """Testa o worker de estoque"""
    sqs = SqsClient.get_instance()
    redis = RedisClient.get_instance()
    worker = StockWorker(sqs, redis)
    
    # Simular uma mensagem de redução de estoque
    message = {
        "id": "stock-001",
        "product_id": "prod-123",
        "action": "decrease",
        "quantity": 5,
        "order_id": "order-456"
    }
    
    queue_url = "http://localstack:4566/000000000000/stock-queue"
    receipt_handle = "dummy-handle"
    
    result = worker.handle_message(message, queue_url, receipt_handle)
    print(f"Estoque processado: {result}")


# ============================================================================
# EXEMPLO 4: Testar fluxo com erros (idempotência)
# ============================================================================

def test_idempotency():
    """Testa se a idempotência funciona corretamente com Redis"""
    sqs = SqsClient.get_instance()
    redis = RedisClient.get_instance()
    worker = EmailWorker(sqs, redis)
    
    message = {
        "id": "email-duplicate",
        "to": "user@example.com",
        "subject": "Teste"
    }
    
    queue_url = "http://localstack:4566/000000000000/email-queue"
    receipt_handle = "dummy-handle"
    
    # Primeira execução
    print("Primeira execução:")
    result1 = worker.handle_message(message, queue_url, receipt_handle)
    print(f"Resultado: {result1}")
    
    # Segunda execução com mesmo ID (deve detectar duplicata)
    print("\nSegunda execução (mesmo ID):")
    result2 = worker.handle_message(message, queue_url, receipt_handle)
    print(f"Resultado: {result2} (deve ser True - mensagem ignorada)")


# ============================================================================
# EXEMPLO 5: Enviar mensagens para as filas (para teste de consumo)
# ============================================================================

def send_test_messages():
    """Envia mensagens de teste para as filas"""
    sqs = SqsClient.get_instance()
    
    queues = {
        "email": {
            "url": "http://localstack:4566/000000000000/email-queue",
            "messages": [
                {
                    "id": "email-001",
                    "to": "user1@example.com",
                    "subject": "Bem-vindo",
                    "body": "Bem-vindo ao nosso sistema!"
                },
                {
                    "id": "email-002",
                    "to": "user2@example.com",
                    "subject": "Confirmação",
                    "body": "Seu pedido foi confirmado"
                }
            ]
        },
        "nfe": {
            "url": "http://localstack:4566/000000000000/nfe-queue",
            "messages": [
                {
                    "id": "nfe-2024-001",
                    "order_id": "order-123",
                    "items": [{"product_id": "prod-1", "quantity": 2}],
                    "total": 200.00
                }
            ]
        },
        "stock": {
            "url": "http://localstack:4566/000000000000/stock-queue",
            "messages": [
                {
                    "id": "stock-001",
                    "product_id": "prod-123",
                    "action": "decrease",
                    "quantity": 5
                }
            ]
        }
    }
    
    for queue_type, config in queues.items():
        for msg in config["messages"]:
            try:
                response = sqs.publish_message(
                    queue_url=config["url"],
                    message=json.dumps(msg)
                )
                print(f"✓ Mensagem {msg['id']} enviada para fila {queue_type}")
            except Exception as e:
                print(f"✗ Erro ao enviar mensagem para {queue_type}: {e}")


if __name__ == "__main__":
    print("=== Exemplos de Uso dos Workers (com Redis) ===\n")
    
    # Descomente para testar
    
    # print("1. Testando EmailWorker")
    # test_email_worker()
    
    # print("\n2. Testando NfeWorker")
    # test_nfe_worker()
    
    # print("\n3. Testando StockWorker")
    # test_stock_worker()
    
    # print("\n4. Testando Idempotência")
    # test_idempotency()
    
    # print("\n5. Enviando mensagens de teste")
    # send_test_messages()
