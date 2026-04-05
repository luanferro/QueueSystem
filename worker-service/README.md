# Worker Service

Serviço de workers que consomem mensagens da fila SQS (via LocalStack) e as processam de forma assíncrona.

## Arquitetura

### Fluxo de Processamento

O worker implementa um padrão robusto de processamento de mensagens:

```
1. Busca mensagens na fila SQS
   ↓
2. Verifica idempotência → já foi processada?
   ├─ SIM → Deleta da fila e ignora
   └─ NÃO → Continua
   ↓
3. Processa a mensagem
   ├─ SUCESSO:
   │  ├─ Registra no banco (idempotência)
   │  └─ Deleta da fila
   └─ ERRO:
      ├─ Registra erro no banco
      └─ NÃO deleta (SQS recoloca após timeout)
```

### Garantias

- **Idempotência**: Mensagens já processadas não são reprocessadas
- **At-Least-Once**: Garante que toda mensagem será processada pelo menos uma vez
- **Resiliência**: Erros não deletam mensagens; elas voltam à fila automaticamente
- **Rastreabilidade**: Todo processamento é registrado no banco de dados

## Estrutura do Projeto

```
worker-service/
├── src/
│   ├── main.py              # Ponto de entrada do serviço
│   ├── db/
│   │   ├── models.py        # Modelos SQLAlchemy (ProcessedMessage)
│   │   └── session.py       # Configuração de conexão com DB
│   ├── workers/
│   │   ├── email_worker.py  # Worker para processar emails
│   │   ├── nfe_worker.py    # Worker para processar NFe
│   │   └── stock_worker.py  # Worker para processar estoque
│   └── config/
├── Dockerfile
└── requirements.txt
```

## Instalação

### Dependências

```bash
pip install sqlalchemy psycopg2-binary python-dotenv boto3 mypy-boto3-sqs
```

### Configuração de Environment

Variáveis necessárias (`.env`):

```env
# Banco de Dados
DB_URL=postgresql://user:password@localhost:5432/queue_system

# AWS/LocalStack
AWS_DEFAULT_REGION=us-east-1
AWS_ACCESS_KEY_ID=test
AWS_SECRET_ACCESS_KEY=test
SQS_ENDPOINT=http://localstack:4566

# Filas
EMAIL_QUEUE_URL=http://localstack:4566/000000000000/email-queue
NFE_QUEUE_URL=http://localstack:4566/000000000000/nfe-queue
STOCK_QUEUE_URL=http://localstack:4566/000000000000/stock-queue
```

## Uso

### Iniciar o Worker de Email

```bash
python -m worker_service.src.main
```

### Processar uma Mensagem Manualmente (para testes)

```python
from src.workers.email_worker import EmailWorker
from shared.config.sqs_client import SqsClient

# Inicializar
sqs = SqsClient.get_instance()
worker = EmailWorker(sqs)

# Processar mensagem
message = {"id": "msg-001", "to": "user@example.com", "subject": "Hello"}
queue_url = "http://localstack:4566/000000000000/email-queue"
receipt_handle = "receipt-handle-from-sqs"

worker.handle_message(message, queue_url, receipt_handle)
```

## Classe EmailWorker

### Métodos Principais

#### `handle_message(message, queue_url, receipt_handle)`
Executa o fluxo completo de uma mensagem:
- Valida idempotência
- Processa se nova
- Registra resultado
- Deleta ou retorna à fila

**Retorna**: `True` se processada/ignorada com sucesso, `False` se erro

#### `process_message(message)`
Lógica real de processamento. Pode ser estendida para:
- Enviar emails via SendGrid/AWS SES
- Validar dados
- Integrar com APIs externas

#### `run(queue_url, max_messages=1, wait_time=20)`
Busca mensagens da fila em um loop contínuo. Implementa:
- Long polling (wait_time)
- Processamento em batch
- Tratamento de erros

#### `validate_idempotency(message_id)`
Verifica se a mensagem já foi processada consultando o banco de dados.

#### `register_idempotency(message_id, success, error_message)`
Registra o processamento no banco para rastreamento.

## Tratamento de Erros

### Cenários

| Cenário | Ação | Resultado |
|---------|------|-----------|
| Mensagem novo | Processa → Sucesso | Deleta da fila ✓ |
| Mensagem novo | Processa → Erro | Retorna à fila ↻ |
| Mensagem duplicada | Ignora | Deleta da fila ✓ |
| Mensagem inválida | Log + Ignora | Deleta da fila ✓ |
| Timeout SQS | - | Retorna à fila ↻ |

### Logging

Todos os eventos são registrados com níveis apropriados:
- `INFO`: Processamento bem-sucedido, idempotência detectada
- `WARNING`: Mensagem sem ID
- `ERROR`: Falhas de processamento
- `DEBUG`: Deletação de filas
- `CRITICAL`: Erros não recuperáveis

## Extensibilidade

Para criar um novo worker:

```python
from src.workers.email_worker import EmailWorker

class StockWorker(EmailWorker):
    def __init__(self, broker_client):
        super().__init__(broker_client)
        self.worker_type = "stock"
    
    def process_message(self, message: dict):
        # Implementar lógica específica
        stock_id = message.get("stock_id")
        quantity = message.get("quantity")
        # ... processar estoque
```

## Performance

- **Polling**: 20 segundos por padrão (reduz carga no SQS)
- **Batch**: Até 10 mensagens por requisição
- **Banho de dados**: Pool de conexões automático
- **Memória**: Stateless, pode escalar horizontalmente

## Monitoramento

### Métricas para Coletar

```sql
-- Mensagens processadas por dia
SELECT DATE(processed_at), COUNT(*) 
FROM processed_messages 
GROUP BY DATE(processed_at);

-- Taxa de sucesso
SELECT 
  COUNT(CASE WHEN success THEN 1 END) * 100.0 / COUNT(*) as success_rate
FROM processed_messages;

-- Mensagens em erro
SELECT message_id, worker_type, error_message 
FROM processed_messages 
WHERE success = false;
```

## Troubleshooting

### Worker não consome mensagens
- Verifique URL da fila (EMAIL_QUEUE_URL)
- Verifique conexão com LocalStack (SQS_ENDPOINT)
- Verifique permissões AWS (keys, region)

### Mensagens duplicadas no processamento
- Verifique se `message_id` está sendo enviado
- Verifique saúde do banco de dados
- Verifique se o timeout SQS é suficiente

### Mensagens ficam na fila indefinidamente
- Verifique logs de erro
- Verifique visibilidade timeout do SQS
- Verifique recursos (memória, CPU)
