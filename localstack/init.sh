#!/bin/sh

echo "Criando DLQ..."
aws --endpoint-url=http://localstack:4566 sqs create-queue --queue-name ${PROFILE}-order-dlq

echo "Obtendo ARN da DLQ..."
DLQ_ARN=$(aws --endpoint-url=http://localstack:4566 sqs get-queue-attributes \
  --queue-url http://localstack:4566/000000000000/${PROFILE}-order-dlq \
  --attribute-names QueueArn \
  --query 'Attributes.QueueArn' \
  --output text)

echo "DLQ ARN: $DLQ_ARN"

echo "Criando fila principal com RedrivePolicy..."
aws --endpoint-url=http://localstack:4566 sqs create-queue \
  --queue-name ${PROFILE}-order-queue \
  --attributes "{\"RedrivePolicy\": \"{\\\"deadLetterTargetArn\\\":\\\"${DLQ_ARN}\\\",\\\"maxReceiveCount\\\":\\\"3\\\"}\"}"

echo "Filas criadas com sucesso!"