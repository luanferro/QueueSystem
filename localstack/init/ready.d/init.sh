#!/bin/bash

echo "Criando fila SQS..."

awslocal sqs create-queue --queue-name ${PROFILE}-order-queue

echo "Fila criada com sucesso!"